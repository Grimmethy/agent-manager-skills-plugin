"""filmsound.py sound.json out.wav SECONDS: the game's own sounds, each at its moment, through the game's own mix."""
import sys,json,base64,struct
from playwright.sync_api import sync_playwright
log=json.load(open(sys.argv[1])); L=float(sys.argv[3])
with sync_playwright() as p:
    b=p.chromium.connect_over_cdp('http://127.0.0.1:9333'); c=b.new_context(); pg=c.new_page(); pg.goto('http://127.0.0.1:8794/index.html')
    r=pg.evaluate("""async([log,L])=>{const {SOUNDS}=await import(new URL('sound.mjs',document.querySelector('script[src]').src)),R=48000,c=new OfflineAudioContext(2,R*L,R),m=c.createDynamicsCompressor();m.threshold.value=-14;m.ratio.value=6;const g=c.createGain();g.gain.value=.5;m.connect(g);g.connect(c.destination);let n=0,bad=[];
     for(const s of log){if(s.near<.02||s.at>=L)continue;const v=c.createGain(),q=c.createStereoPanner();v.gain.value=s.near;q.pan.value=Math.max(-1,Math.min(1,s.pan));v.connect(q);q.connect(m);try{SOUNDS[s.name](c,v,s.at+.005,s.o);n++}catch(e){bad.push(s.name+e)}}
     const o=await c.startRendering(),l=o.getChannelData(0),r=o.getChannelData(1),i=new Int16Array(l.length*2);let top=0;for(let k=0;k<l.length;k++){top=Math.max(top,Math.abs(l[k]),Math.abs(r[k]));i[2*k]=Math.max(-1,Math.min(1,l[k]))*32767;i[2*k+1]=Math.max(-1,Math.min(1,r[k]))*32767}
     const u=new Uint8Array(i.buffer);let t='';for(let k=0;k<u.length;k+=32768)t+=String.fromCharCode(...u.subarray(k,k+32768));return{n,bad,top,d:btoa(t)}}""",[log,L]); c.close()
d=base64.b64decode(r['d']); open(sys.argv[2],'wb').write(b'RIFF'+struct.pack('<I',36+len(d))+b'WAVEfmt '+struct.pack('<IHHIIHH',16,1,2,48000,192000,4,16)+b'data'+struct.pack('<I',len(d))+d); print(r['n'],'sounds',r['bad'][:3],'loudest',round(r['top'],2))
