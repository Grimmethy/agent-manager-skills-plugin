# usage: grill_wait.py <feature-slug-prefix> <min_transcript_len>  (5 after one answer round)
# Waits until the newest Grill chat of that feature has a settled assistant reply, then prints the proposed checklist-diff ops (or the reply text).
import json,sys,time,glob,os,re
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
# usage: gw.py <feature-slug-prefix> <min_transcript_len>
pre,n=sys.argv[1],int(sys.argv[2])
fd=glob.glob(value('REPOS', missing='{REPOS}')+'/feature-forge/features/%s*'%pre)[0]
g=sorted(glob.glob(fd+'/.grill/chat-*.json'),key=os.path.getmtime)[-1]
cid=os.path.basename(g)[:-5]
F=os.path.expanduser('~/.local/state/agent-manager-chat-plugin/sessions/.agent-manager-chat-sessions/%s.json'%cid)
last=None;stable=0
for i in range(110):
    try: t=json.load(open(F))['transcript']
    except Exception: time.sleep(5);continue
    x=t[-1]; s=str(x.get('text') or x.get('content') or '')
    if len(t)>=n and x.get('role')=='assistant' and len(s)>20:
        if s==last: stable+=1
        else: stable=0
        last=s
        if stable>=3: break
    time.sleep(5)
print(cid,len(t))
m=re.search(r"```checklist-diff\s*(\{.*?\})\s*```",last or '',re.S)
if m:
    d=json.loads(m.group(1))
    for o in d['ops']:
        print('#',o['op'],o.get('title'),'deps',o.get('deps'))
        for p in o.get('pieces',[]): print('   -',p['title'],'|',p['body'][:200])
else:
    print(last)
