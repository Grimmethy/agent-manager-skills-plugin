#!/usr/bin/env python3
"""Where each critical item stands, and the first step that holds it. Reads only. Run on the primary node."""
import glob,json,os,re,collections
import subprocess as _s
G=_s.run(["skill-config","get","REPOS"],capture_output=True,text=True).stdout.strip().rstrip("/")+"/"
pass;R={}
for q in glob.glob(G+"*/queue"):
  for d in("adhoc","pending","blocked","needs-clarification","coordinating","review","approved","done"):
    try:
      for n in os.listdir(q+"/"+d):
        if n.endswith(".json"): R.setdefault(n[:-5],(d,q+"/"+d+"/"+n))
    except OSError: pass
  for p in glob.glob(q+"/drafting/*/*.json"): R[os.path.basename(p)[:-5]]=("building "+p.split("/")[-2],p)
for x in json.load(open(G+"agent-manager/instances/critical-state.json")).get("items",[]):
  i=x["id"];print("##",x["type"],i[-62:])
  if x["type"]=="task": T=[t for t in R if i[-13:] in t or t==i]
  else:
    s=open(G+"feature-forge/features/"+i+"/checklist.md").read();L=s.splitlines()
    print("   items ticked",len(re.findall(r"^- \[x\]",s,re.M)),"of",len(re.findall(r"^- \[",s,re.M)))
    op=[l for l in L if re.match(r"\s*- \[ \]",l)];T=[m.group(1) for l in op for m in [re.search(r"task: ([^\s>]+)",l)] if m]
    print("   open lines",len(op),"filed",len(T))
  C=collections.Counter(R.get(t,("gone",))[0].split()[0] for t in T);print("  ",dict(C))
  for t in T:
    s=R.get(t)
    if s and s[0].split()[0] in("blocked","needs-clarification","review","approved","building"): print("    ",s[0][:22],t[-42:])
print("=== first step holding each")
try: P={p["id"]:p.get("number") for p in json.load(open(os.path.expanduser("~/.local/state/agent-manager/work-queue-pins.json"))).get("pins",[])}
except Exception as e: P={}
def rec(t):
  try:return json.load(open(R[t][1]))
  except Exception:return {}
def leaf(t,seen=()):
  if t in seen or t not in R: return [(t,"gone",{})]
  r=rec(t);s=R[t][0]
  if s=="done": return [] if r.get("mergedAt") or r.get("terminalDisposition")=="noop" else [(t,"done/"+str(r.get("terminalDisposition")),r)]
  out=[]
  for d in r.get("dependsOn") or []: out+=leaf(d if isinstance(d,str) else d.get("id"),seen+(t,))
  return out or [(t,s,r)]
for x in json.load(open(G+"agent-manager/instances/critical-state.json"))["items"]:
  i=x["id"];print("##",i[:44])
  if x["type"]=="task": T=[i]
  else:
    s=open(G+"feature-forge/features/"+i+"/checklist.md").read();T=[m.group(2) for m in re.finditer(r"^\s*- \[( )\].*?task: ([^\s>]+)",s,re.M)]
  for t in T:
    for a,s,r in leaf(t)[:3]: print("  ",s,a[-60:],"pin",P.get(a),"grimm" if r.get("leasedTo") or r.get("fromNode") else "","|",str(r.get("blockedReason") or (r.get("history") or [{}])[-1].get("detail"))[:110])
