# usage: diff_check.py <feature-slug-prefix>
# NOPIECES = add op with no pieces (Feature Forge refuses it), SELFDEP = item depends on itself.
# Summarises the last Grill reply's checklist-diff: op, id, title, deps, BLANK if any body has a blank line (would detach pieces), M1 if it carries a Milestone line, piece titles.
import json,re,sys,glob,os
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
pre=sys.argv[1]
fd=glob.glob(value('REPOS', missing='{REPOS}')+'/feature-forge/features/%s*'%pre)[0]
g=sorted(glob.glob(fd+'/.grill/chat-*.json'),key=os.path.getmtime)[-1]
t=json.load(open(os.path.expanduser('~/.local/state/agent-manager-chat-plugin/sessions/.agent-manager-chat-sessions/')+os.path.basename(g)))['transcript']
s=t[-1]['text']; m=re.search(r"```checklist-diff\s*(\{.*?\})\s*```",s,re.S)
if not m: print(s[:1500]); sys.exit()
for o in json.loads(m.group(1))['ops']:
    b=o.get('body','') or ''
    bad=any(('\n\n' in x.get('body','')) for x in o.get('pieces',[]))
    nopc='NOPIECES' if o['op']=='add' and not o.get('pieces') else ''
    selfdep='SELFDEP' if o.get('id') and o.get('id') in (o.get('deps') or []) else ''
    print(nopc,selfdep,o['op'],o.get('id',''),(o.get('title') or '')[:60],'deps',o.get('deps'),'BLANK' if ('\n\n' in b or bad) else 'ok','M1' if 'Milestone 1' in b else 'noM1',[p['title'][:40] for p in o.get('pieces',[])])
