"""Send a refused build back with its finished code and exact changes. Usage on the primary node: send_back.py <id suffix> <project folder name> <pin number> <file with the instructions>. Uses the dashboard amend and pin routes; the amend requeues a blocked task by itself."""
import json,glob,urllib.request,urllib.error,sys,time
import subprocess
cfg=lambda n:subprocess.run(["skill-config","get",n],capture_output=True,text=True).stdout.strip().rstrip("/")
D=cfg("DASHBOARD_REMOTE");G=cfg("REPOS")+"/";i,proj,pin,note=sys.argv[1:5]
def post(p,b):
  try: return urllib.request.urlopen(urllib.request.Request(D+p,data=json.dumps(b).encode(),headers={"Content-Type":"application/json"}),timeout=50).read()[:130]
  except urllib.error.HTTPError as e: return e.code,e.read()[:300]
t=json.load(open(glob.glob(G+"*/queue/blocked/*%s.json"%i)[0]));x=t["promptContext"]["rawText"]
d=t["rawDiff"];assert d
new=open(note).read().strip()+"\n\nTHE REQUEST, for context:\n"+x+"\n\nTHE FIRST BUILD (save as a file and run git apply on it):\n"+d
print("amend",post("/api/task/blocked/%s/amend"%t["id"],{"project":G+proj,"rawText":new,"reason":"the finished code is kept; exact changes named","operator":"critical slot manager"}));time.sleep(1)
for q in [p for p in glob.glob(G+"*/queue/*/*%s.json"%i) if "worklogs" not in p and "node-packages" not in p]: print("now in",q.split("queue/")[1].split("/")[0])
print("pin",post("/api/work-queue/pin",{"id":t["id"],"number":int(pin),"note":"critical list"})[:14])
