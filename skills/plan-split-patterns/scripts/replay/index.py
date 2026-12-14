import json, collections, re, os
S=os.environ['REPLAY_DIR']
P=json.load(open(S+'/projects.json'))
hubs={}
for f in open(S+'/hubfiles.txt').read().split('\n'):
    if not f: continue
    try: t=json.load(open(f))
    except Exception: continue
    if not (t.get('subTaskProposals') or t.get('adhocResolution')=='decompose' or t.get('decomposeHub') is True): continue
    proj=next((p for p in P if f.startswith(p['pipelineDir']+'/queue/')),None)
    if not proj or not t.get('id'): continue
    hist=t.get('history') or []
    pre=any('preliminary size check -> decompose' in str(h.get('detail','')) for h in hist)
    at=next((str(h.get('at','')) for h in hist if re.search(r'decompos|hub',str(h.get('stage',''))+str(h.get('detail','')),re.I)), str(hist[0].get('at','')) if hist else '')
    old=hubs.get(t['id'])
    if old and len(old['t'].get('history') or [])>=len(hist): continue
    hubs[t['id']]={'file':f,'label':proj['label'],'t':t,'pre':pre,'at':at}
H=list(hubs.values())
c=collections.Counter()
for h in H:
    t=h['t']; pc=t.get('promptContext') or {}
    pc=pc if isinstance(pc,dict) else {}
    req=not(t.get('stacked') or t.get('mode') or t.get('rescopedFromDecompose') or pc.get('decomposedFrom'))
    h['req']=req; h['n']=len(t.get('subTaskProposals') or t.get('subTasks') or [])
    h['ff']=str(pc.get('raisedFrom','')).startswith('feature-forge:')
    c['hubs']+=1; c['with request text']+=bool(pc.get('rawText')); c['were a request']+=req; c['request with text']+=req and bool(pc.get('rawText'))
    c['split at size check']+=h['pre']; c['FF item']+=h['ff']
    c['req, split since 12-01']+=req and bool(pc.get('rawText')) and h['at']>='2026-12-01'
    c['has planResponse']+=bool(t.get('planResponse')); c['has lastGoodPlan']+=bool(t.get('lastGoodPlan'))
print(dict(c))
json.dump([{k:h[k] for k in ('file','label','pre','at','req','n','ff')} for h in H],open(S+'/hubs.json','w'))
