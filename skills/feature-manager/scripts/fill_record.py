#!/usr/bin/env python3
"""fill_record.py <task record .json> <spec .json>

Puts a hand-carried change onto a task record in the exact shape the real review reads (used by carry.sh; see references/hand-carry.md).
spec keys (all required):
  diffFile  path of the patch (git show HEAD --format="" from the scratch worktree)
  orient    the orient report: CURRENT STATE / KEY FILES/SYMBOLS / EXISTING PATTERN TO MIRROR / EDIT LOCATION(S) / OPEN QUESTION
  plan      the numbered plan (the CRITERIA block is added from 'criteria')
  criteria  list of acceptance criteria, one sentence each
  premium   optional, default true: false for cosmetic or tuning work
  principles optional: [{"id": "P-4", "answer": "<who responds to each failure state>"}, ...] the principles (skills/principles) the change cites. Stored as
            task.plan.principles, where the principle review reads them: a cited principle with a non-empty answer passes its check and the answer is
            recorded as the response; an uncited one the diff touches still fails. Only cite what is true: the answer is read by the owner.
  summary   what was done and measured, ending with an 'Acceptance:' block that has ONE numbered line per criterion, in order:
            '<n>. <the criterion, word for word> -- ran <the exact command> (<which tests>) -- PASS'
Every claim in the summary must be something you actually ran against this diff. The review catches the rest, at the cost of a round.
"""
import datetime
import json
import subprocess
import sys
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
import os as _os, sys as _sys  # noqa: E401,E402
_SC = [_os.path.join(_os.path.dirname(_os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       _os.path.dirname(_os.path.realpath(_os.path.expanduser('~/.local/bin/skill-config')))]
_sys.path[:0] = [p for p in _SC if _os.path.isfile(_os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

CORE = value('AM_REPO', missing='{AM_REPO}')

if len(sys.argv) != 3:
    print(__doc__)
    sys.exit(1)
rec_path, spec = sys.argv[1], json.load(open(sys.argv[2]))
missing = [k for k in ('diffFile', 'orient', 'plan', 'criteria', 'summary') if not spec.get(k)]
if missing:
    print('spec is missing:', ', '.join(missing))
    sys.exit(1)
task = json.load(open(rec_path))
diff = open(spec['diffFile']).read()
if not diff.strip():
    print('the diff file is empty: commit the change in the scratch worktree and write it with: git show HEAD --format="" > <diffFile>')
    sys.exit(1)
criteria = list(spec['criteria'])
summary = spec['summary']
plan = spec['plan'].rstrip() + '\nCRITERIA:\n' + '\n'.join('- ' + c for c in criteria)
now = lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%S.000Z')
parse = subprocess.run(
    ['node', '-e', "const {parseAcceptanceBlock}=require('%s/src/acceptance-criteria.js');let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(parseAcceptanceBlock(s))))" % CORE],
    input=summary, capture_output=True, text=True)
try:
    results = json.loads(parse.stdout)
except ValueError:
    print('could not parse the Acceptance block of the summary:', parse.stderr[:300])
    sys.exit(1)
if len(results) != len(criteria) or not all(r.get('pass') for r in results):
    print('the Acceptance block does not have one passing line per criterion (%d criteria, results %s). Fix the summary: one numbered line per criterion, each ending in PASS.'
          % (len(criteria), [r.get('pass') for r in results]))
    sys.exit(1)
principles = spec.get('principles') or []
for p in principles:
    if not (isinstance(p, dict) and isinstance(p.get('id'), str) and p['id'].startswith('P-') and str(p.get('answer', '')).strip()):
        print("each 'principles' entry needs an id like 'P-4' and a non-empty answer: %r" % (p,))
        sys.exit(1)
if principles:
    task['plan'] = dict(task.get('plan') or {}, principles=[{'id': p['id'], 'answer': p['answer'].strip()} for p in principles])
task.update({
    'orientNotes': spec['orient'], 'oriented': True, 'planResponse': plan, 'lastGoodPlan': plan, 'acceptanceCriteria': criteria,
    'acceptanceCriteriaSource': 'plan-derived', 'adhocResolution': 'implemented', 'rawDiff': diff,
    'implementResponse': summary + '\n\n=== DIFF ===\n' + diff, 'acceptanceResults': results,
})
for key in ('localVotes', 'blockedReason', 'localVerdict', 'reviewedAt', 'voteErrors'):
    task.pop(key, None)
if spec.get('premium', True):          # a carried fix is normally premium (it is carried because something waits on it); say "premium": false in the spec for the rest
    task['premiumPriority'] = True
task['status'] = 'review'
history = task.setdefault('history', [])
for stage, detail in (('draft-started', 'operator attempt (act-as-local-agent)'), ('orient-done', 'performed directly by the operator, not delegated'),
                      ('plan-done', '1 attempt(s), %d chars, grounded' % len(plan)),
                      ('implement-done', 'operator implemented in a scratch worktree; diff %d lines' % diff.count('\n'))):
    history.append({'stage': stage, 'at': now(), 'detail': detail})
json.dump(task, open(rec_path, 'w'), indent=2)
print('record filled: %d criteria, all with a PASS line' % len(criteria))
