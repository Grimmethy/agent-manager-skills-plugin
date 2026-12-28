#!/usr/bin/env python3
"""Merge ONE branch through the dashboard's own merge route, after /check-merge-ready-task said READY.  The only script in these skills that changes anything.

usage: merge_branch.py <branch> <sha> [--project <repoRoot>] [--lock-wait <seconds>] [--direct --base <base>]

- <sha> is the head the check approved. If the branch head or the listing's head differs, it refuses (the branch moved after the check).
- It re-reads the listing right before the request and refuses unless the branch is listed with a CURRENT chat/manual verdict `merge` for that exact head.
- --direct (needs --project and --base) asks the same questions of the sources instead of the listing, so it needs no branch scan (2026-12-25: a scan of 918
  branches took minutes per merge, and the merge route itself no longer reads the list). The saved verdict must be a chat/manual `merge` for the FULL sha, the
  remote branch head must be that sha, and git merge-tree against the remote base must be clean. An unreadable source refuses.
- STAGGER: only one merge at a time across every build session on this machine (a flock on $BUILD_LOOP_DIR/merge.lock). It waits up to
  --lock-wait seconds (default 300) for the other session; if the lock is still held it prints WAITED and exits 3: nothing was sent, run it again next tick.
- It POSTs {} to /api/git/branches/<branch>/merge?project=<repoRoot>. It NEVER sends `force`.
- A 5xx answer or a timeout is NOT yet a failure: the push may have landed (2026-11-04, twice). It asks the remote itself (fetch, ls-remote,
  is-ancestor): MERGED if the branch head is in the remote base, otherwise NOT MERGED (exit 4) and the caller retries once.
- Afterwards it proves the branch is an ancestor of the base. Exit 0 only if that holds.
- Every run appends one line to $BUILD_LOOP_DIR/merges.jsonl: when, branch, how long it waited for the lock, the HTTP status, how long the request took,
  the load average and io pressure, and which other heavy processes were running. That is the evidence for "are concurrent sessions slowing the pushes".
It does not restart anything: if the response lists restartNeeded plugins, it prints them and the owner decides.
Exit codes: 0 merged, 1 refused / not verified, 3 waited (lock busy, nothing sent), 4 route error and the branch is NOT in the remote base.
"""
import fcntl, json, os, re, subprocess, sys, time, urllib.error, urllib.parse, urllib.request

HEAVY = r'git (push|fetch|gc|repack)|node --test|mutate_strict|review-task|apply-task|verify-tick|merge_branch|llama-server|qemu'


def state_dir(env=None):
    env = os.environ if env is None else env
    return env.get('BUILD_LOOP_DIR') or os.path.join(env.get('HOME') or os.path.expanduser('~'), '.local', 'state', 'build-loop')


def host_snapshot(read=None, ps=None):
    """load average, io pressure (some avg10/avg60) and the heavy commands running now; every field None/[] when unreadable."""
    read = read or (lambda p: open(p).read())
    out = {'load1': None, 'ioSome10': None, 'ioSome60': None, 'heavy': []}
    try:
        out['load1'] = float(read('/proc/loadavg').split()[0])
    except Exception:
        pass
    try:
        m = re.search(r'some avg10=([\d.]+) avg60=([\d.]+)', read('/proc/pressure/io'))
        if m:
            out['ioSome10'], out['ioSome60'] = float(m.group(1)), float(m.group(2))
    except Exception:
        pass
    try:
        lines = (ps or (lambda: subprocess.run(['ps', '-eo', 'args'], capture_output=True, text=True, timeout=10).stdout))().splitlines()
        me = os.getpid()
        out['heavy'] = sorted({re.search(HEAVY, l).group(0) for l in lines if re.search(HEAVY, l) and str(me) not in l})
    except Exception:
        pass
    return out


