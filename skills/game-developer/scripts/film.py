"""A film of the game, frame by frame. film.py find FROM TO | film.py shoot SEED OUTDIR   (browser: headless Brave on the second machine, reached on 127.0.0.1:9333)"""
import sys,json,base64,pathlib,time
from playwright.sync_api import sync_playwright
FPS=30; LONG=30
START="""(()=>{let now=1000,q=[],s=1;window.film={get now(){return now},seed(n){s=n>>>0},tick(ms){now+=ms;const l=q;q=[];for(const f of l)f(now)}};
 performance.now=()=>now;window.requestAnimationFrame=f=>{q.push(f);return q.length};window.cancelAnimationFrame=()=>{};
 Math.random=()=>{s=s+0x6D2B79F5|0;let t=Math.imul(s^s>>>15,1|s);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}})()"""
DIRECT="""async()=>{const v=viewer,me=v.me,P=await import(new URL('people.mjs',document.querySelector('script[src]').src));
 const nap=()=>new Promise(r=>{const c=new MessageChannel();c.port1.onmessage=r;c.port2.postMessage(0)}),wait=ms=>new Promise(r=>setTimeout(r,ms));
 const p=P.commoner('human');p.name='Rowan';p.gear.weapon='shortbow';p.gear.weapons=['shortbow','longsword'];p.gear.armour='leather';p.gear.potions=2;p.wear.hair=P.choices('human').hair[2];
 film.enter=async()=>{await v.game.show(structuredClone(p));document.getElementById('menu').hidden=true;v.game.enter(structuredClone(p));document.body.classList.remove('menu');v.begin();await wait(300)};
 await film.enter();const real=Math.random;for(let i=0;i<48;i++){Math.random=()=>(i%24+.5)/24;v.mob.length=0;await v.spawn(true)}for(let i=0;i<8;i++){let n=0;Math.random=()=>n++?(i+.5)/8:.1;v.mob.length=0;await v.spawn(true)}Math.random=real;
 await v.wield('longsword');await v.wield('shortbow');await wait(1500);v.sound.play=(name,{near=1,pan=0,wait=0,...o}={})=>film.log.push({at:film.t+wait,name,near,pan,o});
 const turn=(to,most)=>{const d=v.reach(to-v.cam.way);film.spin=film.spin*.7+.3*Math.max(-most,Math.min(most,d*7));v.cam.way+=film.spin/FPS};
 const tip=(to)=>{v.cam.tip+=Math.max(-.6,Math.min(.6,(to-v.cam.tip)*6))/FPS},far=g=>Math.hypot(g.x-me.x,g.z-me.z),face={R:'L',L:'R',H:'H'};
 const go=(x,z,k=1)=>{const [a,b]=v.arena().way(me.x,me.z,x,z,.2),d=Math.atan2(a-me.x,b-me.z);v.stick.x=k*Math.sin(d-v.cam.way);v.stick.y=k*Math.cos(d-v.cam.way);return d},stay=()=>{v.stick.x=v.stick.y=0};
 film.reset=async n=>{film.seed(n);film.log=[];film.t=0;film.spin=0;film.jobs=[];film.aim=null;film.up=0;film.last='';film.swap=0;film.stats={bow:0,sword:0,shots:0,down:0,low:99,at:[]};film.was=new Set();film.next=[.1,2.2,5.5,9,12.5,15.5,17.5,20,22.5];await film.enter();film.seed(n);me.way=0;const box=[...document.querySelectorAll('body *')].find(e=>!e.children.length&&e.textContent.includes('is in the farmyard'));if(box)box.textContent='';const m=v.map();v.cam.way=Math.atan2(m.door[0],m.door[1])+Math.PI;v.cam.tip=.3;for(const k in me.loads)me.loads[k]=0};
 film.play=()=>{const t=film.t,m=v.map(),st=film.stats,all=v.mob.filter(g=>g.hp>0&&!g.leaving);if(film.next.length&&t>film.next[0]){film.next.shift();if(all.length<4)film.jobs.push(v.spawn(true))}
  for(const g of v.mob)if(g.hp<=0&&!film.was.has(g)){film.was.add(g);film.swap?st.sword++:st.bow++;st.at.push(+t.toFixed(1))}if(me.hp<=0){st.down=1;stay();return}st.low=Math.min(st.low,me.hp);
  if(me.hp<=3&&me.potions)v.drink();const out=all.filter(g=>!g.through).sort((a,b)=>far(a)-far(b)),near=out[0];
  if(!film.swap&&(t>18.5||t>12&&(near&&far(near)<2||Math.hypot(me.x-m.den[0],me.z-m.den[1])<3.5))&&!me.hold&&!me.act){film.swap=t;st.near=+Math.hypot(me.x-m.den[0],me.z-m.den[1]).toFixed(1);film.jobs.push(v.wield('longsword'))}
  if(!film.swap||me.stats.shot){
   const g=film.aim&&film.aim.hp>0&&!film.aim.through&&far(film.aim)<11&&me.hold?film.aim:out.find(g=>far(g)<10);film.aim=g;
   if(!g){const d=go(...m.door);turn(d+Math.PI,1.6);tip(.27);return}
   const s=v.sights(),f=far(g),fly=f/15,q=[g.x+(g.vx||0)*fly,g.y+g.tall*.55+1.5*fly*fly,g.z+(g.vz||0)*fly],d=q.map((a,i)=>a-s.eye[i]),l=Math.hypot(...d),a=v.reach(Math.atan2(d[0],d[2])-Math.atan2(s.dir[0],s.dir[2])),u=Math.asin(d[1]/l)-Math.asin(s.dir[1]);
   turn(v.cam.way+a,2.4);tip(v.cam.tip-u);if(!me.act&&Math.abs(a)<.5&&!film.swap&&me.air>30){v.swing('R')}
   if(me.hold&&me.held>.85&&Math.abs(a)<.022&&Math.abs(u)<.03||me.held>2.4&&me.hold){v.release();st.shots++}
   if(f>3.5)go(...m.door,me.hold?.6:1);else if(f<2.2){v.stick.x=0;v.stick.y=.7}else stay();return}
  if(!near){const d=go(...m.door);turn(d+Math.PI,1.8);tip(.33);return}
  const f=far(near),b=Math.atan2(near.x-me.x,near.z-me.z);turn(b+Math.PI,3);tip(.36);
  const hit=out.find(g=>far(g)<1.5&&/^attack/.test(g.act||'')&&!g.stats.shot&&(g.tell||!g.hold&&g.t<.3));
  if(hit&&!me.hold&&(!me.act||/^block/.test(me.act))){v.guard(face[hit.from]);film.up=t+.35;stay();return}
  if(film.up){if(t<film.up){stay();return}film.up=0;v.guard(null)}
  if(me.hold){if(me.held>film.hold&&f<1.15)v.release();else if(me.held>1.4)v.release();f>.8?go(near.x,near.z,.8):stay();return}
  if(f<1.35&&!me.act&&Math.abs(v.reach(b-me.way))<.5&&me.air>25){const no=/^block/.test(near.act||'')?face[near.act.slice(5)]:'',can=['R','L','H'].filter(x=>x!==no&&x!==film.last);film.last=can[Math.floor(Math.random()*can.length)];film.hold=.18+Math.random()*.3;v.swing(film.last)}
  f>.85?go(near.x,near.z):stay()};
 film.step=async()=>{film.play();await Promise.all(film.jobs.splice(0));film.tick(1000/FPS);film.t+=1/FPS;for(const a of document.getAnimations()){a.pause();a.currentTime=(a.currentTime||0)+1000/FPS}await nap();await nap()};
 film.run=async(n,to)=>{await film.reset(n);while(film.t<to)await film.step();return{n,...film.stats,hp:me.hp,far:+Math.hypot(me.x-v.map().den[0],me.z-v.map().den[1]).toFixed(1),swap:+film.swap.toFixed(1),log:film.log.length}};
 const c=document.createElement('style');c.textContent='#buttons,#stick,#menu,#land,#mute,header,.panel,#along{display:none!important}';document.head.append(c);return[v.map().door,v.map().den,me.stats.hp,me.stats.weapon]}""".replace('FPS',str(FPS))
