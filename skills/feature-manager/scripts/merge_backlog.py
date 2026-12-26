#!/usr/bin/env python3
"""Finished branches that wait for a merge, premium first. Reads only. Run on the primary node."""
import json,glob,subprocess,collections,os,re
import subprocess as _s
G=_s.run(["skill-config","get","REPOS"],capture_output=True,text=True).stdout.strip().rstrip("/")+"/"
rows=[]
def verdicts(r):
  """The verdicts of this repo only: trial-pool and apply copies hold old ones for the same branches. The file written last wins."""
  V={}
  for f in sorted((x for x in(q+"/queue/branch-verdicts.json" for q in(r,r+"-pipeline",r+"-am-pipeline")) if os.path.exists(x)),key=os.path.getmtime):
    d=json.load(open(f))
    for b,v in d.get("verdicts",d).items(): V.setdefault(b,{}).update(v)
  return V
for repo in("agent-manager","agent-manager-pipeline-ops","agent-manager-chat-plugin","feature-forge","grillbot","books"):
  r=G+repo;V=verdicts(r);b0="origin/master" if subprocess.run(["git","-C",r,"rev-parse","-q","--verify","origin/master"],capture_output=True).returncode==0 else "origin/main"
  o=subprocess.run(["git","-C",r,"for-each-ref","--no-merged",b0,"--format=%(refname:lstrip=3) %(objectname) %(committerdate:unix)","refs/remotes/origin/agent"],capture_output=True,text=True).stdout
  for l in o.splitlines():
    b,s,t=l.split();v=(V.get(b) or {}).get(s) or {};m=re.search(r"(\d{13}(?:-\d+)?)$",b);p=False;st="no record"
    if m:
      for q in(r,r+"-pipeline",r+"-am-pipeline"):
        g=glob.glob(q+"/queue/done/"+b[6:]+".json")
        if g: d=json.load(open(g[0]));p=bool(d.get("premiumPriority"));st=str(d.get("terminalDisposition"))
    rows.append((repo,b,s[:9],int(t),v.get("verdict") or "none",v.get("source") or "",p,st))
print("unmerged",len(rows));C=collections.defaultdict(collections.Counter)
for x in rows: C[x[0]][x[4]]+=1
for k,v in C.items(): print("  ",k,dict(v))
W=[x for x in rows if x[7]=="pending-merge" and x[4] in("none","merge")]
print("finished, no objection:",len(W),"premium",sum(x[6] for x in W))
for x in sorted(W,key=lambda x:(not x[6],x[4]!="merge",-x[3]))[:12]: print("  ",x[0][14:] or "core",x[2],x[4],x[1][-52:])
