"""Strict mutation runner for node --test suites: usage mutate_strict.py <worktree> <mutants.json> <test files...>. mutants.json: {"relative/file.js": [["old text","new text"], ...]}. It REQUIRES a green baseline and counts a mutant as rejected only when the test summary shows a failing test; a crash, a timeout and a text that is not found are reported apart and never counted as rejections. It restores every file."""
import subprocess, os, sys, json, re, tempfile
wt=sys.argv[1]; spec=json.load(open(sys.argv[2])); tests=sys.argv[3:]
os.chdir(wt)
# SANDBOX BY DEFAULT (friction 2026-11-04: mutants wrote 36 lines into the REAL pipeline-ops ledger and a real marker file):
# HOME, the state dirs and TMPDIR point at a throwaway dir for every run, and the real state dirs are checked for changes afterwards.
SANDBOX=tempfile.mkdtemp(prefix='mutate-sandbox-')
env=dict(os.environ, HOME=SANDBOX, XDG_STATE_HOME=SANDBOX+'/state', XDG_CONFIG_HOME=SANDBOX+'/config', TMPDIR=SANDBOX,
         AGENT_MANAGER_CONTEXT_OPS_STATE_DIR=SANDBOX+'/state/ctx', PIPELINE_OPS_STATE_DIR=SANDBOX+'/state/pops')
REAL_HOME=os.path.expanduser('~'); WATCH=[REAL_HOME+'/.local/state/pipeline-ops', REAL_HOME+'/.local/state/agent-manager', REAL_HOME+'/.config/pipeline-ops']
def snap():
    out={}
    for d in WATCH:
        for root,_,files in os.walk(d, followlinks=False):
            for f in files:
                p=os.path.join(root,f)
                try: st=os.lstat(p); out[p]=(st.st_mtime_ns,st.st_size)
                except OSError: pass
    return out
BEFORE=snap()
BOX = os.path.expanduser('~/.claude/skills/feature-manager/scripts/boxed.sh')   # tests and mutants run in their own PID namespace
def run():
    r=subprocess.run([BOX,'node','--test']+tests,capture_output=True,text=True,env=env,timeout=300)
    m=re.search(r'^# fail (\d+)',r.stdout,re.M); p=re.search(r'^# pass (\d+)',r.stdout,re.M)
    return r, (int(m.group(1)) if m else None), (int(p.group(1)) if p else None)
r,f,p=run()
assert f==0 and p and p>0, ('BASELINE NOT GREEN', f, p, r.stderr[-300:])
print('baseline ok', p, 'passing')
killed=0; surv=[]; crash=[]; missing=[]
for file,muts in spec.items():
    orig=open(file).read()
    for a,b in muts:
        if a not in orig: missing.append((file.split('/')[-1],a[:60])); continue
        open(file,'w').write(orig.replace(a,b,1))
        try:
            r,f,p=run()
        except subprocess.TimeoutExpired:
            crash.append((a[:60],'timeout')); continue
        if f is None: crash.append((a[:60],'no summary')); 
        elif f>0: killed+=1
        else: surv.append((file.split('/')[-1],a[:70],b[:40]))
    open(file,'w').write(orig)
print('killed',killed,'survived',len(surv),'crashed',len(crash),'not-found',len(missing),'of',killed+len(surv)+len(crash)+len(missing))
for x in surv: print('SURVIVED',x)
for x in crash: print('CRASH',x)
for x in missing: print('NOT FOUND',x)

AFTER=snap()
leaked=sorted(p for p in set(BEFORE)|set(AFTER) if BEFORE.get(p)!=AFTER.get(p) and os.path.basename(p).startswith('context-') and os.path.basename(p).endswith(('-ledger.jsonl','-disabled')) )  # only what a mutant can corrupt: the ledger and the off marker. The live workers' own drain log, trigger state, beat and lock change while they run (false positive 2026-11-04); a live worker deciding during the run can still show here, so read the line counts before blaming a mutant
for p in leaked: print('LEAK real state changed during the run:',p)
import shutil; shutil.rmtree(SANDBOX, ignore_errors=True)
if leaked: sys.exit(2)
