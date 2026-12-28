// Every finished first code build of the last 3 days: answer text, model, lane, result, and whether an extra pass ran. Read-only for the pipeline.
// Usage: node first_answers.js OUT.json (about 80 seconds)
// It prints two counts: 'first answers' (result passed, no extra pass) and 'extra-pass builds' (result passed after an extra pass).
// Builds that did not pass are in neither count. countFirstAnswers(rows) does the split and makes no model call.
const fs=require('fs');

function countFirstAnswers(rows){
  let firstAnswers=0,extraPass=0;
  for(const r of rows){
    if(r.result!=='passed') continue;
    if(Array.isArray(r.extra)&&r.extra.length>0) extraPass++; else firstAnswers++;
  }
  return {firstAnswers,extraPass};
}

function main(){
  const path=require('path');
  const R=require('child_process').execFileSync('skill-config',['get','REPOS'],{encoding:'utf8'}).trim()+'/',O=R+'agent-manager-pipeline-ops/src/';
  const m=require(O+'yield-measure.js'),s=require(O+'yield-records.js');const from=new Date(Date.now()-3*864e5).toISOString();
  const q=s.projectQueues(s.readProjects(R+'agent-manager/projects.json'));const {records}=s.loadRecords(q,{sinceMs:Date.parse(from)});const calls=s.loadModelCalls(q,from,[]);
  const out=m.firstBuilds(records,calls,{from}).filter(m.isCodeBuild).filter(b=>b.result!=='pending').map(b=>{const h=b.rec.history,win=h.slice(b.k,(b.j||h.length-1)+1);
  return {id:b.id,project:b.rec._project,start:h[b.k].at,result:b.result,model:b.model,lane:b.lane,stop:b.text,response:m.firstResponse(b).response||'',keys:Object.keys(m.firstResponse(b)),merged:m.recordMerged(b.rec),
  extra:win.filter(e=>/one more pass before review|asked once more to choose/.test(String(e.detail||e.note||''))).map(e=>String(e.detail||e.note)),att:(b.rec.draftAttempts||[]).slice(0,1).map(a=>Object.keys(a))[0]}});
  fs.writeFileSync(process.argv[2],JSON.stringify(out));
  const c=countFirstAnswers(out);
  console.log('rows',out.length,'first answers',c.firstAnswers,'extra-pass builds',c.extraPass,JSON.stringify(out[0]&&out[0].att),out[0]&&out[0].keys);
}

if(require.main===module) main();
module.exports={countFirstAnswers};
