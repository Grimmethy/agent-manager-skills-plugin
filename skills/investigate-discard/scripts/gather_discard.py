#!/usr/bin/env python3
"""Read-only dossier for ONE discarded (or discard-bound) agent/* branch: what the branch is, where it came from,
why the pipeline left it unfinished, and what happened to the work around it.

usage: gather_discard.py --project <repo root | label> --branch <agent/...> [--json]

Everything is read-only: git fetch/diff/grep, the project's pipeline queue files, the Needs-Work ledger and judge fact pack.
It prints a human summary and, with --json, the same facts as one JSON object (the investigation's evidence).
It never discards, deletes, merges, edits a record or calls a mutating route."""
import argparse
import glob
import json
import os
import re
import subprocess
import sys
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

PROJECTS = value('AM_REPO', missing='{AM_REPO}') + '/projects.json'
STATE = os.path.expanduser('~/.local/state/pipeline-ops')
STOP = {'the', 'and', 'for', 'with', 'from', 'into', 'that', 'this', 'not', 'are', 'was', 'its', 'agent', 'decompose', 'adhoc', 'task', 'tasks'}


def git(repo, *args, timeout=60):
    try:
        r = subprocess.run(['git', '-C', repo] + list(args), capture_output=True, text=True, timeout=timeout)
        return r.stdout.strip() if r.returncode == 0 else ''
    except Exception:
        return ''


def load_project(key):
    data = json.load(open(PROJECTS))
    items = data if isinstance(data, list) else data.get('projects', [])
    for p in items:
        if key in (p.get('repoRoot'), p.get('label')) or (p.get('repoRoot') or '').rstrip('/').endswith('/' + key):
            return p
    raise SystemExit('unknown project: %s' % key)


def main_branch(repo):
    for m in ('main', 'master'):
        if git(repo, 'rev-parse', '-q', '--verify', 'origin/' + m):
            return m
    return ''


def read_json(path):
    try:
        return json.load(open(path))
    except Exception:
        return None


def record_summary(path, tail=6):
    d = read_json(path)
    if not isinstance(d, dict):
        return None
    pc = d.get('promptContext') or {}
    raw = (pc.get('rawText') if isinstance(pc, dict) else '') or ''
    hist = [{'at': (h.get('at') or '')[:19], 'stage': h.get('stage'), 'detail': str(h.get('detail'))[:300]} for h in d.get('history', [])]
    return {'file': path, 'id': d.get('id'), 'title': (d.get('title') or '')[:160], 'source': d.get('source'),
            'createdAt': d.get('createdAt'), 'status': d.get('status'), 'terminalDisposition': d.get('terminalDisposition'),
            'raisedFrom': d.get('raisedFrom'), 'rawText': raw[:500], 'historyTail': hist[-tail:],
            'subTasks': [{'id': s.get('id'), 'phase': s.get('phase'), 'status': s.get('status')} for s in d.get('subTasks', [])],
            'manualArchive': d.get('manualArchive'), 'inertAdditions': d.get('inertAdditions'),
            'executedVerification': (d.get('executedVerification') or {}).get('reasons'),
            'blockedReason': str(d.get('blockedReason') or '')[:300]}


