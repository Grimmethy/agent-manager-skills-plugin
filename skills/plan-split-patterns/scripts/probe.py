"""Step 1: read every task record of the queue into SPLIT_OUT/recs.pkl."""
import json,glob,os,collections,subprocess,pickle
# The Agent Manager checkout: the core repo variable when set, else this machine's skill config.
AM=os.environ.get('AGENT_MANAGER_CORE_REPO_ROOT') or subprocess.run(['skill-config','get','AM_REPO'],capture_output=True,text=True,check=True).stdout.strip()
Q=os.path.join(AM,'queue')
files=[]
for d in ['coordinating','done','blocked','needs-clarification','pending','adhoc']:
    files+=glob.glob(f'{Q}/{d}/**/*.json',recursive=True)
keys=collections.Counter();bad=0
split_keys=collections.Counter()
recs={}
for f in files:
    try: r=json.load(open(f))
    except Exception: bad+=1; continue
    if not isinstance(r,dict) or not r.get('id'): bad+=1; continue
    r['_f']=f
    old=recs.get(r['id'])
    if old is None: recs[r['id']]=r; r['_dups']=[f]
    else:
        keep = r if os.path.getmtime(f)>os.path.getmtime(old['_f']) else old
        keep['_dups']=old['_dups']+[f]; recs[r['id']]=keep
print('files',len(files),'records',len(recs),'unreadable',bad)
for r in recs.values():
    for k in r:
        keys[k]+=1
        if any(s in k.lower() for s in ('split','decompos','hub','parent','piece','plan','feature','accept','atomic','leaf','subtask','subTask'.lower(),'history','log')): split_keys[k]+=1
print(sorted(split_keys.items(),key=lambda x:-x[1]))
pickle.dump(recs,open(os.environ['SPLIT_OUT']+'/recs.pkl','wb'))
