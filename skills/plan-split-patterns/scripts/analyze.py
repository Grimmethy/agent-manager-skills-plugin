"""Step 2: one row per record (how it split, what was known at plan time) into SPLIT_OUT/rows.json."""
import pickle,collections,re,json,subprocess,os
S=os.environ['SPLIT_OUT']
recs=pickle.load(open(S+'/recs.pkl','rb'))
# The Agent Manager checkout: the core repo variable when set, else this machine's skill config.
AM=os.environ.get('AGENT_MANAGER_CORE_REPO_ROOT') or subprocess.run(['skill-config','get','AM_REPO'],capture_output=True,text=True,check=True).stdout.strip()
Q=os.path.join(AM,'queue')
def det(r): return [(str(h.get('stage')),str(h.get('detail') or ''),str(h.get('at') or '')) for h in r.get('history') or [] if isinstance(h,dict)]
def plan_of(r): return str(r.get('planResponse') or r.get('lastGoodPlan') or '')
def pc(r): return r.get('promptContext') if isinstance(r.get('promptContext'),dict) else {}

def kind(r):
    ir=str(r.get('implementResponse') or ''); H=det(r)
    hub=bool(r.get('subTasks')); dec=r.get('adhocResolution')=='decompose'
    pre=any('preliminary size check -> decompose' in d for _,d,_ in H) or ir.startswith('Preliminary size check')
    if r['id'].startswith('file-decompose'): return 'file-decompose'
    if re.search(r'"mode"\s*:\s*"split"',ir[:300]) or r.get('candidateSplitProposals'): return 'candidate-split'
    if ir.startswith('Scope-complexity gate'): return 'scope-gate'
    if ir.startswith('Auto-decomposed after a turn-budget'): return 'giveup-exhausted'
    if ir.startswith('Auto-decomposed'): return 'giveup-nojson' + ('-plansteps' if 'from the plan' in ir[:400] else '')
    if ir.startswith('Preliminary size check'): return 'preliminary'
    agentic=any((d.startswith('agentic, ') and 'resolution=decompose' in d) or ('local-agentic-write=decompose' in d and st=='draft-attempt') for st,d,_ in H)
    if agentic and (hub or dec): return 'voluntary-implement'
    if pre: return 'preliminary' if (hub or dec) else 'sizecheck-rejected-then-not-split'
    vol=any(('resolution=decompose' in d) or ('=decompose' in d and st=='draft-attempt') for st,d,_ in H)
    if hub or dec or r.get('subTaskProposals'):
        if vol or (dec and ir): return 'voluntary-implement'
        if hub and not ir and not H: return 'hand/other-hub'
        if hub and not dec and not ir: return 'hand/other-hub'
        return 'voluntary-implement' if ir else 'hand/other-hub'
    if vol: return 'voluntary-rejected-or-continued'
    return None

def built(r):
    if str(r.get('implementResponse') or ''): return True
    return any(st.startswith('implement') or st=='draft-attempt' for st,d,_ in det(r)) or bool(r.get('rawDiff')) or bool(r.get('draftAttempts'))

# ---- git snapshots
_snap={};_tree={};_lc={};_cat={}
def git(repo,*a):
    return subprocess.run(['git','-C',repo]+list(a),capture_output=True,text=True,errors='replace').stdout
def tree(repo,day):
    k=(repo,day)
    if k not in _snap:
        sha=git(repo,'rev-list','-1',f'--before={day}T23:59:59','HEAD').strip()
        if not sha: _snap[k]={}
        else:
            if (repo,sha) not in _tree:
                t={}
                for l in git(repo,'ls-tree','-r',sha).splitlines():
                    meta,p=l.split('\t',1); t[p]=meta.split()[2]
                _tree[(repo,sha)]=t
            _snap[k]=_tree[(repo,sha)]
    return _snap[k]
