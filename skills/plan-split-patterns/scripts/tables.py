"""Step 3: split rates by feature, from SPLIT_OUT/rows.json into SPLIT_OUT/tables.txt."""
import os
import json,collections,datetime
S=os.environ['SPLIT_OUT']
rows=json.load(open(S+'/rows.json'))
# Start of the 'recent' columns: SPLIT_CUT, else 30 days ago.
CUT=os.environ.get('SPLIT_CUT') or str(datetime.date.today()-datetime.timedelta(days=30))
MID=('voluntary-implement','giveup-exhausted','giveup-nojson','giveup-nojson-plansteps')
out=[]
def P(*a): out.append(' '.join(str(x) for x in a)); 
P('== split path counts (all records): kind | total | became hub | last30d total | last30d hub')
c=collections.Counter();h=collections.Counter();c3=collections.Counter();h3=collections.Counter()
for r in rows:
    k=r['kind']
    if not k: continue
    c[k]+=1;h[k]+=r['hub']
    if r['created']>=CUT: c3[k]+=1;h3[k]+=r['hub']
for k,v in c.most_common(): P(k,v,h[k],c3[k],h3[k])
P('== by source: source | records built | any split | mid | pre')
for s,n in collections.Counter(r['src'] for r in rows if r['built'] or r['kind']).most_common(15):
    g=[r for r in rows if r['src']==s and (r['built'] or r['kind'])]
    P(s,n,sum(1 for r in g if r['kind'] not in (None,'voluntary-rejected-or-continued','sizecheck-rejected-then-not-split')),sum(r['kind'] in MID for r in g),sum(r['kind']=='preliminary' for r in g))
def elig(r): return 'f' in r and r['src']=='manual' and r['kind'] not in ('hand/other-hub','file-decompose','candidate-split')
E=[r for r in rows if elig(r)]
def rates(g):
    n=len(g); pre=sum(r['kind']=='preliminary' for r in g); mid=sum(r['kind'] in MID for r in g); sc=sum(r['kind']=='scope-gate' for r in g)
    gu=sum((r['kind'] or '').startswith('giveup') for r in g)
    bd=n-pre-sc
    f=lambda a,b: f'{100*a/b:.1f}%' if b else '-'
    return f'n={n} pre={pre}({f(pre,n)}) built={bd} mid={mid}({f(mid,bd)}) [giveup={gu} {f(gu,bd)}]'
P('\n== eligible manual roots+pieces with a plan:',rates(E))
P('by origin')
for o in ['hub-piece','ff-piece','brain-dump','friction(SAW/WANTED)','other-adhoc']:
    P(' ',o,rates([r for r in E if r['origin']==o]))
    P('    last30d',rates([r for r in E if r['origin']==o and r['created']>=CUT]))
P('by period'); 
for a,b in [('2026-00','2026-10-01'),('2026-10-01','2026-11-13'),('2026-11-13','2026-12-04'),('2026-12-04','2027')]:
    P(' ',a,b,rates([r for r in E if a<=r['created']<b]))
P('by model')
for m,n in collections.Counter(r['model'] for r in E).most_common(7): P(' ',m,rates([r for r in E if r['model']==m]))
def b(v,cuts,labels):
    for c,l in zip(cuts,labels):
        if v<=c: return l
    return labels[-1]
FE=[('reqlen',[800,2000,4000,1e12],['<=800','801-2000','2001-4000','>4000']),
 ('srcn',[0,1,2,3,1e9],['0','1','2','3','4+']),('reqsrcn',[0,1,2,3,1e9],['0','1','2','3','4+']),('testn',[0,1,2,1e9],['0','1','2','3+']),
 ('newn',[0,1,2,1e9],['0','1','2','3+']),('wiring',[0,1],['no','new+test+existing']),
 ('maxlines',[0,300,600,1000,2000,1e9],['no existing src','<=300','301-600','601-1000','1001-2000','>2000']),
 ('totlines',[0,500,1500,3000,1e9],['0','<=500','501-1500','1501-3000','>3000']),
 ('fmax',[0,40,80,150,1e9],['none found','<=40','41-80','81-150','>150']),
 ('steps',[0,3,5,7,10,1e9],['0','1-3','4-5','6-7','8-10','11+']),('crit',[0,2,3,4,1e9],['0','1-2','3','4','5+']),
 ('wants',[0,1,3,5,1e9],['0','1','2-3','4-5','6+']),('bullets',[0,3,7,1e9],['0','1-3','4-7','8+']),
 ('layers',[0,1,2,3],['0','1','2','3']),('eps',[0,1,2,1e9],['0','1','2','3+']),('every',[0,1],['no','yes']),('repos',[0,1],['no','yes']),('planlen',[1500,3000,5000,1e12],['<=1500','1501-3000','3001-5000','>5000'])]
groups={'ALL eligible':E,'ROOTS (not hub piece / ff piece)':[r for r in E if r['origin'] not in ('hub-piece','ff-piece')],
 'ROOTS last30d':[r for r in E if r['origin'] not in ('hub-piece','ff-piece') and r['created']>=CUT],
 'PIECES (hub+ff)':[r for r in E if r['origin'] in ('hub-piece','ff-piece')]}
for gn,g in groups.items():
    P('\n##',gn,rates(g))
    for name,cuts,labels in FE:
        P(' -',name)
        for l in labels:
            s=[r for r in g if b(int(r['f'][name]),cuts,labels)==l]
            if s: P('    ',l,rates(s))
R=groups['ROOTS (not hub piece / ff piece)']
P('\n## combos on ROOTS')
C={'srcn>=3':lambda f:f['srcn']>=3,'layers>=2':lambda f:f['layers']>=2,'steps>=6':lambda f:f['steps']>=6,'wants>=2':lambda f:f['wants']>=2,'maxlines>1000':lambda f:f['maxlines']>1000,'newn>=1':lambda f:f['newn']>=1}
import itertools
for a,bb in itertools.combinations(C,2):
    P(' ',a,'&',bb,rates([r for r in R if C[a](r['f']) and C[bb](r['f'])]))
for a in C: P(' ',a,'yes',rates([r for r in R if C[a](r['f'])]),'| no',rates([r for r in R if not C[a](r['f'])]))
P('  none of srcn>=3/layers>=2/steps>=6/wants>=2',rates([r for r in R if not any(C[k](r['f']) for k in ['srcn>=3','layers>=2','steps>=6','wants>=2'])]))
P('\n## other sources with >=10 split')
for s in ['function_length_fix','arch_review','derived_task','observability_fix','pipeline_forensics_fix','performance_fix','change_review_fix']:
    g=[r for r in rows if r['src']==s and 'f' in r]; P(s,'with plan&split only',len(g))
open(S+'/tables.txt','w').write('\n'.join(out)+'\n')
print('\n'.join(out))
