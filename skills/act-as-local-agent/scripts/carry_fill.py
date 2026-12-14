#!/usr/bin/env python3
"""Fill the scratch task record of a hand carry from the committed worktree.

Usage: carry_fill.py <carry dir>. The carry dir holds wt/ (your commit is HEAD), pipeline/queue/adhoc/<record>.json and notes.json
{"orient": "...", "plan": "... ending in a CRITERIA: block", "summary": "... with an Acceptance: block"}. Writes <carry dir>/task.json."""
import datetime
import glob
import json
import subprocess
import sys

d = sys.argv[1]
task = json.load(open(glob.glob(d + '/pipeline/queue/adhoc/*.json')[0]))
notes = json.load(open(d + '/notes.json'))
diff = subprocess.run(['git', '-C', d + '/wt', 'show', 'HEAD', '--format='], capture_output=True, text=True, check=True).stdout
repos = subprocess.run(['skill-config', 'get', 'REPOS'], capture_output=True, text=True, check=True).stdout.strip()
parse = "const {parseAcceptanceBlock}=require(process.argv[1]);let s='';process.stdin.on('data',c=>s+=c).on('end',()=>console.log(JSON.stringify(parseAcceptanceBlock(s))))"
results = json.loads(subprocess.run(['node', '-e', parse, repos + '/agent-manager/src/acceptance-criteria.js'], input=notes['summary'],
                                    capture_output=True, text=True, check=True).stdout)
criteria = [line[2:] for line in notes['plan'].split('CRITERIA:\n')[1].splitlines() if line.startswith('- ')]
task.update(orientNotes=notes['orient'], oriented=True, planResponse=notes['plan'], lastGoodPlan=notes['plan'], acceptanceCriteria=criteria,
            acceptanceCriteriaSource='plan-derived', adhocResolution='implemented', rawDiff=diff,
            implementResponse=notes['summary'] + '\n\n=== DIFF ===\n' + diff, acceptanceResults=results)
if not isinstance(task.get('plan'), dict):
    task['plan'] = {'principles': notes.get('principles', [])}
now = datetime.datetime.now(datetime.timezone.utc).isoformat()
for stage, detail in (('draft-started', 'operator attempt (act-as-local-agent)'), ('orient-done', 'by the operator'), ('plan-done', 'by the operator'),
                      ('implement-done', 'by the operator')):
    task.setdefault('history', []).append({'stage': stage, 'at': now, 'detail': detail})
json.dump(task, open(d + '/task.json', 'w'), indent=1)
print('results', [r.get('pass') for r in results], 'diff', len(diff))
