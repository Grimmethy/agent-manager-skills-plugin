import json,subprocess,re,collections
from concurrent.futures import ThreadPoolExecutor
import subprocess as _s
R=_s.run(['skill-config','get','repos'],capture_output=True,text=True).stdout.strip().rstrip('/')+'/'
rp=[('agent-manager',R+'agent-manager',R+'agent-manager/queue','master'),('pipeline-ops',R+'agent-manager-pipeline-ops',R+'agent-manager-pipeline-ops-pipeline/queue','main'),('chat-plugin',R+'agent-manager-chat-plugin-am',R+'agent-manager-chat-plugin-pipeline/queue','master')]
def g(p,*a): return subprocess.run(['git','-C',p,*a],capture_output=True,text=True,timeout=60)
for n,p,q,base in rp:
    heads=dict((r.split()[1][len('refs/remotes/origin/'):],r.split()[0]) for r in g(p,'for-each-ref','--format=%(objectname) %(refname)','refs/remotes/origin/agent').stdout.splitlines())
    v=json.load(open(q+'/branch-verdicts.json')); jobs=[]
    for b,h in heads.items():
        y=v.get(b,{}).get(h)
        if not y or y['verdict']!='hold': continue
        t=' '.join(y.get('reasons') or [])
        m=re.search(r'conflicts with (\d+) other open branch\(es\).*?\((.*?)\)',t)
        if m: jobs.append((b,h,y.get('source'),y.get('verifiedAt','')[:16],[x.strip() for x in m.group(2).split(',')]))
    def chk(j):
        b,h,s,at,riv=j; res=[]
        base_ok=g(p,'merge-tree','--write-tree','origin/'+base,h).returncode==0
        for r in riv:
            if r not in heads: res.append('gone'); continue
            if g(p,'merge-base','--is-ancestor',heads[r],'origin/'+base).returncode==0: res.append('merged'); continue
            rv=(v.get(r,{}).get(heads[r]) or {}).get('verdict')
            c=g(p,'merge-tree','--write-tree',heads[r],h).returncode
            res.append(('REAL' if c==1 else 'clean' if c==0 else 'err')+'/'+str(rv))
        return b,at,s,base_ok,res
    with ThreadPoolExecutor(4) as ex: out=list(ex.map(chk,jobs))
    k=collections.Counter()
    for b,at,s,ok,res in out:
        live=[x for x in res if x not in('gone','merged')]
        c='no live rival' if not live else 'only clean rivals' if all(x.startswith('clean') for x in live) else 'real, every real rival rejected' if all(x.split('/')[1] in('needs-work','discard') for x in live if x.startswith('REAL')) else 'real'
        k[c+(' | fits main' if ok else ' | conflicts with main')]+=1
        if n=='pipeline-ops': print('  ',b[-13:],at,s,'main ok' if ok else 'main CONFLICT',c,res)
    print(n,'held for rivals:',len(out),dict(k))
