import json,subprocess,sys
SP=sys.argv[1]+'/'; sys.argv=[sys.argv[0]]+sys.argv[2:]
L={i['id']:i for i in (lambda d:d if isinstance(d,list) else d.get('items',[]))(json.load(open(SP+'items-now.json')))}
o=json.load(open(SP+'prescreen.json'))
lines=int(sys.argv[1])
for pre in sys.argv[2:]:
    k=[x for x in o if x[3:3+len(pre)]==pre][0]; i=L[k]; r=o[k]; g=r['g']
    print('='*8,pre,r['project'].split('/')[-1],'| bot',r['bot'],r['level'],r['flags'],'| ahead/behind',g.get('ahead'),g.get('behind'))
    print((i.get('question') or '')[:160].replace('\n',' '))
    print('hub',g.get('id'),g.get('retired'),g.get('pieces'))
    base='origin/main' if subprocess.run(['git','-C',r['project'],'rev-parse','-q','--verify','origin/main'],capture_output=True).returncode==0 else 'origin/master'
    ref='origin/'+r['branch']
    print(subprocess.run(['git','-C',r['project'],'diff','--stat',base+'...'+ref],capture_output=True,text=True).stdout[-500:])
    d=subprocess.run(['git','-C',r['project'],'diff','-U1',base+'...'+ref],capture_output=True,text=True).stdout.splitlines()
    print('\n'.join(l[:170] for l in d[:lines]))
