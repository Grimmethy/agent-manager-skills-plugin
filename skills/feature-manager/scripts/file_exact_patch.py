# file_exact_patch.py <spec.json>: {repo,pipeline,title,intro,lines[2],patch,files,run,acceptance[],create?,depends[]?}: plan guard check first (stops on REFUSED), then premium filing; prints NEW <number>
import json,glob,os,subprocess,sys
S=__import__('tempfile').mkdtemp(); H=os.path.dirname(os.path.abspath(__file__)); AM=subprocess.run(['skill-config','get','AM_REPO'],capture_output=True,text=True).stdout.strip(); d=json.load(open(sys.argv[1])); PD=d['pipeline']
text=f'''ONE PIECE. Do NOT split. Hand in the code, not a plan. The exact patch is below: apply it as it is and plan no further steps, everything asked for is in the patch.

{d['intro']}

COPY THESE TWO LINES INTO YOUR PLAN AS THEY ARE:
{d['lines'][0]}
{d['lines'][1]}
{d.get('create','')}
The patch:
```diff
{open(d['patch']).read().rstrip()}
```

Files: {d['files']}
Run: {d['run']}'''
json.dump([{'title':d['title'],'text':text}],open(S+'/fp_g.json','w')); json.dump({'rawText':text,'acceptanceCriteria':d['acceptance'],'raisedFrom':'critical slot manager'},open(S+'/fp.json','w'))
o=subprocess.run(['node',H+'/plan_guard_check.js',d['repo'],S+'/fp_g.json'],capture_output=True,text=True); print((o.stdout+o.stderr)[-600:])
if 'REFUSED' in o.stdout+o.stderr or o.returncode: sys.exit('stopped')
env=dict(os.environ,AGENT_MANAGER_REPO_ROOT=d['repo'],AGENT_MANAGER_PIPELINE_DIR=PD,AGENT_MANAGER_DOMAINS_PATH=PD+'/task-domains.json')
p=subprocess.run(['node','src/queue-adhoc-task.js','--title',d['title'],'--prompt-context-file',S+'/fp.json','--domain','adhoc','--premium']+(['--depends-on',','.join(d['depends'])] if d.get('depends') else []),env=env,cwd=AM,capture_output=True,text=True,timeout=60)
n=os.path.basename(p.stdout.strip().split()[-1])[:-5] if p.stdout.strip() else ''; assert n and glob.glob(PD+'/queue/adhoc/'+n+'.json'),p.stdout+p.stderr
d2=json.load(open(glob.glob(PD+'/queue/adhoc/'+n+'.json')[0])).get('dependsOn') or []; print('waits on',d2, '' if len(d2)>=len(d.get('depends',[])) else 'ONLY THE LAST --depends-on WAS KEPT: add the others with the depends-on route')
print('NEW',n[-13:])
