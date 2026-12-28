// Paste into javascript_tool on a Zoom cloud-recording share page after a REAL click on the Transcript tab.
// Step A: find the scroll container and collect every row (one call, about 10-20 s). Result stays in window.__rows.
const row=[...document.querySelectorAll('div')].find(e=>/^[^\n]+\s*\d\d:\d\d:\d\d/.test((e.innerText||'').trim())&&e.className.toString().includes('transcript-list-item'));
let sc=row; while(sc&&!(sc.scrollHeight>sc.clientHeight+50&&/auto|scroll/.test(getComputedStyle(sc).overflowY))) sc=sc.parentElement;
const seen=new Map(); sc.scrollTop=0; await new Promise(r=>setTimeout(r,300)); let last=-1,stuck=0;
for(let i=0;i<600;i++){
  document.querySelectorAll('.transcript-list-item').forEach(el=>{const t=el.innerText.replace(/\u00a0/g,' ').trim(); const key=(el.getAttribute('data-index')||'')+'|'+t.slice(0,60); if(!seen.has(key)) seen.set(key,{pos:sc.scrollTop+el.offsetTop,t});});
  sc.scrollTop+=380; await new Promise(r=>setTimeout(r,90));
  if(sc.scrollTop===last){ if(++stuck>3) break; } else stuck=0; last=sc.scrollTop;
}
window.__rows=[...seen.values()].sort((a,b)=>a.pos-b.pos); window.__rows.length
// Step B (second call, fire and forget; the receiver must already be running; the owner may have to click a permission prompt once):
// const body='# <title> - <date> (Zoom replay transcript, pulled <date>)\n\n'+window.__rows.map(r=>{const p=r.t.split('\n').map(s=>s.trim()).filter(Boolean); return /\d\d:\d\d:\d\d/.test(p[1]||'')?'['+p[1]+'] '+p[0]+': '+p.slice(2).join(' '):'    (continued) '+p.join(' ');}).join('\n')+'\n';
// fetch('http://127.0.0.1:7791/',{method:'POST',mode:'no-cors',headers:{'Content-Type':'text/plain'},body}); 'fired'