def cat(repo,blob):
    if repo not in _cat:
        _cat[repo]=subprocess.Popen(['git','-C',repo,'cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE)
    p=_cat[repo]; p.stdin.write((blob+'\n').encode()); p.stdin.flush()
    head=p.stdout.readline().split()
    if len(head)<3: return ''
    data=p.stdout.read(int(head[2])+1)[:-1]
    return data.decode('utf-8','replace')
def lines(repo,blob):
    if blob not in _lc: _lc[blob]=cat(repo,blob).count('\n')
    return _lc[blob]

FILE_RE=re.compile(r'(?<![\w:/.-])((?:[\w@.-]+/)*[\w@.-]+\.(?:js|mjs|cjs|ts|tsx|jsx|py|sh|json|jsonl|css|html|yml|yaml|toml|sql|md))(?!\w)')
def files_in(text):
    out={}
    for m in FILE_RE.finditer(text):
        p=m.group(1)
        if p.startswith('./'): p=p[2:]
        if 'node_modules/' in p or p.startswith('queue/') or p.endswith('.jsonl'): continue
        b=os.path.basename(p)
        if b in ('Node.js','next.js'): continue
        if b not in out or len(p)>len(out[b]): out[b]=p
    return list(out.values())
is_test=lambda p: bool(re.search(r'\.test\.|(^|/)test_[^/]*$|(^|/)tests?/',p))
is_doc=lambda p: p.endswith('.md')
def resolve(t,p):
    if p in t: return p
    c=[x for x in t if x.endswith('/'+p)]
    if not c and '/' in p: c=[x for x in t if os.path.basename(x)==os.path.basename(p)]
    return c[0] if len(c)==1 else (sorted(c,key=len)[0] if c else None)

def func_len(src,name,py):
    L=src.split('\n')
    pat=re.compile(r'^(\s*)(?:(?:export\s+)?(?:async\s+)?function\s+%s\b|(?:const|let)\s+%s\s*=\s*(?:async\s*)?(?:\(|function)|(?:async\s+)?def\s+%s\b)'%((re.escape(name),)*3))
    for i,l in enumerate(L):
        m=pat.match(l)
        if m:
            ind=len(m.group(1))
            for j in range(i+1,min(len(L),i+3000)):
                s=L[j]
                if py:
                    if s.strip() and len(s)-len(s.lstrip())<=ind and not s.lstrip().startswith((')',']','#')): return j-i
                elif s.startswith(' '*ind+'}'): return j-i+1
            return 0
    return 0

def numbered(text):
    return len(re.findall(r'(?m)^\s*(?:\*\*)?\(?\d{1,2}[.)](?:\*\*)?\s+\S',text))
def plan_steps(text):
    n=0
    for l in text.split('\n'):
        if re.match(r'^\s*CRITERIA:',l,re.I): break
        if re.match(r'^\s*(?:\*\*)?\d+[.)](?:\*\*)?\s+',l): n+=1
    return n

def features(r):
    c=pc(r); req=str(r.get('title') or '')+'\n'+str(c.get('rawText') or c.get('body') or '')
    plan=plan_of(r)
    repo=r.get('generatedForRepoRoot') or AM
    if not os.path.isdir(os.path.join(repo,'.git')): repo=AM
    day=str(r.get('createdAt') or '2026-12-13')[:10]
    t=tree(repo,day)
    rf=files_in(req); pf=files_in(plan.split('CRITERIA:')[0])
    allf={os.path.basename(p):p for p in pf}
    for p in rf: allf.setdefault(os.path.basename(p),p)
    srcs=[];tests=[];docs=[];new=[];exist=[]
    for p in allf.values():
        rp=resolve(t,p)
        if is_doc(p): docs.append(p); continue
        if is_test(p): tests.append(p); continue
        srcs.append(p)
        if rp: exist.append(rp)
        elif t: new.append(p)
    lc=[lines(repo,t[p]) for p in exist]
    idents=set(re.findall(r'`([A-Za-z_]\w{4,})(?:\(\))?`',req+plan))|set(re.findall(r'\b([a-z]+[A-Z]\w{3,})\(',req+plan))
    fmax=0
    for p in exist[:6]:
        src=cat(repo,t[p])
        for n in list(idents)[:40]:
            if n in src: fmax=max(fmax,func_len(src,n,p.endswith('.py')))
    both=req+'\n'+plan
    ui=bool(re.search(r'python/dashboard/(static|templates)|\.html\b|\.css\b|dashboard (tab|page|card|button|UI)|\bbutton\b',both))
    api=bool(re.search(r'python/dashboard/routes|app\.py|/api/\w',both))
    core=bool(re.search(r'(?<![\w/])src/[\w/.-]+\.js|scripts/[\w.-]+\.(sh|js|py)',both))
    layers=ui+api+core
    eps=len(set(re.findall(r'/(?:api|plugins)/[\w\-/]+',both)))
    wants=numbered(str(c.get('rawText') or ''))
    bul=len(re.findall(r'(?m)^\s*[-*•]\s+\S',str(c.get('rawText') or '')))
    ac=r.get('acceptanceCriteria') or []
    return dict(reqlen=len(str(c.get('rawText') or '')),planlen=len(plan),srcn=len(srcs),reqsrcn=len([p for p in rf if not is_test(p) and not is_doc(p)]),
      testn=len(tests),docn=len(docs),newn=len(new),existn=len(exist),maxlines=max(lc or [0]),totlines=sum(lc),fmax=fmax,
      steps=plan_steps(plan),crit=len(ac),wants=wants,bullets=bul,layers=layers,eps=eps,
      wiring=int(bool(new) and bool(tests) and bool(exist)),
      every=int(bool(re.search(r'\b(each of|every|across|all callers|all (the )?(writers|callers|sources))\b',req,re.I))),
      repos=(r.get('shape') or {}).get('class')=='cross-repo',files=sorted(srcs),repo=os.path.basename(repo))

def origin(r):
    c=pc(r); raw=str(c.get('rawText') or '')
    if c.get('decomposedFrom') or r.get('atomic'): return 'hub-piece'
    if str(c.get('raisedFrom') or '').startswith('feature-forge'): return 'ff-piece'
    if c.get('brainDumpEntryId') or r['id'].startswith('adhoc-brain-dump'): return 'brain-dump'
    if re.search(r'\bSAW\b.{0,400}\bWANTED\b|\bSAW:|\bWANTED:',raw,re.S): return 'friction(SAW/WANTED)'
    return 'other-adhoc'

rows=[]
for r in recs.values():
    k=kind(r)
    src=r.get('source') or '?'
    rows.append(dict(id=r['id'],src=src,kind=k,hub=bool(r.get('subTasks')),origin=origin(r),created=str(r.get('createdAt') or '')[:10],
      model=str(r.get('draftModel')),prehist=any('preliminary size check -> decompose' in d for _,d,_ in det(r)),planrej=any('decompose plan rejected' in d for _,d,_ in det(r)),turns=r.get('implementTurns'),built=built(r),hasplan=bool(plan_of(r)),folder=os.path.relpath(r['_f'],Q).split(os.sep)[0],nsub=len(r.get('subTasks') or r.get('subTaskProposals') or [])))
    if (src=='manual' and plan_of(r) and (built(r) or k)) or (k and plan_of(r)):
        rows[-1]['f']=features(r)
json.dump(rows,open(S+'/rows.json','w'))
print('records',len(recs),'manual',sum(x['src']=='manual' for x in rows),'with features',sum('f' in x for x in rows))
