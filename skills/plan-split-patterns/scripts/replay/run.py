# Builds the sample and replays each one. `run.py build` then `run.py go [n]`. Results append to results.jsonl; a done id is not rerun.
import json, os, sys, subprocess, shutil, glob, random
S=os.environ['REPLAY_DIR']; AM=os.environ['REPOS']+'/agent-manager'
P={p['label']:p for p in json.load(open(S+'/projects.json'))}

def fresh(t):
    pc=t.get('promptContext') or {}
    return {'id':t['id'],'title':t.get('title'),'source':t.get('source') or 'manual','domain':t.get('domain') or 'adhoc',
            'promptContext':{k:pc[k] for k in ('rawText','raisedFrom','files','fetchedFiles') if k in pc},'planResponse':t.get('planResponse') or ''}

def build():
    random.seed(1)
    H=[h for h in json.load(open(S+'/hubs.json')) if h['req'] and h['at']>='2026-12-01']
    mid=[h for h in H if not h['pre']]; pre=[h for h in H if h['pre']]
    def code(hs,want):  # only code tasks reach the size check
        random.shuffle(hs); out=[]
        for h in hs:
            if len(out)>=want: break
            t=json.load(open(h['file'])); src=t.get('source')
            if t.get('domain')=='adhoc' and src in (None,'manual','adhoc'): out.append(h)
        return out
    mid=code(mid,20); pre=code(pre,40-len(mid))
    rows=[]
    for kind,hs in (('split mid-build',mid),('split at planning',pre)):
        for h in hs:
            t=json.load(open(h['file']))
            rows.append({'kind':kind,'label':h['label'],'was':h['n'],'at':h['at'][:10],'task':fresh(t)})
    files=sorted(glob.glob(AM+'/queue/done/*.json'),key=os.path.getmtime,reverse=True)
    control=[]
    for f in files:
        if len(control)>=15: break
        try: t=json.load(open(f))
        except Exception: continue
        pc=t.get('promptContext')
        if not isinstance(pc,dict) or not pc.get('rawText') or not t.get('planResponse') or not t.get('mergedAt'): continue
        if t.get('stacked') or t.get('mode') or t.get('rescopedFromDecompose') or pc.get('decomposedFrom') or t.get('decomposeHub') or t.get('subTaskProposals') or t.get('localRejectCount'): continue
        if t.get('domain')!='adhoc' or t.get('source') not in (None,'manual','adhoc') or 'claude-code-session' in str(pc.get('raisedFrom','')): continue
        control.append({'kind':'built in one piece','label':'agent-manager','was':1,'at':str(t.get('mergedAt'))[:10],'task':fresh(t)})
    json.dump(rows+control,open(S+'/sample.json','w'))
    print('mid-build',len(mid),'planning',len(pre),'control',len(control))

def go(limit):
    done=set()
    if os.path.exists(os.environ.get('RESULTS',S+'/results.jsonl')):
        done={json.loads(l)['id'] for l in open(os.environ.get('RESULTS',S+'/results.jsonl'))}
    n=0
    for r in json.load(open(os.environ.get('SAMPLE',S+'/sample.json'))):
        t=r['task']
        if t['id'] in done or n>=limit: continue
        n+=1
        p=P[r['label']]; pl=S+'/pl/'+r['label']; os.makedirs(pl,exist_ok=True)
        shutil.copy(p['domainsPath'],pl+'/task-domains.json')
        json.dump(t,open(S+'/input.json','w'))
        env=dict(os.environ,AGENT_MANAGER_CORE_REPO_ROOT=AM,AGENT_MANAGER_REPO_ROOT=p['repoRoot'],AGENT_MANAGER_PIPELINE_DIR=pl,
                 AGENT_MANAGER_DOMAINS_PATH=pl+'/task-domains.json',AGENT_MANAGER_INSTANCES_DIR=AM+'/instances')
        env.pop('AGENT_MANAGER_INSTANCE_ID',None)
        env.update(dict(l.split('=',1) for l in open(S+'/p40.env').read().split()))  # the P40 lane's model, so wok's GPU is left alone
        try:
            out=subprocess.run(['node',os.path.join(os.path.dirname(os.path.abspath(__file__)),'replay.js'),S+'/input.json'],env=env,capture_output=True,text=True,timeout=1500)
            line=[l for l in out.stdout.splitlines() if l.startswith('RESULT ')]
            res=json.loads(line[-1][7:]) if line else {'verdict':'error','why':(out.stderr or out.stdout)[-400:]}
        except subprocess.TimeoutExpired:
            res={'verdict':'error','why':'timed out waiting'}
        row={'id':t['id'],'kind':r['kind'],'label':r['label'],'was':r['was'],'at':r['at'],'title':str(t['title'])[:90],**res}
        open(os.environ.get('RESULTS',S+'/results.jsonl'),'a').write(json.dumps(row)+'\n')
        print(row['kind'],'| was',row['was'],'| now',row['verdict'],len(row.get('pieces',[])) or '',row.get('secs'),'s |',row['title'][:60],str(row.get('why',''))[:200],flush=True)

if sys.argv[1]=='build': build()
else: go(int(sys.argv[2]) if len(sys.argv)>2 else 999)
