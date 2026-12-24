#!/usr/bin/env python3
"""node_watch.py <ids file> <primary ssh host> -- wake-up stream for an operator session that runs ON A NODE (run it under a Monitor, re-arm on expiry).
One line = something to act on: an event on a watched task (ids or id parts, one per line, read again for every event), 4 or more empty or
failed claims of this node in 10 minutes, or 2 or more lanes idle for over 8 minutes. Needs am-node-pull and the primary's event_watch.py. No writes."""
import subprocess,threading,time,re,sys,json,glob,os,collections
if len(sys.argv) != 3: sys.exit(__doc__)
IDS=[]
idf,HOST=sys.argv[1:3]
def ids():
  try: return [l.strip() for l in open(idf) if l.strip()]
  except OSError: return IDS
def emit(s): print(time.strftime("%H:%M ")+s,flush=True)
def wok():
  while True:
    p=subprocess.Popen(["ssh","-o","BatchMode=yes","-o","ServerAliveInterval=30",HOST,"timeout 1790 python3 -u ~/.claude/skills/feature-manager/scripts/event_watch.py"],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True)
    for l in p.stdout:
      if any(i in l for i in ids()): emit("PRIMARY "+l.strip()[:300])
    emit("PRIMARY event stream ended, reconnecting"); time.sleep(20)
bad=collections.deque()
def pull():
  p=subprocess.Popen(["journalctl","--user","-u","am-node-pull","-f","-n","0","-o","cat"],stdout=subprocess.PIPE,text=True)
  last=0
  for l in p.stdout:
    if re.search(r"idle;|timeout|HTTP 5|Error|error",l):
      now=time.time();bad.append(now)
      while bad and now-bad[0]>600: bad.popleft()
      if len(bad)>=4 and now-last>900: last=now;emit(f"NODE {len(bad)} empty or failed claims in 10 min; last: {l.strip()[:160]}")
threading.Thread(target=wok,daemon=True).start();threading.Thread(target=pull,daemon=True).start()
since={}
while True:
  n=0
  for f in glob.glob(os.path.expanduser("~/.local/state/agent-manager/pipeline/instances/worker-cloud*.json")):
    try: d=json.load(open(f))
    except Exception: continue
    if d.get("status")=="idle": since.setdefault(f,time.time()); n+=time.time()-since[f]>480
    else: since.pop(f,None)
  if n>=2: emit(f"NODE {n} lanes idle for over 8 minutes"); since.clear()
  time.sleep(20)
