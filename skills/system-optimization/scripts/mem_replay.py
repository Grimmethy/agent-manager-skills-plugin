"""Read-only: replay the broker memory-pressure journal. Hours held by state, cause and free memory (1 and 7 days), lowest moments, biggest programs."""
import json,collections,datetime as dt,re,os
P=os.path.expanduser('~/.local/state/gpu-broker/mem-pressure-journal.jsonl')
T=lambda s:dt.datetime.fromisoformat(s.replace('Z','+00:00')).timestamp()
R=[]
for l in open(P,errors='replace'):
    if '"kind":"state"' in l:
        try: R.append(json.loads(l.strip('\0 \n')))
        except ValueError: pass
end=dt.datetime.now().timestamp()
kinds=collections.Counter(r['from']+'>'+r['to'] for r in R); print(len(R),R[0]['at'],R[-1]['at'])
def cause(r):
    s=r['reason']; o=[]
    if re.search(r'memory stall',s): o.append('memstall')
    if 'disk wait' in s: o.append('disk')
    if re.search(r'RAM available|swap',s): o.append('lowram')
    return '+'.join(o) or 'hold/other'
for days in (1,7):
    c=collections.Counter(); hrs=collections.Counter(); low=collections.Counter()
    for i,r in enumerate(R):
        t=T(r['at']); 
        if t<end-days*86400: continue
        d=(T(R[i+1]['at']) if i+1<len(R) else end)-t
        hrs[r['to']]+=d/3600
        if r['to']!='ok':
            n=r['numbers']; a=n.get('available_mb') or 0
            b='avail>=8G' if a>=8192 else '4-8G' if a>=4096 else '2-4G' if a>=2048 else '<2G'
            c[(r['to'],cause(r),b)]+=d/3600
    print(f'\nlast {days} d, hours by state:',{k:round(v,1) for k,v in hrs.items()})
    for k,v in c.most_common(16): print(' ',round(v,1),'h',k)
a=[(r['numbers'].get('available_mb') or 0,r['at'],[(x['rss_mb'],re.sub(r'/\S*/','',x['cmd'])[:52]) for x in r.get('top',[])]) for r in R if T(r['at'])>end-7*86400]
print('\nlowest free moments, 7 d:')
seen=set()
for x in sorted(a,key=lambda x:x[0]):
    if x[1][:13] in seen: continue
    seen.add(x[1][:13]); print(x[0],x[1],x[2][:5])
    if len(seen)>=9: break
mx=collections.defaultdict(lambda:[0,0])
for av,at,top in a:
    for m,cmd in top:
        k=cmd[:44]; mx[k][0]=max(mx[k][0],m); mx[k][1]+=1
print('\nbiggest programs seen 7 d (peak MB, times in top 5):')
for k,v in sorted(mx.items(),key=lambda x:-x[1][0])[:22]: print(v,k)
