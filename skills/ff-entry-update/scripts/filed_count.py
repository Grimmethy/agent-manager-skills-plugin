# usage: filed_count.py <feature-slug-prefix>
# Prints per item: filed pieces / all pieces, and whether the item body has a Milestone line.
# Uses Feature Forge's own parser, so it sees exactly what Feature Forge sees.
import sys,glob,os
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
_SC = [os.path.join(os.path.dirname(os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       os.path.dirname(os.path.realpath(os.path.expanduser('~/.local/bin/skill-config')))]
sys.path[:0] = [p for p in _SC if os.path.isfile(os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402
sys.path.insert(0,value('REPOS', missing='{REPOS}')+'/feature-forge')
from server.core import checklist as c
txt=open(glob.glob(value('REPOS', missing='{REPOS}')+'/feature-forge/features/'+sys.argv[1]+'*/checklist.md')[0]).read()
for it in c.parse(txt):
    if it.get('kind')=='item':
        ps=c.pieces(it)
        print(it['id'], sum('task' in x['meta'] for x in ps),'/',len(ps), 'M1' if any('Milestone' in l for l in it['body']) else '-', (it.get('title') or '')[:60])
