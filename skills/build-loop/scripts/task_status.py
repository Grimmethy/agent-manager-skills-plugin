#!/usr/bin/env python3
"""Where is an agent-manager task in the pipeline right now?  READ-ONLY.

usage: task_status.py <id fragment> [--project <label fragment>] [--json]

Looks in every registered project's queue directories (projects.json), then asks the dashboard for the branch's verdict, then git whether the branch is already in the
base. Prints ONE line `PHASE <phase> ...` first, then details. Phases:
  not-found       no record in any live queue (a task still in a scratch pipeline directory is not live)
  queued          adhoc / pending / drafting: waiting for a lane (or for you, if you hold the record)
  approved        approved, waiting for the apply loop
  in-review       review queue
  blocked         blocked/<id>.json: blockedReason says why
  clarification   needs-clarification
  awaiting-confirm / coordinating   hub or delete-held states
  applied         done, branch pushed, no branch verdict yet
  verdict-merge   branch verdict merge (merge-ready: the OWNER merges)
  verdict-hold    branch verdict hold
  verdict-needs-work  branch verdict needs-work
  verdict-discard branch verdict discard
  merged          the branch is an ancestor of the base (or the record says merged)
  done-nobranch   done, no branch (noop, direct-to-main, recorded)
  branch-gone     done, origin answered and the branch is deleted, not merged into the base
  remote-unreachable  done, origin could not be asked (ls-remote failed): cannot tell whether the branch is gone
"""
import json, os, subprocess, sys, urllib.request
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import ConfigError, value  # noqa: E402

try:
    CORE, CORE_ERROR = value('AM_REPO'), None
except (ConfigError, KeyError) as e:  # no config, or no AM_REPO in it: projects() reports this as an error, never as a relative path
    CORE, CORE_ERROR = None, str(e)
STATES = ['adhoc', 'pending', 'drafting', 'approved', 'review', 'blocked', 'needs-clarification', 'awaiting-confirm', 'coordinating', 'done']


class TaskStatusError(Exception):
    """A machine-config or projects.json problem. Reported as `PHASE error`, never as `not-found`."""


def projects():
    if CORE is None:
        raise TaskStatusError(f'AM_REPO is not configured ({CORE_ERROR or "no value"}); cannot locate projects.json')
    path = f'{CORE}/projects.json'
    try:
        with open(path) as f:
            return json.load(f)
    except OSError as e:
        raise TaskStatusError(f'cannot read {path}: {e}')
    except ValueError as e:
        raise TaskStatusError(f'{path} is not valid JSON: {e}')


def find_records(fragment, label=None):
    out, seen = [], set()
    for p in projects():
        if label and label not in str(p.get('label', '')):
            continue
        pdir = p.get('pipelineDir')
        if not pdir:
            continue
        real = os.path.realpath(pdir)
        if real in seen:
            continue
        seen.add(real)
        for st in STATES:
            d = os.path.join(pdir, 'queue', st)
            try:
                names = os.listdir(d)
            except OSError:
                continue
            for n in names:
                if n.endswith('.json') and fragment in n:
                    out.append((p, st, os.path.join(d, n)))
    return out


def api(path):
    try:
        return json.load(urllib.request.urlopen('http://localhost:7420' + path, timeout=60))
    except Exception:
        return None


def git(repo, *args):
    try:
        return subprocess.run(['git', '-C', repo, *args], capture_output=True, text=True, timeout=60)
    except Exception:
        return None


def remote_contains(repo, sha, base, run=None):
    """True when `sha` is already in the base branch ON THE REMOTE. The dashboard's branch list and the local origin/<base> ref can lag (a merge that timed out, a leftover ref lock): the remote is the truth.
    Fetches first so the objects are here; if they are not, it says False (never a guess)."""
    run = run or git
    head = run(repo, 'ls-remote', 'origin', f'refs/heads/{base}')
    remote = (head.stdout.split() or [''])[0] if head is not None else ''        # a failed ls-remote prints nothing, so no remote head
    if not remote:
        return False
    run(repo, 'fetch', '-q', 'origin')
    r = run(repo, 'merge-base', '--is-ancestor', sha, remote)
    return r is not None and r.returncode == 0


HUB_PIECE_OK = ('pending-merge', 'done', 'merged', 'gone')  # a hub piece the coordinator counts as built or finished


def hub_last_piece(rec, state):
    """The id of the last piece of a decompose hub PARENT record whose pieces are all built or finished, else None.

    A hub parent (queue/coordinating, or done once merged) has no branch of its own: its branch is the pieces' shared branch, which the last piece's record names.
    Until every piece is built the hub is still coordinating and stays reported as coordinating (2026-11-16: `gather.py <hub fragment>` failed with 'the record names
    no pushed agent/* branch' because the parent fragment matched only the parent record)."""
    subs = rec.get('subTasks')
    if state not in ('coordinating', 'done') or not isinstance(subs, list):
        return None
    pieces = [s for s in subs if isinstance(s, dict) and (s.get('id') or s.get('taskId'))]
    if not pieces or not all(s.get('phase') == 'built' or s.get('status') in HUB_PIECE_OK for s in pieces):
        return None
    return pieces[-1].get('id') or pieces[-1].get('taskId')


