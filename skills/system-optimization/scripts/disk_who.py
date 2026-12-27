"""Read-only, 45 s: who reads, writes and waits on the hard disk, by program, and which folders are open while waiting."""
import os,time,collections,re
def name(p):
    c=open(f'/proc/{p}/cmdline').read().split('\0')
    b=os.path.basename(c[0])
    if b.startswith('git'): 
        a=[x for x in c[1:] if x and not x.startswith('-') and '/' not in x and '=' not in x]; return 'git '+(a[0] if a else '')
    s=[os.path.basename(x) for x in c[1:] if re.search(r'\.(js|py|sh|mjs)$',x)]
    if '-m' in c: s=[c[c.index('-m')+1]]
    return (s[0] if s else b)[:46]
last={};nm={};rd=collections.Counter();wr=collections.Counter();D=collections.Counter();F=collections.Counter();n=0
g=lambda:open('/sys/block/sda/stat').read().split()
a=g();t=time.time();base=True
while time.time()-t<45:
    for p in os.listdir('/proc'):
        if not p.isdigit(): continue
        try:
            st=open(f'/proc/{p}/stat').read().rsplit(')',1)[1].split()[0]
            io=dict(l.split(': ') for l in open(f'/proc/{p}/io').read().splitlines()); r,w=int(io['read_bytes']),int(io['write_bytes'])
            if p not in nm: nm[p]=name(p); last[p]=(r,w) if base else (0,0)
            rd[nm[p]]+=r-last[p][0]; wr[nm[p]]+=w-last[p][1]; last[p]=(r,w)
            if st=='D':
                D[nm[p]]+=1
                for fd in os.listdir(f'/proc/{p}/fd'):
                    x=os.readlink(f'/proc/{p}/fd/{fd}')
                    if x.startswith('/media') and '.log' not in x and '.lock' not in x:
                        k='git objects' if '/.git/' in x or '/objects/' in x else re.sub(r'.*/github/([^/]+)/(queue/[^/]+)?.*',r'\1/\2',x); F[k]+=1
        except Exception: pass
    base=False; n+=1; time.sleep(.25)
b=g(); T=time.time()-t; d=[int(y)-int(x) for x,y in zip(a,b)]
print(f'sda {T:.0f}s: reads {d[0]/T:.0f}/s {d[2]/2048/T:.1f} MB/s avg {d[2]/2/max(d[0],1):.0f} KB | writes {d[4]/T:.0f}/s {d[6]/2048/T:.1f} MB/s | busy {d[9]/T/10:.0f}% | samples {n}')
print('MB read from disk:',[(k,round(v/1e6,1)) for k,v in rd.most_common(16)])
print('MB written:',[(k,round(v/1e6,1)) for k,v in wr.most_common(10)])
print('times seen waiting:',D.most_common(20)); print('open while waiting:',F.most_common(12))
