import sys,importlib.util,os,json
sys.path.insert(0,os.getcwd())
sp=importlib.util.spec_from_file_location('h',os.path.expanduser('~/.claude/skills/chat-handler/scripts/handler.py')); h=importlib.util.module_from_spec(sp); sp.loader.exec_module(h)
import cletus_discord_config
cfg=cletus_discord_config.load(); t=cfg['token']
CH=sys.argv[1] if len(sys.argv)>1 else cfg['channel_id']
ch=h.call(t,'/channels/'+CH); g=ch['guild_id']
roles={r['id']:r['name'] for r in h.call(t,'/guilds/%s/roles'%g)}
print('channel',ch['name'],'parent',ch.get('parent_id'))
SEND=1<<11; VIEW=1<<10; HIST=1<<16
for o in ch['permission_overwrites']:
    a,d=int(o['allow']),int(o['deny'])
    print('overwrite',o['type'],o['id'],roles.get(o['id'],'(member)'),'| allow view/send/hist',bool(a&VIEW),bool(a&SEND),bool(a&HIST),'| deny view/send/hist',bool(d&VIEW),bool(d&SEND),bool(d&HIST))
m=h.call(t,'/guilds/%s/members/%s'%(g,sys.argv[2]))
if len(sys.argv)>2: print('member roles:',[roles.get(r,r) for r in m['roles']])
