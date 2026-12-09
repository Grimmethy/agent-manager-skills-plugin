#!/usr/bin/env python3
"""Covering-tests differential for ONE branch: find the tests that name the changed files, run them on the base and on the trial merge, and report which
failures are NEW on the branch. Read-only on the repo (throwaway worktrees under the scratch dir, removed at the end).

usage: covering_diff.py --project <label or repo root> --branch <agent/...> [--scratch DIR] [--cap 40] [--timeout 280] [--json]

Test discovery is by reference, not by file name: a test file (*.test.js, *.test.mjs, test_*.py, *_test.py) whose text contains the base name of a changed file
(word match, without extension). node tests run with `node --test`, python tests with `python3 -B -m unittest`; a repo with neither prints 'no runner'.
A failure counts as new only if the same failing test name is absent on the base. Reference for the pipeline step it prototypes: FF "covering tests found by
reference" (agent-manager-pipeline-ops)."""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

PROJECTS = value('AM_REPO', missing='{AM_REPO}') + '/projects.json'
JS_TEST = re.compile(r'\.test\.(js|mjs|cjs)$')
PY_TEST = re.compile(r'(^|/)(test_[^/]*|[^/]*_test)\.py$')
CODE = re.compile(r'\.(js|mjs|cjs|ts|tsx|py)$')


def run(cmd, cwd=None, timeout=120, env=None):
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout, env=env)
        return r.returncode, (r.stdout or '') + (r.stderr or '')
    except subprocess.TimeoutExpired as e:
        return 124, (e.stdout or b'').decode() if isinstance(e.stdout, bytes) else (e.stdout or '')


def load_project(key):
    data = json.load(open(PROJECTS))
    for p in (data if isinstance(data, list) else data.get('projects', [])):
        if key in (p.get('repoRoot'), p.get('label')) or (p.get('repoRoot') or '').rstrip('/').endswith('/' + key):
            return p
    raise SystemExit('unknown project: %s' % key)


def failing(output):
    names = set()
    for line in output.splitlines():
        m = re.match(r'^\s*not ok \d+ - (.+?)\s*$', line) or re.match(r'^(?:FAIL|ERROR): (.+?)\s*$', line)
        if m:
            names.add(m.group(1)[:160])
    return sorted(names)


