#!/usr/bin/env python3
"""Send the owner's decisions on the grill-bot review screen to the dashboard as BRANCH VERDICTS (merge or discard).
usage: send_verdicts.py [--kind merge|discard|both] [--apply] [--screen URL] [--dashboard URL]
Default is a dry run that prints the plan. --apply sends. A verdict only recolours the branch card (Hold -> Merge or Discard bucket):
it merges nothing, deletes nothing, moves no remote ref. The dashboard's destructive Discard button is NEVER pressed here.
Guards, same as the screen's merge sender: the branch must still exist on origin and its head must equal the sha that was reviewed.
Records every attempt in the screen's review-actions.jsonl (kind merge-verdict | discard-verdict). Skips ids already sent ok."""
import json, os, subprocess, sys, urllib.request, urllib.error
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
from datetime import datetime, timezone
from urllib.parse import quote
A = sys.argv[1:]
kind = A[A.index('--kind') + 1] if '--kind' in A else 'both'
screen = A[A.index('--screen') + 1] if '--screen' in A else 'http://127.0.0.1:7467'
dash = A[A.index('--dashboard') + 1] if '--dashboard' in A else 'http://localhost:7420'
apply_ = '--apply' in A
ACTIONS = value('REPOS', missing='{REPOS}') + '/feature-forge/features/grill-bot-auto-grill-that-answers-as-the-owner/review-actions.jsonl'
d = json.load(urllib.request.urlopen(screen + '/api/items', timeout=30)); L = d if isinstance(d, list) else d.get('items', [])
sent = set()
try:
    for line in open(ACTIONS):
        r = json.loads(line)
        if r.get('ok') and r.get('kind') in ('merge-verdict', 'discard-verdict'): sent.add((r['id'], r['kind']))
except FileNotFoundError: pass
def head(project, branch):
    r = subprocess.run(['git', '-C', project, 'ls-remote', 'origin', 'refs/heads/' + branch], capture_output=True, text=True, timeout=30)
    for ln in r.stdout.splitlines():
        p = ln.split()
        if len(p) >= 2 and p[1] == 'refs/heads/' + branch: return p[0]
    return None
plan = [i for i in L if i.get('final') in ('merge', 'discard') and (kind == 'both' or kind == i['final']) and (i['id'], i['final'] + '-verdict') not in sent]
print('%d decision(s) to send (%s)' % (len(plan), kind))
ok = 0
for i in plan:
    act = i['final']; h = head(i['project'], i['branch']); tag = '%s %s %s' % (act.upper(), i['id'], i['branch'][22:80])
    if h is None: print('REFUSED (branch gone)  ', tag); continue
    if h != i['sha']: print('REFUSED (head moved)   ', tag); continue
    if not apply_: print('would send             ', tag); continue
    note = ((i.get('decision') or {}).get('note') or act)
    body = {'verdict': act, 'source': 'manual', 'project': i['project'], 'sha': i['sha'],
            'reasons': ['Owner decision on the grill-bot review screen at %s: %s' % ((i.get('decision') or {}).get('at'), note), 'Reviewed head %s' % i['sha'][:8]]}
    url = '%s/api/git/branches/%s/verdict?project=%s' % (dash.rstrip('/'), quote(i['branch'], safe=''), quote(i['project'], safe=''))
    req = urllib.request.Request(url, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'}, method='POST')
    try:
        with urllib.request.urlopen(req, timeout=60) as resp: status, ans = resp.status, json.loads(resp.read() or '{}')
    except urllib.error.HTTPError as e:
        status = e.code
        try: ans = json.loads(e.read() or '{}')
        except Exception: ans = {}
    except Exception as e: status, ans = None, {'reason': '%s: %s' % (type(e).__name__, e)}
    good = bool(ans.get('succeeded')) and status is not None and 200 <= status < 300
    ok += good
    row = {'id': i['id'], 'branch': i['branch'], 'sha': i['sha'], 'kind': act + '-verdict', 'ok': good, 'status': status, 'pending': bool(ans.get('pending')),
           'reason': ans.get('reason') or '', 'at': datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'), 'via': 'review-holds/send_verdicts.py'}
    with open(ACTIONS, 'a') as f: f.write(json.dumps(row) + '\n')
    print('SENT ok' if good else 'FAILED %s %s' % (status, row['reason'][:80]), tag)
if apply_: print('%d of %d sent ok' % (ok, len(plan)))