def take_lock(directory, wait, who, sleep=time.sleep, now=time.time, poll=5):
    """flock the shared merge lock, waiting up to `wait` seconds. Returns (fd, waited, holder); fd is None when still busy."""
    os.makedirs(directory, exist_ok=True)
    path = os.path.join(directory, 'merge.lock')
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o644)
    start = now()
    while True:
        try:
            fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            os.ftruncate(fd, 0)
            os.write(fd, json.dumps({'who': who, 'pid': os.getpid(), 'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}).encode())
            return fd, round(now() - start, 1), None
        except OSError:
            if now() - start >= wait:
                try:
                    with open(path) as fh:
                        holder = fh.read().strip() or 'unknown'
                except OSError:
                    holder = 'unknown'
                os.close(fd)
                return None, round(now() - start, 1), holder
            sleep(poll)


def remote_has(project, sha, base, run=None):
    """True when `sha` is an ancestor of the REMOTE base head (judged from ls-remote, not from a possibly stale local ref)."""
    run = run or (lambda cmd, t=120: subprocess.run(cmd, capture_output=True, text=True, timeout=t))
    try:
        run(['git', '-C', project, 'fetch', '-q', 'origin'])
    except Exception:
        pass
    try:
        head = run(['git', '-C', project, 'ls-remote', 'origin', f'refs/heads/{base}']).stdout.split()[0]
    except Exception:
        return False
    return run(['git', '-C', project, 'merge-base', '--is-ancestor', sha, head]).returncode == 0


def log_line(directory, entry):
    try:
        with open(os.path.join(directory, 'merges.jsonl'), 'a') as f:
            f.write(json.dumps(entry) + '\n')
    except OSError:
        pass


def get_json(path):
    return json.load(urllib.request.urlopen('http://localhost:7420' + path, timeout=120))


def post_merge(url):
    req = urllib.request.Request(url, data=b'{}', headers={'Content-Type': 'application/json'}, method='POST')
    return json.load(urllib.request.urlopen(req, timeout=600))


def queue_dirs(root, registry=None):
    """The queue folders of a project: the pipelineDir its projects.json entry names first (2026-12-28: a queue folder is not always `<repo>-pipeline`), then the two usual places."""
    dirs = [os.path.join(root, 'queue'), os.path.join(root + '-pipeline', 'queue')]
    registry = registry or os.path.join(os.path.dirname(root), 'agent-manager', 'projects.json')
    try:
        with open(registry) as f:
            rows = json.load(f)
        rows = rows if isinstance(rows, list) else rows.get('projects', [])
        named = [os.path.join(p['pipelineDir'], 'queue') for p in rows if str(p.get('repoRoot') or '').rstrip('/') == root and p.get('pipelineDir')]
    except (OSError, ValueError, AttributeError, TypeError):
        named = []
    return named + [d for d in dirs if d not in named]


def saved_verdict(project, branch, sha):
    """The verdict record saved for this exact head, or None. The queue is inside the repo or in the `<repo>-pipeline` folder beside it."""
    root = project.rstrip('/')
    for path in [os.path.join(q, 'branch-verdicts.json') for q in queue_dirs(root)]:
        try:
            with open(path, encoding='utf-8') as fh:
                rec = (json.load(fh).get(branch) or {}).get(sha)
        except (OSError, ValueError, AttributeError):
            continue
        if isinstance(rec, dict):
            return rec
    return None


def direct_row(project, branch, sha, base, run=None):
    """The listing row of ONE branch, read from git and the verdict file. None when the remote has no such branch or git cannot answer."""
    run = run or (lambda cmd, t=120: subprocess.run(cmd, capture_output=True, text=True, timeout=t))
    git = ['git', '-C', project]
    try:
        heads = run(git + ['ls-remote', 'origin', f'refs/heads/{branch}'])
        head = heads.stdout.split()[0] if heads.returncode == 0 and heads.stdout.split() else ''
        if not head:
            return None
        full = run(git + ['rev-parse', '--verify', '--quiet', f'{sha}^{{commit}}']).stdout.strip()
        if full != head:   # the branch moved after the check
            return {'branch': branch, 'headSha': head, 'stale': True, 'mainBranch': base, 'project': {'repoRoot': project}}
        if run(git + ['fetch', '-q', 'origin', f'+refs/heads/{base}:refs/remotes/origin/{base}']).returncode != 0:
            return None
        tree = run(git + ['merge-tree', '--write-tree', '--name-only', f'origin/{base}', full]).returncode   # 0 clean, 1 conflict, anything else: git failed
        if tree not in (0, 1):
            return None
    except (OSError, subprocess.SubprocessError):
        return None
    rec = saved_verdict(project, branch, full) or {}
    return {'branch': branch, 'headSha': head, 'stale': False, 'verdict': rec.get('verdict'), 'source': rec.get('source'), 'willConflict': tree == 1,
            'mainBranch': base, 'project': {'repoRoot': project}}


def main(argv, env=None, get=get_json, post=post_merge, remote=remote_has, snapshot=host_snapshot, sleep=time.sleep, now=time.time, out=print, direct=direct_row):
    env = os.environ if env is None else env
    if len(argv) < 2:
        out(__doc__); return 2
    branch, sha = argv[0], argv[1]
    project = argv[argv.index('--project') + 1] if '--project' in argv else None
    wait = float(argv[argv.index('--lock-wait') + 1]) if '--lock-wait' in argv else 300.0
    d = state_dir(env)
    entry = {'at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'branch': branch, 'sha': sha[:8], 'project': project, 'status': None, 'requestS': None, 'result': None}

    use_direct = '--direct' in argv
    base_arg = argv[argv.index('--base') + 1] if '--base' in argv else None
    if use_direct and not (project and base_arg):
        out('--direct needs --project and --base'); return 2

    def find_row():
        if use_direct:
            return direct(project, branch, sha, base_arg)
        rows = get('/api/git/unmerged-branches?projects=all')
        rows = rows.get('branches', []) if isinstance(rows, dict) else rows   # the route now answers {branches, scan}
        return next((r for r in rows if r.get('branch') == branch and (not project or r['project']['repoRoot'] == project)), None)

    row = find_row()
    if not row and use_direct:
        out('REFUSED: the branch is not on the remote, or git could not check it'); return 1
    if not row:
        out('REFUSED: the branch is not on the Unmerged Branches list'); return 1
    project = project or row['project']['repoRoot']
    entry['project'] = project
    if not (row.get('headSha') or '').startswith(sha[:8]) or row.get('stale'):
        out(f'REFUSED: the listing head is {(row.get("headSha") or "")[:8]} (stale={row.get("stale")}), the check approved {sha[:8]}'); return 1
    if row.get('verdict') != 'merge' or row.get('source') not in ('chat', 'manual'):
        out(f'REFUSED: verdict is {row.get("verdict")} from {row.get("source")}, need a current chat/manual merge'); return 1
    if row.get('willConflict'):
        out('REFUSED: the listing says it conflicts with the base'); return 1

    fd, waited, holder = take_lock(d, wait, branch, sleep=sleep, now=now)
    entry['waitedLockS'] = waited
    if fd is None:
        entry['result'] = 'waited'; entry.update(snapshot()); entry['lockHolder'] = holder
        log_line(d, entry)
        out(f'WAITED: another session is merging ({holder}); nothing was sent, run this again next tick'); return 3
    try:
        # the lock holder may have just changed the base: re-read the listing so we never merge on a stale view
        if waited > 0:
            row2 = find_row()
            if not row2 or not (row2.get('headSha') or '').startswith(sha[:8]) or row2.get('stale') or row2.get('verdict') != 'merge' or row2.get('source') not in ('chat', 'manual') or row2.get('willConflict'):
                entry['result'] = 'refused-after-wait'; log_line(d, entry)
                out('REFUSED: after waiting for the merge lock the listing no longer shows this branch as a current, conflict-free merge'); return 1
            row = row2
        entry.update(snapshot())
        url = 'http://localhost:7420/api/git/branches/%s/merge?project=%s' % (urllib.parse.quote(branch, safe='/'), urllib.parse.quote(project, safe=''))
        base = row.get('mainBranch') or 'main'
        t0 = now()
        resp, code, err = None, None, None
        try:
            resp = post(url)
        except urllib.error.HTTPError as e:
            code, err = e.code, e.read()[:400].decode('utf8', 'replace')
        except Exception as e:
            code, err = 'error', str(e)[:300]
        entry['requestS'] = round(now() - t0, 1)
        if resp is None:
            entry['status'] = code
            server_side = code == 'error' or (isinstance(code, int) and code >= 500)
            if server_side:
                landed = remote(project, sha, base)
                entry['result'] = 'landed-despite-error' if landed else 'not-landed'
                log_line(d, entry)
                if landed:
                    out(f'MERGED despite the route answering {code}: the branch head is in the remote {base} (do not merge again)'); return 0
                out(f'NOT MERGED: the route answered {code} {err} and the branch head is not in the remote {base}; retry once on the next tick'); return 4
            entry['result'] = 'refused'; log_line(d, entry)
            out('MERGE REFUSED BY THE DASHBOARD', code, err); return 1
        entry['status'] = 200
        out('MERGE RESPONSE', json.dumps({k: resp.get(k) for k in ('succeeded', 'mainBranch', 'warnings', 'restartNeeded')}))
        base = resp.get('mainBranch') or base
        ok = remote(project, sha, base)
        entry['result'] = 'merged' if ok else 'not-verified'; log_line(d, entry)
        out('VERIFIED merged into origin/%s' % base if ok else 'NOT VERIFIED: the branch head is not an ancestor of origin/%s yet' % base)
        return 0 if ok else 1
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN); os.close(fd)
        except OSError:
            pass


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