def find_records(qdir, task_id):
    out = []
    for pat in ('*/%s.json', 'done/_archived*/%s.json', 'done/_archived/*/%s.json'):
        out += glob.glob(os.path.join(qdir, pat % task_id))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--project', required=True)
    ap.add_argument('--branch', required=True)
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    proj = load_project(a.project)
    repo, qdir = proj['repoRoot'], os.path.join(proj['pipelineDir'], 'queue')
    git(repo, 'fetch', '-q', 'origin', timeout=120)
    mb = main_branch(repo)
    ref = 'origin/' + a.branch
    out = {'project': proj.get('label'), 'repo': repo, 'branch': a.branch}

    # 1. the branch itself
    tip = git(repo, 'rev-parse', '-q', '--verify', ref)
    out['branchExists'] = bool(tip)
    if tip:
        out['sha'] = tip
        out['behind'] = int(git(repo, 'rev-list', '--count', '%s..origin/%s' % (ref, mb)) or 0)
        out['ahead'] = int(git(repo, 'rev-list', '--count', 'origin/%s..%s' % (mb, ref)) or 0)
        out['tipDate'] = git(repo, 'log', '-1', '--format=%cI', ref)
        out['commits'] = git(repo, 'log', '--format=%s', 'origin/%s..%s' % (mb, ref)).splitlines()[:12]
        out['files'] = git(repo, 'diff', '--name-only', 'origin/%s...%s' % (mb, ref)).splitlines()
        out['diffStat'] = git(repo, 'diff', '--shortstat', 'origin/%s...%s' % (mb, ref))
        diff = git(repo, 'diff', '-U0', 'origin/%s...%s' % (mb, ref), timeout=120)
        added_files = git(repo, 'diff', '--name-only', '--diff-filter=A', 'origin/%s...%s' % (mb, ref)).splitlines()
        symbols = set(re.findall(r'^\+\s*(?:export\s+(?:async\s+)?(?:function|const|class)\s+(\w+)|def\s+(\w+)|(?:async\s+)?function\s+(\w+))', diff, re.M))
        names = sorted({n for t in symbols for n in t if n and not n.startswith('_')})[:12]
        callers = {}
        for n in names:
            # every mention of the name at the branch tip; drop its definition lines and export lists, keep real uses (also in changed files)
            hits = git(repo, 'grep', '-n', '-w', n, ref, '--', '.').splitlines()
            uses = []
            for h in hits:
                body = h.split(':', 2)
                if len(body) < 3:
                    continue
                path, line = (body[0][len(ref) + 1:] if body[0].startswith(ref + ':') else body[0]), body[2]
                if re.search(r'(^|\s)(export\s+)?(async\s+)?(function|const|let|class|def)\s+%s\b' % re.escape(n), line):
                    continue   # the definition itself
                if re.search(r'module\.exports|^\s*export\s*\{', line):
                    continue   # an export list is not a use
                if re.match(r'^\s*(//|\*|#|/\*|""")', line):
                    continue   # a comment line is not a use
                uses.append('%s:%s' % (path, body[1]))
            callers[n] = uses[:5]
        out['addedSymbols'] = {n: {'usesBesideDefinition': c} for n, c in callers.items()}
        out['unusedAddedSymbols'] = [n for n, c in callers.items() if not c]
        out['addedFiles'] = added_files
        # New code files that no other non-test, non-doc file at the branch tip mentions by name: nothing loads them (migrations and tests are loaded by convention)
        unref = []
        skip_name = re.compile(r'(^|/)(tests?|__tests__)/|\.test\.|\.check\.|_test\.|(^|/)test_|\.d\.ts$')
        for f in added_files:
            if not re.search(r'\.(js|mjs|cjs|ts|tsx|jsx|py)$', f) or skip_name.search(f):
                continue
            stem = re.sub(r'\.[^.]+$', '', os.path.basename(f))
            hits = []
            for h in git(repo, 'grep', '-l', '-w', stem, ref, '--', '.').splitlines():
                hp = h[len(ref) + 1:] if h.startswith(ref + ':') else h
                if hp != f and not re.search(r'\.(md|txt|json)$', hp) and not skip_name.search(hp):
                    hits.append(hp)
            if not hits:
                unref.append(f)
        out['unreferencedNewFiles'] = unref
        has_test = any(re.search(r'(^|/)(tests?|__tests__)/|\.test\.|_test\.|test_', f) for f in out['files'])
        out['touchesTest'] = has_test
        out['claimsTestInCommit'] = any(re.search(r'\btests?\b', c, re.I) for c in out['commits']) and not has_test
        # 2. same-problem siblings: other open agent/* branches sharing files or several name words
        words = {w for w in re.findall(r'[a-z]{4,}', a.branch.lower()) if w not in STOP}
        all_b = [b.strip() for b in git(repo, 'branch', '-r', '--list', 'origin/agent/*').splitlines() if '->' not in b]
        freq = {}
        for b in all_b:
            for w in {w for w in re.findall(r'[a-z]{4,}', b.lower()) if w not in STOP}:
                freq[w] = freq.get(w, 0) + 1
        sibs = []
        for b in all_b:
            if b == ref:
                continue
            bw = {w for w in re.findall(r'[a-z]{4,}', b.lower()) if w not in STOP}
            rare = sorted(w for w in (words & bw) if 2 <= freq.get(w, 0) <= 4)   # a word only a few open branches share is a topic, not noise
            files2 = set(git(repo, 'diff', '--name-only', 'origin/%s...%s' % (mb, b)).splitlines())
            overlap = sorted(files2 & set(out['files']))
            if rare or overlap:
                sibs.append({'branch': b[len('origin/'):], 'sharedRareWords': rare, 'overlapFiles': overlap[:4]})
        out['siblings'] = sibs[:8]

    # 3. the task chain
    slug = a.branch[len('agent/'):] if a.branch.startswith('agent/') else a.branch
    ids = [slug]
    if slug.startswith('decompose-'):
        ids.append(slug[len('decompose-'):])
    recs = []
    for i in ids:
        for f in find_records(qdir, i):
            r = record_summary(f)
            if r and r['id'] and r['id'] not in {x['id'] for x in recs}:
                recs.append(r)
    out['taskRecords'] = recs
    pieces = []
    for r in recs:
        for s in r['subTasks']:
            for f in find_records(qdir, s['id']):
                pr = record_summary(f, tail=4)
                if pr:
                    pieces.append(pr)
    out['pieceRecords'] = pieces
    # originals this task replaced (a 'replaced-by <id>' link on another record)
    repl = []
    for r in recs:
        tid = r['id'] or ''
        if not tid:
            continue
        for f in glob.glob(os.path.join(qdir, 'done', '*.json')) + glob.glob(os.path.join(qdir, 'done', '_archived*', '*.json')):
            try:
                txt = open(f).read()
            except Exception:
                continue
            if 'replaced-by ' + tid in txt:
                o = record_summary(f, tail=3)
                if o:
                    repl.append(o)
    out['replacedOriginals'] = repl[:4]

    # 4. what the Needs-Work worker and its judge saw
    rows = []
    try:
        for line in open(os.path.join(STATE, 'needswork-ledger.jsonl')):
            if a.branch in line:
                r = json.loads(line)
                if r.get('branch') == a.branch:
                    rows.append({'at': r.get('at'), 'outcome': r.get('outcome'), 'sha': (r.get('sha') or '')[:8], 'reason': (r.get('reason') or '')[:200]})
    except Exception:
        pass
    out['needsWorkLedgerTail'] = rows[-4:]
    if tip:
        for f in glob.glob(os.path.join(STATE, 'needswork-judge', '*.json')):
            d = read_json(f)
            if isinstance(d, dict) and d.get('headSha') == tip:
                out['factPack'] = {k: d.get(k) for k in ('behind', 'changed', 'rivals', 'superseded', 'tests', 'trial', 'committedAt')}
                break

    if a.json:
        print(json.dumps(out, indent=1, default=str))
        return
    print('BRANCH', a.branch, '| project', proj.get('label'), '| exists on origin:', out['branchExists'])
    if tip:
        print(' ahead/behind: %s/%s | tip %s | %s' % (out['ahead'], out['behind'], out['tipDate'][:10], out['diffStat']))
        print(' commits:', *['\n   ' + c for c in out['commits'][:6]])
        print(' files:', ', '.join(out['files'][:8]))
        print(' touches a test:', out['touchesTest'], '| commit claims a test the diff lacks:', out['claimsTestInCommit'])
        print(' added symbols with NO user in another file:', out['unusedAddedSymbols'] or 'none found')
        print(' same-problem siblings / overlapping branches:', [s['branch'][-48:] for s in out['siblings']] or 'none')
    for r in recs:
        print('TASK', r['id'], '|', r['status'], r['terminalDisposition'], '| created', (r['createdAt'] or '')[:10], '| source', r['source'])
        print('   ', r['title'][:120])
        for h in r['historyTail']:
            print('    ', h['at'][5:16], h['stage'], h['detail'][:160].replace('\n', ' '))
        print('    pieces:', [(s['id'][:28], s['phase'], s['status']) for s in r['subTasks']])
        if r['manualArchive']:
            print('    archived:', str(r['manualArchive'])[:260])
    for o in out['replacedOriginals']:
        print('REPLACED ORIGINAL', o['id'], '|', o['status'], o['terminalDisposition'], '|', [(h['stage'], h['detail'][:70]) for h in o['historyTail']][-2:])
    print('NEEDS-WORK LEDGER:', out['needsWorkLedgerTail'][-2:])
    print('FACT PACK:', out.get('factPack'))


if __name__ == '__main__':
    sys.exit(main())
