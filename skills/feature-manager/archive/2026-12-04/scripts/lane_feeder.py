#!/usr/bin/env python3
"""lane_feeder.py -- keep the cloud lanes busy on the MANAGED features only, one pinned task per lane.

Why (owner 2026-12-02/03): cloud lanes must never pick their own work ("they will burn the entire budget in about 50
minutes"); every lane works on a task that was pinned for it, and only from the features the owner named as managed.
"Keep lanes busy on all of them simultaneously." This script is that manager loop. Read references/lane-feeder.md first.

What one check does (every FEEDER_INTERVAL seconds, default 30):
  1. Index every task record of every registered project (one listdir per queue folder) and every open pin (one grep).
  2. Candidates = open (adhoc/pending) tasks whose id is an UNTICKED item or piece of a managed feature's checklist
     (the id inside the item's comment: '- [ ] FF-3 <title> <!-- task: <id> ...'), or a hub piece whose
     promptContext.decomposedFrom chain reaches one, or an id on the extra list; not leased, not pinned, every dependsOn in
     done. Ranked: premium first, then the feature closest to done, then checklist order.
  3. For each lane: skip it unless it is idle (no drafting file in ANY queue, heartbeat not 'working', no open task pinned
     to it). An idle switched-off lane gets POST /api/pin-task (switches it on for that task). A lane that is already on
     gets POST /api/instances/<lane>/assign-task. A lane switched off by the operator switch while its pin still waits is
     re-pinned once. A refusal skips the TASK (deps not merged, already pinned...) for 10 minutes, not the lane.
  4. A task fed FEEDER_MAX_FEEDS times (default 3) in one run is flagged 'NEEDS TEXT FIX' and not fed again: fix its text.
It prints one line per pin / repin / flag / error and a status line every 10 minutes. It never preempts a running task,
never merges, never edits a record.

Settings (environment, or a file named by FEEDER_ENV, KEY=VALUE lines; see references/lane-feeder.md):
  FEEDER_MANAGED     file with one Feature Forge feature folder name per line (required; '#' comments allowed)
  FEEDER_EXTRA       optional file with extra task ids treated as managed (their hub pieces too)
  FEEDER_GH_ROOT     folder holding the repos and pipelines        (default {REPOS})
  FEEDER_AM_ROOT     agent-manager checkout (projects.json, instances/) (default <GH_ROOT>/agent-manager)
  FEEDER_FF_DIR      Feature Forge features folder                 (default <GH_ROOT>/feature-forge/features)
  FEEDER_DASH        dashboard base URL                            (default http://localhost:7420)
  FEEDER_LANES       comma list of lanes                           (default: every worker-cloud<N> heartbeat file except
                                                                    the ones in FEEDER_SKIP_LANES)
  FEEDER_SKIP_LANES  comma list of lanes never fed                 (default worker-cloud: lane 0 has no gateway here)
  FEEDER_INTERVAL    seconds between checks                        (default 30)
  FEEDER_MAX_FEEDS   feeds per task per run before 'NEEDS TEXT FIX' (default 3)
Usage:  python3 lane_feeder.py            run (put it under a Monitor; re-arm it when the Monitor expires)
        python3 lane_feeder.py --dry-run  print the candidates and each lane's state, pin nothing, exit
"""
import glob
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request


