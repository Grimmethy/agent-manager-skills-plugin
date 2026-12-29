# refile_with_text.py <number>: refile a waiting step (adhoc or pending) with a new text, move its followers, archive the old one. env RT_R repo, RT_PD pipeline, RT_AM agent-manager checkout, RT_DIR folder with rt_texts.json {number:{title,text,depends[],acceptance[]}}
import json,glob,os,subprocess,sys,urllib.request,urllib.parse
N=sys.argv[1]; S=os.environ['RT_DIR']; R=os.environ['RT_R']; PD=os.environ['RT_PD']; Q=PD+'/queue/'; P='?project='+urllib.parse.quote(R)
f=(glob.glob(Q+'adhoc/*'+N+'.json')+glob.glob(Q+'pending/*'+N+'.json'))[0]; ST=f.split('/')[-2]; r=json.load(open(f)); t=r['promptContext']['rawText']
T=json.load(open(S+'/rt_texts.json')); t=T[N]['text']; r['promptContext']['acceptanceCriteria']=T[N]['acceptance']; r['dependsOn']=[json.load(open([g for g in glob.glob(Q+'*/*'+x+'.json') if 'worklogs' not in g][0]))['id'] if x[:3]=='179' else x for x in T[N]['depends']]
if T[N].get('title'): r['title']=T[N]['title']
json.dump([{'title':r['title'],'text':t}],open(S+'/rt_g.json','w')); o=subprocess.run(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'plan_guard_check.js'),R,S+'/rt_g.json'],capture_output=True,text=True); print((o.stdout+o.stderr)[-500:])
if 'REFUSED' in o.stdout+o.stderr or o.returncode: sys.exit('stopped')
if len(sys.argv)>2 and sys.argv[2]=='show': print(t[600:]); print(r.get('dependsOn'), r.get('prerequisiteHubs')); sys.exit()
def post(p,b):
    q=urllib.request.Request('http://127.0.0.1:7420'+p,json.dumps(b).encode(),{'content-type':'application/json'}); return urllib.request.urlopen(q,timeout=30).read().decode()[:120]
pc={'rawText':t,'raisedFrom':''+os.environ.get('FRICTION_RAISED_FROM','critical slot manager')+'; replaces '+r['id']}
ac=r['promptContext'].get('acceptanceCriteria') or r.get('acceptanceCriteria')
if ac: pc['acceptanceCriteria']=ac
json.dump(pc,open(S+'/rt.json','w')); env=dict(os.environ,AGENT_MANAGER_REPO_ROOT=R,AGENT_MANAGER_PIPELINE_DIR=PD,AGENT_MANAGER_DOMAINS_PATH=PD+'/task-domains.json')
p=subprocess.run(['node','src/queue-adhoc-task.js','--title',r['title'][:110],'--prompt-context-file',S+'/rt.json','--domain','adhoc','--premium']+(['--depends-on',','.join(r['dependsOn'])] if r.get('dependsOn') else []),env=env,cwd=os.environ['RT_AM'],capture_output=True,text=True,timeout=60)
n=os.path.basename(p.stdout.strip().split()[-1])[:-5] if p.stdout.strip() else ''; assert n and glob.glob(Q+'adhoc/'+n+'.json'),p.stdout+p.stderr
ok=True
for g in glob.glob(Q+'adhoc/*.json')+glob.glob(Q+'pending/*.json'):
    d=json.load(open(g))
    if r['id'] in (d.get('dependsOn') or []):
        i=d['id']; post(f'/api/task-anywhere/{i}/depends-on'+P,{'taskId':n}); post(f'/api/task-anywhere/{i}/depends-on'+P,{'taskId':r['id'],'remove':True}); e=json.load(open(g))['dependsOn']; ok&=n in e and r['id'] not in e; print('moved',i[-16:],[x[-14:] for x in e])
if ok: post(f'/api/task/{ST}/{r["id"]}/archive'+P,{'reason':'replaced by '+n+' (one shared contract, real page facts)','dependents':'keep'})
print('NEW',n[-13:],[x[-14:] for x in json.load(open(Q+'adhoc/'+n+'.json')).get('dependsOn') or []])