def ready(c,er):
    pg=c.new_page(); pg.on('pageerror',lambda e:er.append(str(e)[:300])); pg.set_default_timeout(50000); pg.add_init_script(START); pg.goto('http://127.0.0.1:8794/index.html')
    pg.wait_for_function("window.viewer&&viewer.map()&&document.querySelectorAll('.place').length===10",polling=200); pg.evaluate(DIRECT); return pg
if __name__=='__main__':
    with sync_playwright() as p:
        find=sys.argv[1]=='find'; b=p.chromium.connect_over_cdp('http://127.0.0.1:9333'); c=b.new_context(viewport={'width':1280,'height':720},device_scale_factor=.25 if find else 1.5); er=[]; t0=time.time()
        if find:
            for n in range(int(sys.argv[2]),int(sys.argv[3])):
                if time.time()-t0>55: break
                pg=ready(c,er); print(json.dumps(pg.evaluate(f"film.run({n},{LONG})")),round(time.time()-t0,1),er[:2],flush=True); pg.close()
        else:
            out=pathlib.Path(sys.argv[3]); out.mkdir(parents=True,exist_ok=True); pg=ready(c,er); pg.evaluate(f"film.reset({sys.argv[2]})"); first,last=(int(sys.argv[4]),int(sys.argv[5])) if len(sys.argv)>5 else (0,FPS*LONG)
            for i in range(FPS*LONG):
                pg.evaluate("film.step()")
                if first<=i<last: pg.screenshot(path=str(out/f'{i:04d}.jpg'),type='jpeg',quality=93)
                if i%150==0: print(i,round(time.time()-t0),flush=True)
            json.dump(pg.evaluate("film.log"),open(out/f'sound-{first}.json','w')); print(json.dumps(pg.evaluate("film.stats")),er)
        c.close()
