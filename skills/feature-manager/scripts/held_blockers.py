#!/usr/bin/env python3
"""Which unmerged agent/* branches have queued work waiting behind them (dependsOn, direct and further down). Read-only.
usage: held_blockers.py [drain-log.md]   (the log adds each branch's hold / needs-work verdict)"""
import json,glob,os,re,sys,subprocess as sp,collections
ROOT=sp.run(['skill-config','get','REPOS'],capture_output=True,text=True,check=True).stdout.strip()+'/'
recs={}
states=('adhoc','pending','blocked','needs-clarification','coordinating','drafting','review','approved','awaiting-confirm')
for d in glob.glob(ROOT+'*/queue/'):
    for st in states:
        for f in glob.glob(d+st+'/*.json')+glob.glob(d+st+'/*/*.json'):
            try: j=json.load(open(f))
            except Exception: continue
            if isinstance(j,dict) and j.get('id'): recs[j['id']]=(st,j)
waits=collections.defaultdict(set)
for i,(st,j) in recs.items():
    for dep in j.get('dependsOn') or []: waits[dep].add(i)
def behind(x):
    seen=set(); q=[x]
    while q:
        for n in waits.get(q.pop(),()):
            if n not in seen: seen.add(n); q.append(n)
    return seen
log=open(sys.argv[1]).read() if len(sys.argv)>1 else ''
repos=['agent-manager','agent-manager-pipeline-ops','agent-manager-chat-plugin','feature-forge','modding-investigator','agent-manager-skills-plugin','characterforge']
# every dependency that is not done and not itself queued: a finished task whose branch may be unmerged
refs={}
for r in repos:
    out=sp.run(['git','-C',ROOT+r,'branch','-r'],capture_output=True,text=True).stdout.split()
    base='origin/master' if 'origin/master' in out else 'origin/main'
    merged=set(sp.run(['git','-C',ROOT+r,'branch','-r','--merged',base],capture_output=True,text=True).stdout.split())
    for b in out:
        if b.startswith('origin/agent/') and b not in merged: refs[b[len('origin/agent/'):]]=r
rows=[(len(behind(i)),i,r) for i,r in refs.items() if behind(i)]
print('unmerged branches:',len(refs),' with work behind them:',len(rows))
for n,i,r in sorted(rows,reverse=True):
    m=re.search(r'^- \S+ '+re.escape(i)+r': (hold|needs-work)',log,re.M)
    prem=sum(1 for t in behind(i) if recs[t][1].get('premiumPriority'))
    print(n,'premium',prem,'|',r,'|',i[:75],i[-18:],'|',m[1] if m else 'not judged')
