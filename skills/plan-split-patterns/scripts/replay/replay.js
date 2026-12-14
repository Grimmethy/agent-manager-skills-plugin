// Replays the new size check on a hub's original request. Read-only on live data: the task is an in-memory copy, the pipeline dir is scratch,
// only the GPU tickets are the real ones (lowest class, so live work goes first). Run: node replay.js <input.json> with env set by run.py.
const AM = `${process.env.REPOS}/agent-manager`;
const fs = require('fs');
const task = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const { runPreliminaryDecomposeGate } = require(`${AM}/src/lib/draft-context.js`);
const { setDecomposePassRunner } = require(`${AM}/src/decompose-pass-route.js`);
const { runDecomposePass } = require(process.env.HT_PASS || `${process.env.REPOS}/agent-manager-hub-tasks/src/decompose-pass.js`);
const gpuArbiter = require(`${AM}/src/gpu-arbiter.js`);
const { localOllamaLockKey } = require(`${AM}/src/lib/ollama-lock-key.js`);
const local = require(`${AM}/src/local-client.js`);
let answer = '';
setDecomposePassRunner({ runDecomposePass });
const ctx = {
  resolvedCallIsLocal: true,
  maybeLocked: (_l, fn) => gpuArbiter.withGpu(process.env.AGENT_MANAGER_INSTANCES_DIR, { cls: 'audit', model: process.env.LOCAL_MODEL, lockKey: localOllamaLockKey(), taskId: `replay-${task.id}`, phase: 'decompose-check' }, fn),
  resolvedLocalCall: async (opts) => { const r = await local.call({ ...opts, allowSideFindings: false }); answer = (r && r.response) || ''; return r; },
};
(async () => {
  const t0 = Date.now();
  const gate = await runPreliminaryDecomposeGate(task, ctx);
  const out = gate === true ? { verdict: 'split', pieces: task.subTaskProposals.map((p) => p.title) }
    : gate && gate.needsClarification ? { verdict: 'asks', question: task.needsClarification.openQuestions }
      : gate ? { verdict: 'failed', why: gate.reason }
        : { verdict: (task.history || []).some((h) => /skipped/.test(h.detail || '')) ? 'skipped' : 'one pass', answer: answer.slice(0, 200) };
  process.stdout.write(`\nRESULT ${JSON.stringify({ ...out, fromPlanUnits: /from the plan units/.test(JSON.stringify(task.history)), secs: Math.round((Date.now() - t0) / 1000) })}\n`);
  process.exit(0);
})().catch((e) => { process.stdout.write(`\nRESULT ${JSON.stringify({ verdict: 'error', why: e.message })}\n`); process.exit(1); });
