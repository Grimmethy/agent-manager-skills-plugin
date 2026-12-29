# amend_when_free.py <number> <queue> <project root> <raw json [{text}]> <criteria json> : amends once no lane drafts it; stops when it is built
import json,glob,sys,time,urllib.request
n,Q,R,raw,crit=sys.argv[1:]; Q=Q.rstrip('/')+'/'
text=json.load(open(raw))[0]['text']; crit=json.load(open(crit)); end=time.time()+3300
while time.time()<end:
    f=[x for x in glob.glob(Q+f'*/*{n}.json') if x[len(Q):].split('/')[0] not in('worklogs','node-packages','pending_verdicts')]
    if f:
        st=f[0][len(Q):].split('/')[0]
        try: t=json.load(open(f[0]))
        except Exception: time.sleep(1); continue
        if st in('review','approved','done') and t.get('rawDiff'): print('BUILT before the amend, state',st); break
        if st in('adhoc','pending','blocked','needs-clarification'):
            b=dict(project=R,reason='The change is given as an exact, tested patch.',rawText=text,acceptanceCriteria=crit,acceptanceReason='Each line names the test in the patch that shows it.',causeFixed=True)
            r=urllib.request.Request(f'http://127.0.0.1:7420/api/task/{st}/{t["id"]}/amend',json.dumps(b).encode(),{'Content-Type':'application/json'})
            try: print('AMENDED',st,urllib.request.urlopen(r,timeout=80).read()[:200].decode()); break
            except urllib.error.HTTPError as e: print(st,e.code,e.read()[:300].decode(),flush=True); time.sleep(20)
    time.sleep(1)
else: print('TIME UP, never free')