def load_env_file():
    p = os.environ.get('FEEDER_ENV')
    if not p or not os.path.exists(p):
        return
    for line in open(p, errors='replace'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, _, v = line.partition('=')
        os.environ.setdefault(k.strip(), v.strip())


load_env_file()
GH = os.environ.get('FEEDER_GH_ROOT', '{REPOS}')
AM = os.environ.get('FEEDER_AM_ROOT', f'{GH}/agent-manager')
FF = os.environ.get('FEEDER_FF_DIR', f'{GH}/feature-forge/features')
DASH = os.environ.get('FEEDER_DASH', 'http://localhost:7420').rstrip('/')
INTERVAL = int(os.environ.get('FEEDER_INTERVAL', '30'))
MAX_FEEDS = int(os.environ.get('FEEDER_MAX_FEEDS', '3'))
SKIP_LANES = {x.strip() for x in os.environ.get('FEEDER_SKIP_LANES', 'worker-cloud').split(',') if x.strip()}
OPEN = ('adhoc', 'pending')
DONE = ('done',)
STATES = ('adhoc', 'pending', 'done', 'review', 'approved', 'blocked', 'needs-clarification', 'coordinating', 'awaiting-confirm')
SKIP_PREFIX = ('change-review', 'brain-dump', 'deadcode', 'arch-', 'observability-', 'performance-')
# The task id sits INSIDE the item's comment. Matching 'task:' anywhere on the line is wrong: a title may contain the word
# (2026-12-03: an item titled "...needs 'task:' at line start..." was read as task id "'" and never fed).
ITEM_OPEN = re.compile(r"^\s*- \[ \][^\n]*?<!--[^\n]*?\btask:\s*(\S+)", re.M)
ITEM_DONE = re.compile(r"^\s*- \[x\][^\n]*?<!--[^\n]*?\btask:\s*(\S+)", re.M)


def read_list(path):
    try:
        return [l.strip() for l in open(path, errors='replace') if l.strip() and not l.lstrip().startswith('#')]
    except OSError:
        return []


def managed_slugs():
    p = os.environ.get('FEEDER_MANAGED')
    if not p:
        sys.exit('FEEDER_MANAGED is not set: name a file with one managed feature folder per line (references/lane-feeder.md)')
    return set(read_list(p))


def extra_ids():
    p = os.environ.get('FEEDER_EXTRA')
    return read_list(p) if p else []


def lanes():
    if os.environ.get('FEEDER_LANES'):
        return [x.strip() for x in os.environ['FEEDER_LANES'].split(',') if x.strip()]
    names = [os.path.basename(f)[:-5] for f in glob.glob(f'{AM}/instances/worker-cloud*.json')]
    names = [n for n in names if re.fullmatch(r'worker-cloud\d*', n) and n not in SKIP_LANES]
    return sorted(names, key=lambda n: int(re.sub(r'\D', '', n) or 0))


projects = json.load(open(f'{AM}/projects.json'))
projects = projects if isinstance(projects, list) else projects.get('projects', [])
QUEUES = {}  # queue dir -> repoRoot (one entry per real queue; projects.json may list a repo twice)
for p in projects:
    pd, rr = p.get('pipelineDir'), p.get('repoRoot')
    if pd and rr and os.path.isdir(f'{pd}/queue') and os.path.realpath(pd).startswith(os.path.realpath(GH)):
        QUEUES.setdefault(f'{pd}/queue', rr)

INDEX = {}         # task id -> (state, path, repoRoot)
PINS = {}          # lane -> open task pinned to it
PARENT_CACHE = {}  # record path -> (mtime, decomposedFrom)


def emit(msg):
    print(time.strftime('%H:%M:%SZ', time.gmtime()), msg, flush=True)


def build_index():
    INDEX.clear()
    for q, rr in QUEUES.items():
        for st in STATES:
            try:
                names = os.listdir(f'{q}/{st}')
            except OSError:
                continue
            for n in names:
                if n.endswith('.json'):
                    INDEX.setdefault(n[:-5], (st, f'{q}/{st}/{n}', rr))
        # archived and superseded records count as done (same folders the dependency gate reads): a dependency that was
        # archived as replaced must release its dependents here too
        for sub in [f'{q}/done/_archived_no_action', f'{q}/done/_superseded'] + glob.glob(f'{q}/done/_archived/*'):
            try:
                for n in os.listdir(sub):
                    if n.endswith('.json'):
                        INDEX.setdefault(n[:-5], ('done', f'{sub}/{n}', rr))
            except OSError:
                pass
        try:
            lane_dirs = os.listdir(f'{q}/drafting')
        except OSError:
            lane_dirs = []
        for ln in lane_dirs:
            try:
                for n in os.listdir(f'{q}/drafting/{ln}'):
                    if n.endswith('.json'):
                        INDEX[n[:-5]] = ('drafting', f'{q}/drafting/{ln}/{n}', rr)
            except OSError:
                pass


def build_pins():
    PINS.clear()
    dirs = [f'{q}/{st}' for q in QUEUES for st in OPEN if os.path.isdir(f'{q}/{st}')]
    if not dirs:
        return
    r = subprocess.run(['grep', '-o', '-H', '-E', '"pinnedWorker": "worker-cloud[0-9]*"', '-r', '--include=*.json', *dirs],
                       capture_output=True, text=True)
    for line in r.stdout.splitlines():
        f, _, m = line.partition(':')
        parts = m.split('"')
        if len(parts) >= 4:
            PINS[parts[3]] = os.path.basename(f)[:-5]


def locate(task_id):
    return INDEX.get(task_id, (None, None, None))


def parent_of(tid):
    st, f, rr = locate(tid)
    if not f:
        return None
    try:
        m = os.path.getmtime(f)
    except OSError:
        return None
    c = PARENT_CACHE.get(f)
    if c and c[0] == m:
        return c[1]
    try:
        par = (json.load(open(f)).get('promptContext') or {}).get('decomposedFrom')
    except Exception:
        par = None
    PARENT_CACHE[f] = (m, par)
    return par


def claimable(f):
    try:
        r = json.load(open(f))
    except Exception:
        return None
    if r.get('leasedTo') or r.get('pinnedWorker'):
        return None
    if any(locate(x)[0] not in DONE for x in (r.get('dependsOn') or [])):
        return None
    return r


def candidates(managed):
    out, rank = [], {}
    for slug in managed:
        try:
            text = open(f'{FF}/{slug}/checklist.md', errors='replace').read()
        except OSError:
            emit(f'managed feature folder not found or has no checklist: {slug}')
            continue
        ids, done_ids = ITEM_OPEN.findall(text), ITEM_DONE.findall(text)
        share = len(done_ids) / max(1, len(ids) + len(done_ids))
        for order, tid in enumerate(ids):
            rank[tid] = ((-share, order), slug)
    for tid in extra_ids():
        rank.setdefault(tid, ((0, 0), 'extra-list'))
    seen = set()
    for tid, (key, slug) in rank.items():
        st, f, rr = locate(tid)
        if st in OPEN and not tid.startswith(SKIP_PREFIX):
            r = claimable(f)
            if r is not None:
                out.append(((0 if r.get('premiumPriority') else 1, *key), tid, rr, slug)); seen.add(tid)
    # hub pieces: follow promptContext.decomposedFrom up to 4 levels to a ranked (managed) task
    for tid, (st, f, rr) in list(INDEX.items()):
        if st not in OPEN or tid in seen or not tid.startswith('HUB'):
            continue
        anc, hit = tid, None
        for _ in range(4):
            anc = parent_of(anc)
            if not anc:
                break
            if anc in rank:
                hit = rank[anc]; break
        if not hit:
            continue
        r = claimable(f)
        if r is not None:
            out.append(((0 if r.get('premiumPriority') else 1, *hit[0]), tid, rr, hit[1])); seen.add(tid)
    out.sort(key=lambda x: x[0])
    return out


def heartbeat(lane):
    try:
        return json.load(open(f'{AM}/instances/{lane}.json'))
    except Exception:
        return {}


def lane_idle(lane):
    if glob.glob(f'{GH}/*/queue/drafting/{lane}/*.json'):
        return False, 'drafting'
    hb = heartbeat(lane)
    if not hb:
        return False, 'no heartbeat'
    # the heartbeat is the authority: a lane can run a task outside any drafting folder (a repair pass, agent-manager's own
    # queue). 2026-12-02: an assign on a lane whose drafting folders were empty preempted a running task.
    if str(hb.get('status')).lower() == 'working':
        return False, 'working'
    return True, str(hb.get('status'))


def post(path, body):
    req = urllib.request.Request(DASH + path, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=120) as x:
            return x.status, json.loads(x.read() or b'{}')
    except urllib.error.HTTPError as e:
        return e.code, {'error': e.read()[:300].decode(errors='replace')}
    except Exception as e:
        return 0, {'error': str(e)[:300]}


def label_for(rr):
    for p in projects:
        if p.get('repoRoot') == rr and p.get('label'):
            return p['label']
    return None


def dry_run():
    build_index(); build_pins()
    c = candidates(managed_slugs())
    print(f'candidates {len(c)}')
    for key, tid, rr, slug in c:
        print(f'  {slug[:45]:45} | {tid[:80]}')
    for lane in lanes():
        idle, why = lane_idle(lane)
        print(f'  {lane}: {"idle" if idle else why}{" | pin waiting: " + PINS[lane][:60] if lane in PINS else ""}')


def main():
    given, feeds, flagged, repinned, refused_at, backoff = {}, {}, set(), set(), {}, {}
    last_status_at = 0
    emit(f'lane feeder started: lanes {",".join(lanes())}; managed {len(managed_slugs())} feature(s); dashboard {DASH}')
    while True:
        try:
            managed = managed_slugs()
            build_index(); build_pins()
            cands = candidates(managed)
            for t0, at in list(refused_at.items()):
                if time.time() - at > 600:  # a refusal (deps not merged yet) is retried after 10 minutes
                    refused_at.pop(t0, None); given.pop(t0, None)
            for c in cands:
                if given.get(c[1]) not in (None, 'refused') and feeds.get(c[1], 0) < MAX_FEEDS:
                    given.pop(c[1], None)  # back in the pool after a failed draft: may be fed again
                elif feeds.get(c[1], 0) >= MAX_FEEDS and c[1] not in flagged:
                    flagged.add(c[1]); emit(f'NEEDS TEXT FIX (fed {MAX_FEEDS} times this run): {c[1][:90]}')
            status = []
            for lane in lanes():
                if backoff.get(lane, 0) > time.time():
                    status.append(f'{lane}:backoff'); continue
                idle, why = lane_idle(lane)
                if not idle:
                    status.append(f'{lane}:{why}'); continue
                waiting = PINS.get(lane)
                if waiting:
                    # an assign on a running lane does not keep it on: the pin settle can switch the lane off with the task still
                    # waiting. Switched off by the operator switch (not the dial) -> pin-task again, once.
                    hb = heartbeat(lane)
                    if str(hb.get('status')) == 'disabled' and hb.get('currentPass') in (None, '') and waiting not in repinned:
                        st, f, rr = locate(waiting)
                        code, res = post('/api/pin-task', {'taskId': waiting, 'laneId': lane, 'project': rr})
                        repinned.add(waiting)
                        emit(f'REPIN {lane} <- {waiting[:70]}: {code} {res.get("state") or res.get("error", "")[:160]}')
                    status.append(f'{lane}:pin-waiting'); continue
                fed = False
                for _ in range(5):
                    pick = next((c for c in cands if c[1] not in given and feeds.get(c[1], 0) < MAX_FEEDS), None)
                    if not pick:
                        break
                    _, tid, rr, slug = pick
                    code, res = post('/api/pin-task', {'taskId': tid, 'laneId': lane, 'project': rr})
                    if code == 409 and 'already on' in res.get('error', ''):
                        code, res = post(f'/api/instances/{lane}/assign-task', {'taskId': tid, 'project': label_for(rr)})
                        how = f'assign preempted={res.get("preempted")}'
                    else:
                        how = f'pin gatewayStartedByPin={res.get("gatewayStartedByPin")}'
                    if code == 200:
                        given[tid] = lane; feeds[tid] = feeds.get(tid, 0) + 1
                        emit(f'FED {lane} <- {tid[:80]} ({slug[:40]}) {how}')
                        fed = True
                        break
                    given[tid] = 'refused'; refused_at[tid] = time.time()
                    err = res.get('error', '')
                    emit(f'SKIP task {tid[:70]}: {code} {err[:140]}')
                    if code in (0, 500) or 'gateway' in err.lower():
                        backoff[lane] = time.time() + 120  # a lane or gateway problem, not a task problem
                        break
                status.append(f'{lane}:' + ('fed' if fed else 'idle-no-work'))
            if time.time() - last_status_at > 600:
                emit(f'candidates={len(cands)} lanes ' + ' '.join(s.replace('worker-cloud', '') for s in status))
                last_status_at = time.time()
        except Exception as e:
            emit(f'feeder error: {e}')
        time.sleep(INTERVAL)


if __name__ == '__main__':
    if '--dry-run' in sys.argv:
        dry_run()
    else:
        main()
