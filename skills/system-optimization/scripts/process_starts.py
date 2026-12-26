#!/usr/bin/env python3
"""Who starts the short-lived processes? Watches /proc for 30 s and counts new processes by parent and by the top of their family tree. Reads only."""
import os,time,collections
def info(p):
  try:
    s=open("/proc/%s/stat"%p).read();r=s.rindex(")");c=open("/proc/%s/cmdline"%p,"rb").read().replace(b"\0",b" ").decode("utf8","replace").strip()
    return s[r+2:].split()[1],s[s.index("(")+1:r],c
  except Exception: return None
known={p:info(p) for p in os.listdir("/proc") if p.isdigit()};new={}
n0=int([l for l in open("/proc/stat") if l.startswith("processes")][0].split()[1]);t=time.time()
while time.time()-t<30:
  for p in os.listdir("/proc"):
    if p.isdigit() and p not in known:
      i=info(p);known[p]=i
      if i: new[p]=i
  time.sleep(0.002)
n1=int([l for l in open("/proc/stat") if l.startswith("processes")][0].split()[1])
print("starts by the kernel's count (threads included)",n1-n0,"in 30 s; whole processes seen",len(new))
def short(c):
  w=[x.split("/")[-1] for x in c.split() if not x.startswith("-")][:3];return " ".join(w)[:60]
def root(p):
  ch=[]
  for _ in range(12):
    i=known.get(p) or info(p)
    if not i or p in("0","1"): break
    ch.append(short(i[2]) or i[1]);p=i[0]
  ch=[c for c in ch if c]
  return ch
P=collections.Counter();R=collections.Counter();K=collections.Counter()
for p,i in new.items():
  ch=root(i[0]);P[ch[0] if ch else "(parent gone)"]+=1;K[i[1]]+=1
  top=[c for c in ch if any(x in c for x in(".js",".py",".sh","-m ","claude"))]
  R[top[-1] if top else (ch[-1] if ch else "(parent gone)")]+=1
print("programs",K.most_common(14));print("started directly by");[print("  ",v,k) for k,v in P.most_common(16)]
print("top of the family tree");[print("  ",v,k) for k,v in R.most_common(12)]
