#!/usr/bin/env python3
"""Pre-screen every undecided, bot-answered hold on the grill-bot review screen. Resumable; writes <out>/prescreen.json.
usage: prescreen.py <out dir> [--screen http://127.0.0.1:7467]
Per item: gather_discard dossier signals (hub retired, unreferenced new files, unused symbols, ahead/behind, pieces) and the covering-tests
differential (covering_diff.py). Run it DETACHED: setsid nohup python3 prescreen.py OUT > OUT/prescreen.log 2>&1 < /dev/null & disown
Run ONE copy only (two copies race on prescreen.json). Never use `pkill -f prescreen` from a shell whose own command line contains it."""
import json, os, subprocess, sys, urllib.request
out_dir = sys.argv[1]; screen = sys.argv[sys.argv.index('--screen') + 1] if '--screen' in sys.argv else 'http://127.0.0.1:7467'
S = os.path.expanduser('~/.claude/skills/investigate-discard/scripts/')
os.makedirs(out_dir, exist_ok=True)
d = json.load(urllib.request.urlopen(screen + '/api/items', timeout=30)); L = d if isinstance(d, list) else d.get('items', [])
json.dump(L, open(out_dir + '/items-now.json', 'w'))
todo = [i for i in L if not i.get('decision') and i.get('verdict')]
path = out_dir + '/prescreen.json'; res = json.load(open(path)) if os.path.exists(path) else {}
for n, i in enumerate(todo, 1):
    if i['id'] in res: continue
    r = {'project': i['project'], 'branch': i['branch'], 'bot': i['verdict'], 'level': i['level'], 'flags': i.get('flags'), 'sha': i['sha']}
    ex = subprocess.run(['git', '-C', i['project'], 'rev-parse', '-q', '--verify', 'origin/' + i['branch']], capture_output=True, text=True)
    r['branchExists'] = ex.returncode == 0; r['headMoved'] = ex.returncode == 0 and ex.stdout.strip() != i['sha']
    if not r['branchExists']:
        res[i['id']] = r; json.dump(res, open(path, 'w')); print(n, len(todo), i['id'], 'BRANCH GONE', flush=True); continue
    try:
        g = json.loads(subprocess.run(['python3', S + 'gather_discard.py', '--project', i['project'], '--branch', i['branch'], '--json'], capture_output=True, text=True, timeout=300).stdout or '{}')
        tr = (g.get('taskRecords') or [{}])[0] if g.get('taskRecords') else {}
        r['g'] = {k: g.get(k) for k in ('ahead', 'behind', 'unusedAddedSymbols', 'unreferencedNewFiles', 'addedFiles')}
        r['g'].update(retired=tr.get('terminalDisposition'), id=tr.get('id'), pieces=[(p.get('id', '')[-40:], p.get('status'), p.get('phase')) for p in (tr.get('pieces') or tr.get('subTasks') or [])][:8])
    except Exception as e: r['g'] = {'error': str(e)[:100]}
    try:
        p = subprocess.run(['python3', S + 'covering_diff.py', '--project', i['project'], '--branch', i['branch'], '--json', '--timeout', '200'], capture_output=True, text=True, timeout=700)
        c = json.loads(p.stdout or '{}'); r['c'] = {k: c.get(k) for k in ('result', 'newFailures', 'preExistingFailures', 'covering')}
    except Exception as e: r['c'] = {'error': str(e)[:100]}
    res[i['id']] = r; json.dump(res, open(path, 'w')); print(n, len(todo), i['id'], r['bot'], (r.get('c') or {}).get('result'), flush=True)
print('DONE', flush=True)
