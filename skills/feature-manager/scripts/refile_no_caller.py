# refile_no_caller.py <number> <repo path> <pipeline dir> <sentence>: refile a waiting chain step whose text lacks the accepted "with no caller yet" words; moves the waits, archives the old one
import json,glob,os,subprocess,sys,urllib.request,urllib.parse
N,R,PD,SENT=sys.argv[1:5]; Q=PD+'/queue/'; P='?project='+urllib.parse.quote(R); S=__import__("tempfile").mkdtemp()
f=[x for x in glob.glob(Q+'*/*'+N+'.json') if 'worklogs' not in x]; f=f[0] if f else sys.exit('not waiting (a lane has it)'); st=f[len(Q):].split('/')[0]; r=json.load(open(f)); t=r['promptContext']['rawText']
assert 'with no caller yet' in SENT
import re
m=re.search(r'\nFiles:[^\n]*',t); t=(t[:m.start()]+'\n\n'+SENT+t[m.start():]) if m else t+'\n\n'+SENT
def post(p,b):
    q=urllib.request.Request('http://127.0.0.1:7420'+p,json.dumps(b).encode(),{'content-type':'application/json'})
    try: return urllib.request.urlopen(q,timeout=30).read().decode()[:150]
    except urllib.error.HTTPError as e: return str(e.code)+e.read().decode()[:300]
if st in('blocked','needs-clarification'):
    print(post(f'/api/task/{st}/{r["id"]}/amend',{'project':R,'reason':'wording the no-caller rule reads','rawText':t,'causeFixed':'text says with no caller yet'}))
    if os.path.exists(f) and st=='blocked': print(post(f'/api/task/blocked/{r["id"]}/requeue'+P,{}))
    sys.exit()
assert st in('adhoc','pending'),st
assert not r.get('dependsOn'),'has waits of its own'
pc={'rawText':t,'raisedFrom':'critical slot manager; replaces '+r['id']}
ac=r['promptContext'].get('acceptanceCriteria') or r.get('acceptanceCriteria')
if ac: pc['acceptanceCriteria']=ac
json.dump(pc,open(S+'/nc.json','w')); env=dict(os.environ,AGENT_MANAGER_REPO_ROOT=R,AGENT_MANAGER_PIPELINE_DIR=PD,AGENT_MANAGER_DOMAINS_PATH=PD+'/task-domains.json')
p=subprocess.run(['node','src/queue-adhoc-task.js','--title',r['title'][:90]+', no caller yet','--prompt-context-file',S+'/nc.json','--domain','adhoc','--premium'],env=env,cwd=subprocess.run(['skill-config','get','AM_REPO'],capture_output=True,text=True).stdout.strip(),capture_output=True,text=True,timeout=60)
n=os.path.basename(p.stdout.strip().split()[-1])[:-5] if p.stdout.strip() else ''; assert n and glob.glob(Q+'adhoc/'+n+'.json'),p.stdout+p.stderr
ok=True
for g in glob.glob(Q+'adhoc/*.json')+glob.glob(Q+'pending/*.json'):
    try: d=json.load(open(g))
    except Exception: continue
    if r['id'] in (d.get('dependsOn') or []):
        i=d['id']; post(f'/api/task-anywhere/{i}/depends-on'+P,{'taskId':n}); post(f'/api/task-anywhere/{i}/depends-on'+P,{'taskId':r['id'],'remove':True}); e=json.load(open(g))['dependsOn']; ok&=n in e and r['id'] not in e; print('waits moved',i[-20:],[x[-15:] for x in e])
if ok: print(post(f'/api/task/{st}/{r["id"]}/archive'+P,{'reason':'replaced by '+n+' (wording the review accepts)','dependents':'keep'}))
print('NEW',n[-13:])
