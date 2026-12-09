"""Read-only: every unticked Feature Forge checklist item whose task was archived or replaced, sorted into tick / lost work / cannot tell. Writes nothing."""
import json, glob, os, re, subprocess, sys
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
import os as _os, sys as _sys  # noqa: E401,E402
_SC = [_os.path.join(_os.path.dirname(_os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       _os.path.dirname(_os.path.realpath(_os.path.expanduser('~/.local/bin/skill-config')))]
_sys.path[:0] = [p for p in _SC if _os.path.isfile(_os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
G = value('REPOS', missing='{REPOS}'); F = G + '/feature-forge/features'
rec = {}
for root in glob.glob(G + '/*/queue') + glob.glob(G + '/*-pipeline/queue'):
    for f in glob.glob(root + '/*/*.json') + glob.glob(root + '/done/_*/*.json') + glob.glob(root + '/drafting/*/*.json'):
        st = f.split('/queue/')[1].rsplit('/', 1)[0]
        if st in ('worklogs', 'node-packages'): continue
        rec.setdefault(os.path.basename(f)[:-5], (st, f))
def load(tid):
    try: return json.load(open(rec[tid][1]))
    except Exception: return {}
def merged(tid):
    if tid not in rec: return None
    st = rec[tid][0]; r = load(tid)
    if st == 'done' and r.get('mergedAt'): return True
    return False
ID = re.compile(r'(adhoc-[a-z0-9-]+-\d{13}|HUB\d+-\d+[a-z0-9-]*)')
rows = []
for c in sorted(glob.glob(F + '/*/checklist.md')):
    slug = c.split('/')[-2]; text = open(c).read()
    for m in re.finditer(r'^- \[ \] (FF-\d+) (.*?)(?:<!--(.*?)-->)?$', text, re.M):
        meta = m.group(3) or ''; tm = re.search(r'task: ?(\S+)', meta)
        if not tm: continue
        tid = tm.group(1)
        if tid not in rec: continue
        if rec[tid][0] == 'done' and load(tid).get('mergedAt'):
            rows.append(('ITS OWN TASK IS MERGED (the page has not synced it)', slug[:48], m.group(1), m.group(2).strip()[:60], [], '')); continue
        if not rec[tid][0].startswith('done/_'): continue
        r = load(tid)
        reason = ' '.join(str(x) for x in [(r.get('manualArchive') or {}).get('reason'), r.get('supersededBy'), r.get('replacedBy')] + [h.get('detail') for h in (r.get('history') or [])[-4:]] if x)
        repl = [x for x in dict.fromkeys(ID.findall(reason)) if x != tid and x in rec]
        states = [(x, merged(x)) for x in repl]
        if repl and all(s for _, s in states): pile = 'TICK'
        elif repl and any(s for _, s in states): pile = 'PARTLY'
        elif repl: pile = 'REPLACEMENT NOT MERGED'
        elif re.search(r'replaced by|superseded|merged|already (built|on)', reason, re.I): pile = 'CANNOT TELL (reason names no task I can find)'
        else: pile = 'LOST WORK (archived, no replacement named)'
        rows.append((pile, slug[:48], m.group(1), m.group(2).strip()[:60], [x[-13:] + (':merged' if s else ':open') for x, s in states], reason[:110]))
order = ['ITS OWN TASK IS MERGED (the page has not synced it)', 'TICK', 'PARTLY', 'REPLACEMENT NOT MERGED', 'CANNOT TELL (reason names no task I can find)', 'LOST WORK (archived, no replacement named)']
for p in order:
    sel = [r for r in rows if r[0] == p]
    print(f'\n== {p}: {len(sel)}')
    for r in sel: print(f'  {r[1]} | {r[2]} {r[3]} | {r[4]} | {r[5]}')
print('\ntotal', len(rows))