def counts(output):
    nums = {k: re.search(r'^# %s (\d+)' % k, output, re.M) for k in ('tests', 'pass', 'fail')}
    if all(nums.values()):
        return {k: int(v.group(1)) for k, v in nums.items()}
    m = re.search(r'Ran (\d+) tests?', output)
    return {'tests': int(m.group(1)) if m else None}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', required=True)
    ap.add_argument('--branch', required=True)
    ap.add_argument('--scratch', default='/tmp/investigate-discard-scratch')
    ap.add_argument('--cap', type=int, default=40)
    ap.add_argument('--timeout', type=int, default=280)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    repo = load_project(a.project)['repoRoot']
    run(['git', '-C', repo, 'fetch', '-q', 'origin'], timeout=120)
    base = next((b for b in ('origin/main', 'origin/master') if run(['git', '-C', repo, 'rev-parse', '-q', '--verify', b])[0] == 0), None)
    ref = 'origin/' + a.branch
    out = {'project': a.project, 'branch': a.branch}
    rc, names = run(['git', '-C', repo, 'diff', '--name-only', '%s...%s' % (base, ref)])
    changed = [f for f in names.split() if CODE.search(f)]
    out['changedCode'] = changed
    stems = sorted({re.sub(r'\.[^.]+$', '', os.path.basename(f)) for f in changed if not JS_TEST.search(f) and not PY_TEST.search(f)})
    rc, tracked = run(['git', '-C', repo, 'ls-tree', '-r', '--name-only', base])
    own_tests = [f for f in changed if JS_TEST.search(f) or PY_TEST.search(f)]
    cands = [f for f in tracked.split() if JS_TEST.search(f) or PY_TEST.search(f)]
    covering = []
    for f in cands:
        rc, text = run(['git', '-C', repo, 'show', '%s:%s' % (base, f)])
        if any(re.search(r'(?<![\w-])%s(?![\w-])' % re.escape(s), text) for s in stems):
            covering.append(f)
        if len(covering) >= a.cap:
            break
    covering = sorted(set(covering) | {f for f in own_tests})[: a.cap + len(own_tests)]
    out['covering'] = covering
    if not covering:
        out['result'] = 'no covering test found'
        print(json.dumps(out, indent=1) if a.json else 'no covering test found for: %s' % ', '.join(stems or ['(no code files)']))
        return 0
    js = [f for f in covering if JS_TEST.search(f)]
    py = [f for f in covering if PY_TEST.search(f)]
    os.makedirs(a.scratch, exist_ok=True)
    results = {}
    for side in ('base', 'branch'):
        wt = os.path.join(a.scratch, 'wt-%s-%s' % (os.path.basename(repo), side))
        run(['git', '-C', repo, 'worktree', 'remove', '--force', wt])
        shutil.rmtree(wt, ignore_errors=True)
        run(['git', '-C', repo, 'worktree', 'prune'])
        if run(['git', '-C', repo, 'worktree', 'add', '-q', '--detach', wt, base])[0] != 0:
            results[side] = {'error': 'worktree failed'}
            continue
        try:
            if side == 'branch':
                rc, msg = run(['git', 'merge', '--no-commit', '--no-ff', ref], cwd=wt)
                if rc != 0:
                    results[side] = {'error': 'trial merge conflicts'}
                    continue
            for d in ('node_modules', '.venv'):
                if os.path.exists(os.path.join(repo, d)) and not os.path.exists(os.path.join(wt, d)):
                    os.symlink(os.path.join(repo, d), os.path.join(wt, d))
            env = dict(os.environ, TMPDIR='/dev/shm')
            fails, tot, outputs = [], {'tests': 0, 'fail': 0}, []
            present_js = [f for f in js if os.path.exists(os.path.join(wt, f))]
            present_py = [f for f in py if os.path.exists(os.path.join(wt, f))]
            if present_js:
                rc, o = run(['node', '--test'] + present_js, cwd=wt, timeout=a.timeout, env=env)
                c = counts(o); tot['tests'] += c.get('tests') or 0; tot['fail'] += c.get('fail') or 0
                fails += failing(o)
                if rc == 124:
                    fails.append('TIMED OUT')
            for f in present_py:
                py_bin = os.path.join(repo, '.venv', 'bin', 'python')
                rc, o = run([py_bin if os.path.exists(py_bin) else 'python3', '-B', '-m', 'unittest', f[:-3].replace('/', '.')], cwd=wt, timeout=a.timeout, env=env)
                c = counts(o); tot['tests'] += c.get('tests') or 0
                fl = failing(o); tot['fail'] += len(fl); fails += fl
                if rc == 124:
                    fails.append('TIMED OUT ' + f)
            results[side] = {'tests': tot['tests'], 'failures': sorted(set(fails))}
        finally:
            run(['git', '-C', repo, 'worktree', 'remove', '--force', wt])
            shutil.rmtree(wt, ignore_errors=True)
            run(['git', '-C', repo, 'worktree', 'prune'])
    out['base'], out['branch'] = results.get('base'), results.get('branch')
    if results.get('branch', {}).get('error') or results.get('base', {}).get('error'):
        out['result'] = 'could not run: ' + str(results.get('branch', {}).get('error') or results.get('base', {}).get('error'))
    else:
        new = sorted(set(results['branch']['failures']) - set(results['base']['failures']))
        out['newFailures'] = new
        out['preExistingFailures'] = sorted(set(results['branch']['failures']) & set(results['base']['failures']))
        out['result'] = 'NEW FAILURES' if new else 'no new failures'
    if a.json:
        print(json.dumps(out, indent=1))
    else:
        print('covering tests: %d file(s) | base %s tests, %d failing | branch %s tests, %d failing' % (
            len(covering), (results.get('base') or {}).get('tests'), len((results.get('base') or {}).get('failures', [])),
            (results.get('branch') or {}).get('tests'), len((results.get('branch') or {}).get('failures', []))))
        print('RESULT:', out['result'])
        for k, label in (('newFailures', 'new on the branch'), ('preExistingFailures', 'also failing on the base')):
            if out.get(k):
                print('  %s: %s' % (label, '; '.join(out[k])[:400]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
