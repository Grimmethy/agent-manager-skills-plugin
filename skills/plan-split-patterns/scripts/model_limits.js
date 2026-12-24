// First code builds joined with the size of the task as written. Read-only for the pipeline.
// Usage: node model_limits.js OUT.json <project,project> [days]   (24 days of agent-manager: under 100 s; run project groups in parallel, not at idle IO priority)
const fs=require('fs');const R=require('child_process').execFileSync('skill-config',['get','REPOS'],{encoding:'utf8'}).trim()+'/',O=R+'agent-manager-pipeline-ops/src/';
const m=require(O+'yield-measure.js'),s=require(O+'yield-records.js');const days=Number(process.argv[4]||7);const only=process.argv[3].split(",");
const from=new Date(Date.now()-days*864e5).toISOString();
const q=s.projectQueues(s.readProjects(R+'agent-manager/projects.json')).filter(x=>only.includes(x.label));
const {records}=s.loadRecords(q,{sinceMs:Date.parse(from)});const calls=s.loadModelCalls(q,from,[]);
const bs=m.firstBuilds(records,calls,{from}).filter(m.isCodeBuild).filter(b=>b.result!=='pending');
const P=/(?<![\w.\/-])((?:[\w.-]+\/)+[\w.-]+\.(?:js|jsx|ts|tsx|py|rs|sh|html|css|mjs))(?![\w-])/g;
const isT=f=>/test|spec/i.test(f);
const out=bs.map(b=>{const r=b.rec;const plan=String(r.planResponse||r.plan||'');const req=String(r.request||r.description||r.prompt||r.text||'');
const f=[...new Set([...(plan||req).matchAll(P)].map(x=>x[1]))];
const steps=(plan.match(/^\s*(?:\d+[.)]|#+\s*step\s*\d+)/gim)||[]).length;
return {id:b.id,project:r._project,model:b.model,lane:b.lane,start:r.history[b.k].at,result:b.result,stop:String(b.text||'').slice(0,300),merged:m.recordMerged(r),planLen:plan.length,reqLen:req.length,files:f.length,src:f.filter(x=>!isT(x)).length,steps,flist:f.slice(0,12),shape:r.shape,fs:r._fileSizes,turns:r.implementTurns,dm:r.draftModel,fb:r.firstBuild,crit:(r.acceptanceCriteria||[]).length,res:r.adhocResolution,att0:(()=>{const a=(r.draftAttempts||[])[0]||{};return {model:a.model,lane:a.lane||a.instanceId,outcome:a.outcome,reason:String(a.reason||a.blockedReason||'').slice(0,150),keys:Object.keys(a),diff:String(a.rawDiff||(a.tiers||[]).map(t=>t.rawDiff||'').sort((x,y)=>y.length-x.length)[0]||'').split('\n').filter(l=>/^[+-](?![+-])/.test(l)).length}})(),text:String((r.promptContext||{}).rawText||'').length,kind:r.kind,keys:[]}});
fs.writeFileSync(process.argv[2],JSON.stringify(out));
const c={};out.flatMap(o=>o.keys).forEach(k=>c[k]=(c[k]||0)+1);console.log(out.length,Object.entries(c).sort((a,b)=>b[1]-a[1]).slice(0,90).map(x=>x.join(':')).join(' '));
