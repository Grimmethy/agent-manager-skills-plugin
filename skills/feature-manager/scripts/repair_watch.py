"""rep_watch.py <config.json>: wait for the repair task of a branch, give it the exact text, confirm it stuck, then hold the next push and compare it."""
import json,glob,os,sys,time,subprocess,urllib.request,urllib.error
c=json.load(open(sys.argv[1])); P=c['repo']; Q=c['queue']; T=c['task']
def say(*a): print(time.strftime('%H:%MZ',time.gmtime()),*a,flush=True)
def git(*a): return subprocess.run(['git','-C',P,*a],capture_output=True,timeout=120)
def head():
    o=git('ls-remote','origin',f'refs/heads/agent/*{T}').stdout.decode().split(); return (o[0],o[1]) if len(o)>1 else (None,None)
def find():
    for st in ('adhoc','pending','blocked','needs-clarification'):
        for f in glob.glob(f'{Q}/{st}/*repair*.json'):
            try: r=json.load(open(f))
            except Exception: continue
            i=r.get('id') or ''; b=str((r.get('stacked') or {}).get('branch'))
            if b.endswith(T) and i[-13:].isdigit() and int(i[-13:])>c['after']: return st,r
    return None,None
done=None; t0=time.time(); seen=set()
while time.time()-t0<c.get('hours',5)*3600:
    h,ref=head()
    if h and h!=c['old']:
        git('fetch','-q','origin'); subprocess.run(['python3',os.path.expanduser('~/.claude/skills/feature-manager/scripts/record_verdict.py'),P,ref[11:],h,'hold','Checker or review code: the repaired version waits for the comparison with the tested patch and a fresh reader'],capture_output=True)
        say('HELD',h)
        for f in c['files']: say('same' if git('show',f'{h}:{f}').stdout==open(f"{c['work']}/{f}",'rb').read() else 'DIFFERS',f)
        sys.exit()
    st,r=find()
    if r:
        stuck=c['text'][:200] in r['promptContext'].get('rawText','')
        if stuck and st in('blocked','needs-clarification'): say('REPAIR PARKED',st,r['id'][-13:]); sys.exit(1)
        if stuck and done!=r['id']: done=r['id']; say('AMENDED AND CONFIRMED',st,r['id']); open(c['watch'],'a').write(r['id'][-13:]+'\n')
        if not stuck and st!='needs-clarification':
            d=dict(project=P,reason='exact tested patch for the fault the reader found',rawText=c['text'],acceptanceCriteria=c['ac'],acceptanceReason='one check per fault',causeFixed=True)
            q=urllib.request.Request(f'http://127.0.0.1:7420/api/task/{st}/{r["id"]}/amend',data=json.dumps(d).encode(),headers={'Content-Type':'application/json'})
            try: urllib.request.urlopen(q,timeout=60).read()
            except urllib.error.HTTPError as e:
                m=(st,e.code,e.read()[:200])
                if m not in seen: seen.add(m); say('amend refused',*m)
            except Exception as e: say('amend error',e)
    time.sleep(4 if not done else 20)
say('nothing pushed in time')
