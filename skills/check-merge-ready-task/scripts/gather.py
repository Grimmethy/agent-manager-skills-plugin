#!/usr/bin/env python3
"""The deterministic half of /check-merge-ready-task.  READ-ONLY (it fetches, nothing else).

usage: gather.py <task id fragment>

Prints one line per check, `PASS|FAIL|NOTE <check>: <detail>`, then `GATHER fails=<n> notes=<n>`. A FAIL means the branch is NOT ready. A NOTE needs your judgement.
It does NOT run the tests or mutants: the skill tells you to do those in a trial-merge worktree.
"""
import json, os, re, subprocess, sys, time, urllib.request
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
STATUS = os.path.join(HERE, '..', '..', 'build-loop', 'scripts', 'task_status.py')
CORE = value('AM_REPO', missing='{AM_REPO}')
lines, fails, notes = [], 0, 0


def say(kind, check, detail):
    global fails, notes
    fails += kind == 'FAIL'
    notes += kind == 'NOTE'
    lines.append(f'{kind} {check}: {detail}')
    print(lines[-1])


def git(repo, *a, timeout=90):
    try:
        return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, timeout=timeout)
    except Exception as e:
        class R:  # noqa
            returncode, stdout, stderr = 1, '', str(e)
        return R()


def api(path):
    try:
        return json.load(urllib.request.urlopen('http://localhost:7420' + path, timeout=90))
    except Exception:
        return None


def strip_index(diff):
    return ''.join(l for l in diff.splitlines(True) if not l.startswith('index '))


