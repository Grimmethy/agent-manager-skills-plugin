import json,os,subprocess,glob,urllib.request,urllib.parse,re,sys,time
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
AM=value('AM_REPO', missing='{AM_REPO}')
ps=json.load(open(AM+'/projects.json')); ps=ps if isinstance(ps,list) else ps.get('projects',[])
P={p.get('label'):p for p in ps}
RF=os.environ.get("FRICTION_RAISED_FROM","claude-code-session (friction report)")
T=[]
def add(repo,title,premium,why,keys,text): T.append(dict(repo=repo,title=title,premium=premium,why=why,keys=keys,text=text))

# Usage: python3 file_friction.py --check <tasks.json>   (search only: run this FIRST and read the matches)
#        python3 file_friction.py <tasks.json>           (files; run only after --check found no real duplicate)
# tasks.json = [{"repo": "<project label in agent-manager projects.json>", "title": "...", "premium": true|false, "why": "one line: why premium or not",
#                "keys": ["two words or phrases used to look for an open task that already covers it"], "text": "the task text: SAW / COST / WANTED / ACCEPTANCE",
#                optional "dependsOn": ["<task id in the SAME repo>", ...] (cross-repo dependsOn is not supported yet),
#                optional "blocks": ["<task id or Feature Forge feature name this fix unblocks>", ...], optional "severity": "red"|"orange"|"yellow"}]
# Every task is filed as kind friction. The Work queue and dispatch put a fix above a feature only when `blocks` names that feature or a task of it
# (owner 2026-12-14): a fix that names nothing sits below all features. severity: red blocks work now, orange blocks something not urgent, yellow blocks nothing.
# It looks for similar OPEN tasks first (prints them: read them, a real duplicate must not be filed), queues one adhoc task per entry in the repo
# that owns the fix, sets premium through the dashboard route when premium is true, re-reads the record, and prints one line per task.
# Blocking friction is premium without being asked; cosmetic or product friction is not. Say which in the report.
# --check (owner rule 2026-12-01): search only, file nothing. Run it first, read every match, then run without --check.
CHECK='--check' in sys.argv; args=[a for a in sys.argv[1:] if a!='--check']
if not args: sys.exit("usage: file_friction.py [--check] <tasks.json>")
for t in json.load(open(args[0])): add(t["repo"], t["title"], bool(t.get("premium")), t.get("why", ""), t.get("keys") or [t["title"][:30]], t["text"])
# A warning, never a refusal: the plan check parks a task whose plan has no P-4 line in this form, and it uses the task's own line when the text has one.
P4_FORM="P-4: <failure> -> caught by <event>, goes to <role>"
def p4_ok(text):
    line=next((l.strip() for l in (text or '').split('\n') if l.strip().startswith('P-4:')),None)
    if line is None: return False
    if re.match(r'P-4:\s*no new failure state\s*:\s*\S',line,re.I): return True
    parts=[c for c in line[4:].split(';') if c.strip()]
    return bool(parts) and all(re.search(r'caught by\s*[^,\s].*goes to\s*\S',c,re.I) for c in parts)
for t in T:
    if not p4_ok(t['text']): print(f"WARNING: no usable P-4 line in '{t['title'][:60]}': its plan can be parked. Add one line: {P4_FORM}; ... or 'P-4: no new failure state: <reason>'",file=sys.stderr)
# P-2 (warning only, same run as P-4): a finished patch that creates a new non-test .js/.ts/.py/.sh file must say why in a P-2 line.
P2_FORM="P-2: <language>, because <reason>"
def p2_missing(text):
    lines=(text or '').split('\n')
    if any(l.strip().startswith('P-2:') for l in lines): return []
    out=[]; cur=None
    for l in lines:
        s=l.strip()
        m=re.match(r'diff --git a/(\S+) b/(\S+)',s)
        if m: cur=m.group(2); continue
        if s.startswith('new file mode'):
            if cur is None: raise ValueError('new file mode with no diff --git header')
            base=os.path.basename(cur)
            if not cur.endswith(('.js','.ts','.py','.sh')): continue
            if re.search(r'(^|/)(tests?|__tests__)/',cur) or '.test.' in base or '.spec.' in base or base.startswith('test_'): continue
            out.append(cur)
    return out
for t in T:
    try: miss=p2_missing(t['text'])
    except Exception as e:
        print(f"WARNING: P-4 check could not read the diff in '{t['title'][:60]}' ({e}); the entry is still filed. Give the plan a line: {P4_FORM}",file=sys.stderr)
        continue
    for f in miss: print(f"WARNING: diff creates {f} but the plan has no P-2 line in '{t['title'][:60]}'; add a line starting \"{P2_FORM}\". The entry is still filed.",file=sys.stderr)
for t,src in zip(T,json.load(open(args[0]))): t.update({k:src[k] for k in ("kind","where","dependsOn","blocks","severity") if src.get(k)})   # optional gate fields
# The dedupe gate (missing-trigger sweep FF-1, owner grill 2026-12-08 Q10): one fingerprint ledger shared with the sweep. A known failure (same kind + where)
# or a strong match (every key in one open record) is a SIGHTING on that task, not a new filing; repeat sightings raise its priority (FF-2).
# Optional per entry: "kind" (default workaround) and "where" (the file, route or stage; default the first key). Skipped, with a note, until the gate is merged.
GATE=os.environ.get('DEDUPE_GATE_BIN') or value('REPOS', missing='{REPOS}')+'/agent-manager-pipeline-ops/bin/dedupe-gate.js'
def gate(cmd,obj):
    if not os.path.exists(GATE): return {'error':'dedupe gate not installed yet'}
    try: r=subprocess.run(['node',GATE,cmd,json.dumps(obj)],capture_output=True,text=True,timeout=int(os.environ.get('DEDUPE_GATE_TIMEOUT') or 120))
    except subprocess.TimeoutExpired: return {'error':'the dedupe gate did not answer in time (not run for this entry; any matches listed with it come from this script search of the queues)'}   # one slow gate must not end the run (friction row 2731); the limit stays 120 s unless a test sets it
    try: return json.loads(r.stdout.strip().splitlines()[-1])
    except Exception: return {'error':(r.stderr or r.stdout)[:160]}
