import json,sys,re,math
S=''  # usage: model_limits_table.py OUT1.json [OUT2.json ...]: first-pass rate per model by task size, with 95% ranges
import os
fs=sys.argv[1:]; d={}
for f in fs:
    if os.path.exists(S+f):
        for x in json.load(open(S+f)): d[x['id']]=x
d=list(d.values())
def model(x):
    m=x.get('model')
    if m in('drafted on grimm','no model call',None): m=(x.get('turns') or {}).get('model') or x.get('dm') or 'unknown'
    return 'ornith' if 'ornith' in m else m
def nsrc(x):
    r=' '.join((x.get('shape') or {}).get('reasons',[])); 
    if 'names one source file' in r: return 1
    m=re.search(r'(\d+) source files',r); return int(m[1]) if m else None
def big(x):
    v=[int(m[1]) for l in (x.get('fs') or []) for m in [re.search(r': (\d+) lines',str(l))] if m]; return max(v) if v else None
def longfn(x): return any('long functions' in str(l) for l in (x.get('fs') or []))
def wl(k,n):
    if not n: return (0,0)
    p=k/n;z=1.96;a=(p+z*z/2/n)/(1+z*z/n);b=z*math.sqrt(p*(1-p)/n+z*z/4/n/n)/(1+z*z/n);return a-b,a+b
def bk(v,e):
    if v is None: return None
    for a,b in e:
        if a<=v<=b: return f'{a}-{b}' if b<9e8 else f'{a}+'
INF=10**9
def tst(x): return sum(1 for f in (x.get('fb') or {}).get('files',[]) if 0)
def srcf(x):
    f=(x.get('fb') or {}).get('files'); 
    return None if not f else sum(1 for y in f if not re.search(r'test|spec|\.md$|\.json$',y['path'],re.I))
F={'source files named':lambda x:bk(nsrc(x),[(0,0),(1,1),(2,2),(3,3),(4,INF)]),
'largest named file':lambda x:bk(big(x),[(0,200),(201,500),(501,1000),(1001,INF)]),
'long function in file':lambda x:None if not x.get('fs') else str(longfn(x)),
'acceptance criteria':lambda x:bk(x['crit'] or None,[(1,2),(3,4),(5,6),(7,INF)]),
'request chars':lambda x:bk(x['text'] or None,[(1,1000),(1001,2000),(2001,4000),(4001,INF)]),
'src files changed (built)':lambda x:bk(srcf(x),[(0,0),(1,1),(2,2),(3,INF)]),
'lines added (built)':lambda x:bk((x.get('fb') or {}).get('added'),[(0,50),(51,100),(101,200),(201,400),(401,INF)]),
'turns used':lambda x:bk((x.get('turns') or {}).get('turnsUsed'),[(0,10),(11,20),(21,30),(31,INF)])}
b=[x for x in d if x.get('res')!='decompose' and x['result'] in('pass','blocked','needs-clarification')]
print(len(d),'builds,',len(b),'after leaving out splits/requeued; from',min(x['start'] for x in b)[:10])
from collections import Counter
for M in ('claude-haiku-5-5','ornith','claude-sonnet-5-5','claude-opus-5-5'):
    s=[x for x in b if model(x)==M]; k=sum(x['result']=='pass' for x in s)
    if not s: continue
    print(f'\n=== {M}: {k}/{len(s)} = {k/len(s):.0%}; merged {sum(bool(x["merged"]) for x in s)}')
    for n,f in F.items():
        g={}
        for x in s:
            v=f(x)
            if v: g.setdefault(v,[]).append(x['result']=='pass')
        print(f'{n:28}'+'  '.join(f'{v}: {sum(q)/len(q):.0%} of {len(q)} [{wl(sum(q),len(q))[0]:.0%}-{wl(sum(q),len(q))[1]:.0%}]' for v,q in sorted(g.items(),key=lambda z:int(re.match(r"\d+",z[0])[0]) if z[0][0].isdigit() else 0)))
