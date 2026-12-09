#!/usr/bin/env python3
"""Lanes for one machine in agent-manager's lanes.json: build, validate, dry-run copy, switch on/off, remove.

Every lane of a machine shares a slug prefix (gpu = <prefix>1..N, lane id worker-<prefix>N) and points at
http://<host>:<base>+i, one Ollama server each.

  machine-lanes.py check  --prefix amd --n 6 --host 127.0.0.1 --base 7501 [--model ornith:35b --num-ctx 49152 --no-reviewer]
  machine-lanes.py export PATH  (same options)  a COPY of lanes.json with these lanes on, for a dry run:
                                                AGENT_MANAGER_LANES_PATH=PATH node src/dry-run.js <task.json> --lane worker-<prefix>1
  machine-lanes.py on     (same options)        add the lanes enabled, replacing older lanes of this prefix
  machine-lanes.py off    --prefix amd          keep the entries, enabled:false
  machine-lanes.py remove --prefix amd
  machine-lanes.py status --prefix amd

Every change first copies lanes.json to lanes.json.bak-<date>-before-<prefix>-<action>, and is refused if
agent-manager's own parser (src/lanes.js getLanes) does not accept every lane.
New lanes start only on a pipeline restart (the watchdog does not launch them).
"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

REPO = os.environ.get('AGENT_MANAGER_REPO') or value('AM_REPO', missing='{AM_REPO}')
LANES = os.path.join(REPO, 'lanes.json')


def entries(a, enabled=True):
    return [{
        'gpu': f'{a.prefix}{i + 1}',
        'ollamaUrl': f'http://{a.host}:{a.base + i}',
        'model': a.model,
        'numCtx': a.num_ctx,
        'preempt': 'never',
        'slow': a.slow,
        'reviewer': not a.no_reviewer,
        'enabled': enabled,
    } for i in range(a.n)]


def mine(prefix):
    def f(e):
        g = str(e.get('gpu', '')) if isinstance(e, dict) else ''
        return g.startswith(prefix) and g[len(prefix):].isdigit()
    return f


def load():
    with open(LANES) as f:
        return json.load(f)


def save(data, prefix, action):
    bak = f"{LANES}.bak-{time.strftime('%Y-%m-%d-%H%M')}-before-{prefix}-{action}"
    shutil.copy2(LANES, bak)
    tmp = LANES + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(data, f, indent=2)
        f.write('\n')
    os.replace(tmp, LANES)
    print(f'saved {LANES} (backup {bak})')


def accepted(data, prefix):
    with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
        json.dump(data, f)
        path = f.name
    try:
        js = ("const l=require('./src/lanes.js');console.log(JSON.stringify(l.getLanes(process.env).map(x=>({id:x.id,gpu:x.gpu,"
              "reviewer:x.reviewer,numCtx:x.numCtx,url:x.env&&x.env.OLLAMA_URL}))))")
        out = subprocess.run(['node', '-e', js], cwd=REPO, capture_output=True, text=True,
                             env={**os.environ, 'AGENT_MANAGER_LANES_PATH': path}, timeout=60)
        if out.returncode != 0:
            sys.exit(f'parser failed:\n{out.stderr}')
        lanes = json.loads(out.stdout.strip().splitlines()[-1])
        warn = [l for l in out.stderr.splitlines() if prefix in l]
        if warn:
            print('parser warnings for these lanes:\n' + '\n'.join(warn))
        return [l for l in lanes if mine(prefix)({'gpu': l['gpu']})]
    finally:
        os.unlink(path)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('cmd', choices=['check', 'export', 'on', 'off', 'remove', 'status'])
    p.add_argument('path', nargs='?')
    p.add_argument('--prefix', required=True, help='gpu slug prefix, letters only, e.g. amd, grimm, p40')
    p.add_argument('--n', type=int, default=1)
    p.add_argument('--host', default='127.0.0.1')
    p.add_argument('--base', type=int, default=7501)
    p.add_argument('--model', default='ornith:35b')
    p.add_argument('--num-ctx', type=int, default=49152)
    p.add_argument('--slow', action='store_true', help='categorically slower card (longer per-call timeout)')
    p.add_argument('--no-reviewer', action='store_true')
    a = p.parse_args()
    if not a.prefix.isalpha():
        sys.exit('--prefix must be letters only')
    data = load()
    others = [e for e in data if not mine(a.prefix)(e)]
    if a.cmd == 'status':
        print(json.dumps([e for e in data if mine(a.prefix)(e)], indent=1))
    elif a.cmd in ('check', 'export', 'on'):
        new = others + entries(a, True)
        ok = accepted(new, a.prefix)
        print(json.dumps(ok, indent=1))
        if len(ok) != a.n:
            sys.exit(f'refused: parser accepted {len(ok)} of {a.n} lanes')
        if a.cmd == 'check':
            print(f'OK: parser accepts all {a.n} lanes (lanes.json unchanged)')
        elif a.cmd == 'export':
            if not a.path:
                sys.exit('export needs a PATH')
            with open(a.path, 'w') as f:
                json.dump(new, f, indent=2)
            print(f'wrote {a.path} (lanes.json unchanged)')
        else:
            save(new, a.prefix, 'on')
            print('restart the pipeline so launch.sh starts the lanes')
    elif a.cmd == 'off':
        for e in data:
            if mine(a.prefix)(e):
                e['enabled'] = False
        save(data, a.prefix, 'off')
    elif a.cmd == 'remove':
        save(others, a.prefix, 'remove')


if __name__ == '__main__':
    main()