def finding(t): return {'kind':t.get('kind') or 'workaround','where':t.get('where') or t['keys'][0],'repo':t['repo'],'keys':t['keys'],'title':t['title'],'whatSeen':t['title'],'by':RF,'blocksWork':t['premium']}
out=[]
for t in T:
    p=P[t['repo']]; q=p['pipelineDir']+'/queue'
    dup=[]
    # Open AND in-flight work (2026-12-07: a task already drafted and applied sits in done/ without mergedAt until it merges; filing again builds it twice).
    for st in ('adhoc','pending','needs-clarification','coordinating','blocked','drafting','review','approved','awaiting-confirm','done'):
        for f in glob.glob(f'{q}/{st}/*.json'):
            if st=='done' and os.path.getmtime(f) < time.time()-14*86400: continue   # only recent done records, the rest merged long ago
            try: s=open(f,errors='replace').read()
            except OSError: continue
            if st=='done' and '"mergedAt": "' in s: continue                            # merged: not in flight
            if any(k.lower() in s.lower() for k in t['keys'][:2]) and 'friction report, unattended feature-manager loop' not in s:
                dup.append(os.path.basename(f)[:60]+f' ({st})')
    # Feature Forge entries too (owner rule 2026-12-01: check existing requests before filing): request.md and checklist.md of every feature
    for d in glob.glob(value('REPOS', missing='{REPOS}')+'/feature-forge/features/*/'):
        try: s=''.join(open(d+n,errors='replace').read() for n in ('request.md','checklist.md') if os.path.exists(d+n))
        except OSError: continue
        if any(k.lower() in s.lower() for k in t['keys'][:2]):
            dup.append('FF:'+os.path.basename(d.rstrip('/'))[:60])
    t['dup']=dup[:5]
    if CHECK:
        g=gate('dry',finding(t))
        gl=f"gate: SIGHTING on {g['taskId']}" if g.get('action')=='sighted' else (f"gate: new (closest {(g.get('closest') or {}).get('id')})" if g.get('action')=='file' else f"gate: {g.get('error')}")
        out.append((t['repo'],t['title'][:70],'CHECK ONLY, not filed | '+gl,'',dup)); continue
    g=gate('check',finding(t))
    if g.get('action')=='sighted':
        lost=' (blocks NOT added to it)' if t.get('blocks') else ''
        out.append((t['repo'],t['title'][:50],f"SIGHTED {g['taskId']} ({g.get('sightings')} sightings), not filed{lost}",'',dup)); continue
    pc=f"{value('WORK', missing='{WORK}')}/friction/{re.sub(r'[^a-z0-9]+','-',t['title'].lower())[:50]}.json"
    json.dump({'rawText':t['text'],'raisedFrom':RF},open(pc,'w'))
    env=dict(os.environ,AGENT_MANAGER_REPO_ROOT=p['repoRoot'],AGENT_MANAGER_PIPELINE_DIR=p['pipelineDir'],AGENT_MANAGER_DOMAINS_PATH=p['pipelineDir']+'/task-domains.json')
    cmd=['node','src/queue-adhoc-task.js','--title',t['title'],'--prompt-context-file',pc,'--domain','adhoc','--kind','friction']
    if t.get('dependsOn'): cmd+=['--depends-on',','.join(t['dependsOn'])]
    if t.get('blocks'): cmd+=['--blocks',t['blocks'] if isinstance(t['blocks'],str) else ','.join(t['blocks'])]
    if t.get('severity'): cmd+=['--severity',t['severity']]
    r=subprocess.run(cmd,cwd=AM,env=env,capture_output=True,text=True,timeout=120)
    m=re.search(r'queued adhoc task:\s*(\S+\.json)',r.stdout)
    if not m: out.append((t['repo'],t['title'][:50],'FAILED',(r.stderr or r.stdout)[:160])); continue
    tid=os.path.basename(m.group(1))[:-5]; prem='no'
    if g.get('action')=='file': gate('filed',dict(finding(t),fingerprint=g['fingerprint'],taskId=tid))
    if t['premium']:
        req=urllib.request.Request(f"http://localhost:7420/api/task-anywhere/{urllib.parse.quote(tid)}/premium-priority?project={urllib.parse.quote(p['repoRoot'])}",data=json.dumps({'premium':True,'enabled':True,'by':'operator-ui'}).encode(),headers={'Content-Type':'application/json'},method='POST')
        try:
            with urllib.request.urlopen(req,timeout=60) as x: pass
        except Exception as e: prem=f'SET FAILED {e}'
    back=[g for g in glob.glob(f"{q}/*/{tid}.json")]
    rec=json.load(open(back[0])) if back else {}
    if t['premium']: prem='yes' if rec.get('premiumPriority') else 'NOT SET'
    blocked=','.join(rec.get('blocks') or []) or ('nothing: it sits below all features' if t['premium'] else 'nothing')
    out.append((t['repo'],tid,f"premium: {prem} | blocks: {blocked}",t['why'],t['dup']))
json.dump(out,open(value('WORK', missing='{WORK}')+'/friction/filed.json','w'),indent=1)
for o in out: print(o[0],'|',o[1][-70:],'|',o[2],'| similar open:',o[4] if len(o)>4 else '')