def main():
    if len(sys.argv) < 2:
        print(__doc__); return 2
    frag = sys.argv[1]
    out = subprocess.run([sys.executable, STATUS, frag], capture_output=True, text=True).stdout
    head, _, rest = out.partition('\n')
    phase = head.split()[1] if head.startswith('PHASE') else 'unknown'
    if phase in ('not-found', 'unknown'):
        say('FAIL', 'record', f'no live record for "{frag}" ({phase})'); print(f'GATHER fails={fails} notes={notes}'); return 0
    info = json.loads(rest)
    say('PASS' if phase in ('verdict-merge', 'applied') else ('NOTE' if phase == 'verdict-hold' else 'FAIL'), 'phase', f'{phase} (need verdict-merge; applied or an automated hold are fine while you record your own verdict)')
    branch = info.get('branch')
    if not branch:
        say('FAIL', 'branch', 'the record names no pushed agent/* branch'); print(f'GATHER fails={fails} notes={notes}'); return 0
    # the project's repo root and base
    projects = json.load(open(f'{CORE}/projects.json'))
    proj = next((p for p in projects if p.get('label') == info['project']), None)
    repo = proj['repoRoot'] if proj else None
    if not repo:
        say('FAIL', 'project', f'no registered project {info["project"]}'); print(f'GATHER fails={fails} notes={notes}'); return 0
    git(repo, 'fetch', '-q', '--prune', 'origin')
    rows = api('/api/git/unmerged-branches?projects=all') or []
    rows = rows.get('branches', []) if isinstance(rows, dict) else rows  # 2026-12-08: route returns {branches, scan}
    row = next((r for r in rows if r.get('branch') == branch), None)
    if not row:
        # Another project's branch list is cached for up to 30 minutes and only refreshes on a kick (2026-11-16: a finished hub was missing from the list for ~25 min).
        # Ask the dashboard to refresh it (it coalesces repeated kicks) and look again for up to 90 s before calling the branch unlisted.
        api('/api/git/unmerged-branches?projects=all&kick=1')
        for _ in range(6):
            time.sleep(15)
            rows = api('/api/git/unmerged-branches?projects=all') or []
            rows = rows.get('branches', []) if isinstance(rows, dict) else rows  # 2026-12-08: route returns {branches, scan}
            row = next((r for r in rows if r.get('branch') == branch), None)
            if row:
                break
    base = (row or {}).get('mainBranch') or ('main' if git(repo, 'rev-parse', '--verify', 'origin/main').returncode == 0 else 'master')
    sha = git(repo, 'rev-parse', f'origin/{branch}').stdout.strip()
    if not sha:
        say('FAIL', 'branch', f'origin/{branch} does not exist'); print(f'GATHER fails={fails} notes={notes}'); return 0
    # 1 verdict
    if not row:
        say('FAIL', 'listing', 'the branch is not on the Unmerged Branches list (merged, discarded or the list is stale)')
    else:
        v = row.get('verdict')
        fresh = (row.get('headSha') or '') == sha and not row.get('stale')
        if v == 'merge' and row.get('source') in ('chat', 'manual') and fresh:
            say('PASS', 'verdict', f'merge by {row["source"]} for head {sha[:8]}')
        elif v == 'merge':
            say('NOTE', 'verdict', f'merge from {row.get("source")} (stale={row.get("stale")}); record your own chat verdict for head {sha[:8]} before merging')
        elif v == 'hold' and row.get('source') in ('worker', 'deterministic') and str((row.get('reasons') or [''])[0]).startswith('Automated check'):
            say('NOTE', 'verdict', f'automated hold ({(row.get("reasons") or [""])[0][:160]}): not a defect; your own chat verdict for head {sha[:8]} replaces it')
        else:
            say('FAIL', 'verdict', f'{v} from {row.get("source")} (stale={row.get("stale")}): {(row.get("reasons") or [""])[0][:200]}')
        if row.get('willConflict'):
            say('FAIL', 'conflict-flag', f'the list says it conflicts with {base}: {row.get("conflictFiles")}')
        hub = row.get('hub')
        if hub and not hub.get('readyToMerge'):
            say('FAIL', 'hub', f'hub {hub.get("id")} is not finished: {hub.get("progress")}')
        sib = [s for s in (row.get('hubSiblingConflicts') or []) if any(r.get('branch') == s for r in rows)]
        if sib:
            say('FAIL', 'hub-siblings', f'unmerged hub siblings would conflict: {sib}')
    # 2 identical to the reviewed diff
    rec_path = None
    for st in ('done', 'review', 'approved', 'blocked'):
        p = os.path.join(proj['pipelineDir'], 'queue', st, info['id'] + '.json')
        if os.path.exists(p):
            rec_path = p; break
    rec = json.load(open(rec_path)) if rec_path else {}
    shown = strip_index(git(repo, 'show', f'origin/{branch}', '--format=').stdout)
    if row and row.get('hub'):
        # a hub branch is many commits (one per piece, each with a `Task:` trailer) plus merge commits, so one record's rawDiff can never equal it: check it commit by commit
        sys.path.insert(0, HERE)
        import hubcheck
        for kind, check, detail in hubcheck.check_hub_commits(repo, f'origin/{base}', f'origin/{branch}', proj['pipelineDir']):
            say(kind, check, detail)
    elif rec.get('rawDiff'):
        same = strip_index(rec['rawDiff']) == shown
        say('PASS' if same else 'FAIL', 'reviewed-diff', 'the branch commit equals the diff the reviewers voted on' if same else 'the branch differs from the reviewed rawDiff (index lines ignored)')
    else:
        say('NOTE', 'reviewed-diff', 'the record has no rawDiff to compare with')
    # 3 shape of the branch
    ahead = git(repo, 'rev-list', '--count', f'origin/{base}..origin/{branch}').stdout.strip()
    merges = git(repo, 'rev-list', '--merges', '--count', f'origin/{base}..origin/{branch}').stdout.strip()
    behind = git(repo, 'rev-list', '--count', f'origin/{branch}..origin/{base}').stdout.strip()
    say('PASS' if merges == '0' else 'NOTE', 'commits', f'{ahead} ahead, {behind} behind {base}, {merges} merge commit(s)')
    mt = git(repo, 'merge-tree', '--write-tree', f'origin/{base}', f'origin/{branch}')
    say('PASS' if mt.returncode == 0 else 'FAIL', 'trial-merge', 'merge-tree is clean' if mt.returncode == 0 else 'merge-tree reports conflicts: ' + ' | '.join([l for l in mt.stdout.splitlines() if 'CONFLICT' in l][:3]))
    files = [f for f in git(repo, 'diff', '--name-only', f'origin/{base}...origin/{branch}').stdout.split('\n') if f]
    mb = git(repo, 'merge-base', f'origin/{base}', f'origin/{branch}').stdout.strip()
    moved = set(git(repo, 'diff', '--name-only', mb, f'origin/{base}').stdout.split('\n')) & set(files) if mb else set()
    if moved:
        say('NOTE', 'base-moved', f'{base} changed files this branch also touches since it branched: {sorted(moved)} -> run the tests on the trial merge, not on the branch alone')
    # 4 scope
    text = json.dumps(rec.get('promptContext') or '')
    m = re.search(r'FILES?:\s*([^\\\n]{3,400})', text)
    if m:
        named = re.findall(r'[\w./-]+\.(?:js|py|md|json|sh|mjs|html)', m.group(1))
        extra = [f for f in files if named and not any(f == n or f.endswith('/' + n) or f.startswith(n) for n in named) and not f.endswith('.test.js') and 'test_' not in f]
        if named and extra:
            say('NOTE', 'scope', f'files outside the FILES line of the task text: {extra[:8]}')
        else:
            say('PASS', 'scope', f'{len(files)} file(s), none outside the task text\'s FILES line' if named else f'{len(files)} file(s); no FILES line to compare')
    else:
        say('NOTE', 'scope', f'{len(files)} file(s); the task text has no FILES line')
    bad = [f for f in files if re.search(r'(^|/)(node_modules|\.venv|queue|task-logs|\.claude)(/|$)|(^|/)(\.env|plugins\.json|lanes\.json|projects\.json)$|\.(pem|key|p12)$', f)]
    say('FAIL' if bad else 'PASS', 'forbidden-paths', f'touches {bad}' if bad else 'no node_modules, .venv, queue, secrets or live config files')
    # 5 what the added lines do
    patch = git(repo, 'diff', f'origin/{base}...origin/{branch}', '-U0').stdout
    added = [l[1:] for l in patch.splitlines() if l.startswith('+') and not l.startswith('+++')]
    secret = [l for l in added if re.search(r'(api[_-]?key|secret|token|passw(or)?d)\s*[:=]\s*[\'"][A-Za-z0-9_\-]{16,}[\'"]|BEGIN (RSA |EC )?PRIVATE KEY|sk-[A-Za-z0-9]{20,}|ghp_[A-Za-z0-9]{20,}', l, re.I)]
    say('FAIL' if secret else 'PASS', 'secrets', f'{len(secret)} line(s) look like a credential: {secret[0][:80]!r}' if secret else 'no credential-looking line added')
    risky = {}
    for name, pat in (('rm -rf', r'rm\s+-rf'), ('git push/merge', r'git\s+(push|merge|reset --hard|stash)'), ('process.exit', r'process\.exit\('), ('child_process/subprocess', r'child_process|subprocess\.|spawnSync|execSync'),
                      ('network', r'https?://(?!localhost|127\.0\.0\.1)'), ('writes ~/.claude', r'\.claude')):
        n = sum(1 for l in added if re.search(pat, l))
        if n:
            risky[name] = n
    say('NOTE' if risky else 'PASS', 'risky-patterns', f'added lines match: {risky} (read them: a test fixture is fine, production code is not)' if risky else 'none of rm -rf, git push/merge, process.exit, subprocess, outside network or ~/.claude in added lines')
    big = [f for f in files if os.path.exists(os.path.join(repo, f)) and os.path.getsize(os.path.join(repo, f)) > 400_000]
    say('NOTE' if big else 'PASS', 'size', f'{len(added)} added lines; large file(s) in the working copy: {big}' if big else f'{len(added)} added lines, no large file')
    # 6 prerequisites and rivals
    for dep in rec.get('dependsOn') or []:
        o = subprocess.run([sys.executable, STATUS, dep[-40:]], capture_output=True, text=True).stdout.split('\n')[0]
        say('PASS' if ' merged ' in o + ' ' or 'not-found' in o else 'NOTE', 'dependsOn', f'{dep[-60:]}: {o}')
    pre = re.findall(r'PREREQUISITES?:\s*([^\\\n]{3,300})', text)
    if pre:
        say('NOTE', 'prerequisite-text', pre[0][:300] + '  (check by hand that the base already has it)')
    rivals = []
    for r in rows:
        if r.get('branch') == branch or (r.get('project') or {}).get('label') != info['project']:
            continue
        other = set(git(repo, 'diff', '--name-only', f'origin/{base}...origin/{r["branch"]}').stdout.split('\n')) & set(files)
        if other:
            rivals.append((r['branch'][-60:], r.get('verdict'), sorted(other)[:4]))
    say('NOTE' if rivals else 'PASS', 'rival-branches', f'open branches touching the same files: {rivals}' if rivals else 'no open branch in this project touches the same files')
    print(f'GATHER fails={fails} notes={notes} branch={branch} sha={sha[:8]} base={base} repo={repo}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