def compute(fragment, label=None, _expand=True):
    """-> (phase, info). info is None when the phase is not-found."""
    hits = find_records(fragment, label)
    if not hits:
        return 'not-found', None
    hits.sort(key=lambda h: STATES.index(h[1]))
    proj, state, path = hits[-1]
    rec = json.load(open(path))
    last = hub_last_piece(rec, state) if _expand else None
    if last:
        sub_phase, sub_info = compute(last, label, _expand=False)
        if sub_info is not None:
            sub_info['hubParent'] = rec.get('id')
            sub_info['hubPieces'] = [s.get('id') or s.get('taskId') for s in rec['subTasks'] if isinstance(s, dict)]
            return sub_phase, sub_info
    hist = rec.get('history') or []
    branch = None
    for h in reversed(hist):
        if h.get('stage') == 'applied' and str(h.get('detail', '')).startswith('agent/'):
            branch = h['detail'].split()[0]; break
    info = {'id': rec.get('id'), 'project': proj.get('label'), 'state': state, 'status': rec.get('status'), 'premium': bool(rec.get('premiumPriority')), 'history': [(h.get('stage'), str(h.get('at', '')), str(h.get('detail', ''))[:140]) for h in hist],
            'historyTail': [(h.get('stage'), str(h.get('at', ''))[:19], str(h.get('detail', ''))[:140]) for h in hist[-5:]],
            'blockedReason': (rec.get('blockedReason') or '')[:600] or None, 'needsClarification': rec.get('needsClarification'), 'mergedAt': rec.get('mergedAt'), 'terminalDisposition': rec.get('terminalDisposition'), 'branch': branch, 'duplicates': [h[1] for h in hits[:-1]]}
    phase = {'adhoc': 'queued', 'pending': 'queued', 'drafting': 'queued', 'approved': 'approved', 'review': 'in-review', 'blocked': 'blocked', 'needs-clarification': 'clarification', 'awaiting-confirm': 'awaiting-confirm', 'coordinating': 'coordinating'}.get(state)
    if state == 'done':
        phase = 'done-nobranch'
        if branch:
            phase = 'applied'
            base = None
            repo = proj.get('repoRoot')
            rows = api('/api/git/unmerged-branches?projects=all') or []
            rows = rows.get('branches', []) if isinstance(rows, dict) else rows  # 2026-12-08: route returns {branches, scan}
            row = next((r for r in rows if r.get('branch') == branch), None)
            if row:
                base = row.get('mainBranch')
                info['branchVerdict'] = {'verdict': row.get('verdict'), 'source': row.get('source'), 'stale': row.get('stale'), 'willConflict': row.get('willConflict'), 'headSha': (row.get('headSha') or '')[:8], 'reasons': [str(x)[:300] for x in (row.get('reasons') or [])[:3]], 'mainBranch': base}
                v = row.get('verdict')
                if v in ('merge', 'hold', 'discard'):
                    phase = 'verdict-' + v
                elif v == 'needs-work':
                    phase = 'verdict-needs-work'
            else:
                # not on the list: merged, discarded, or the list is incomplete
                if repo:
                    git(repo, 'fetch', '-q', 'origin')
                    for b in ('main', 'master'):
                        r = git(repo, 'merge-base', '--is-ancestor', f'origin/{branch}', f'origin/{b}')
                        if r is not None and r.returncode == 0:
                            phase = 'merged'; break
                    else:
                        gone = git(repo, 'ls-remote', '--heads', 'origin', branch)
                        if gone is None or gone.returncode != 0:
                            # the remote could not be asked (network, auth, exit 128): we cannot tell whether the branch is gone, so do not say it is
                            phase = 'remote-unreachable'
                            info['remoteError'] = ((gone.stderr if gone is not None else '') or 'git call failed').strip()[:200]
                        elif not gone.stdout.strip():
                            # the branch is deleted: a dashboard merge leaves "Merge <title> (via dashboard)" on the base; a discard leaves nothing
                            title = (rec.get('title') or '')[:50]
                            hit = None
                            for b in ('main', 'master'):
                                r = git(repo, 'log', f'origin/{b}', '--merges', '-F', f'--grep={title}', '-1', '--format=%h %s') if title else None
                                if r is not None and r.stdout.strip():
                                    hit = r.stdout.strip(); break
                            phase = 'merged' if hit else 'branch-gone'
                            if hit:
                                info['mergeCommit'] = hit[:120]
                        else:
                            phase = 'applied'
        if rec.get('mergedAt') and phase in ('done-nobranch', 'applied'):
            phase = 'merged'
    if info.get('branch') and phase in ('applied', 'verdict-merge', 'verdict-hold', 'verdict-needs-work', 'verdict-discard'):
        repo = proj.get('repoRoot')
        base = (info.get('branchVerdict') or {}).get('mainBranch') or ('main' if repo and git(repo, 'rev-parse', '--verify', 'origin/main').returncode == 0 else 'master')
        sha = (git(repo, 'rev-parse', f'origin/{info["branch"]}').stdout.strip() if repo else '')
        if repo and sha and remote_contains(repo, sha, base):
            phase = 'merged'
            info['mergedVia'] = f'the remote {base} already contains {sha[:8]} (the dashboard list or the local ref may lag)'
    return phase, info


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__); return 2
    fragment = args[0]
    label = args[args.index('--project') + 1] if '--project' in args else None
    try:
        phase, info = compute(fragment, label)
    except TaskStatusError as e:
        print(f'task_status: {e}', file=sys.stderr)
        print('PHASE error')
        return 1
    if info is None:
        print('PHASE not-found'); print(f'no record with "{fragment}" in any live queue (a record still in a scratch pipeline dir is not live)'); return 0
    shown = {k: v for k, v in info.items() if k != 'history'}
    print(f'PHASE {phase} {info["id"][-48:]}')
    print(json.dumps(shown, indent=1, default=str))
    return 0


if __name__ == '__main__':
    sys.exit(main())
