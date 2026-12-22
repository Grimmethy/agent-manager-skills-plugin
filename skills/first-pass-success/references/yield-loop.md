# Yield loop: tools, state and traps (current as of 2026-12-21; full history in ../archive/2026-12-21/)

## Where things are
- Code in agent-manager-pipeline-ops (src/yield-*.js, bin/yield-report.js, yield-replay.js, yield-fix.js); card in agent-manager (python/dashboard/routes/pipeline_ops_workers.py, pipeline-ops-workers-panel.js). Settings `~/.config/pipeline-ops/yield.env` (YIELD_BATCH, YIELD_SCORE_LINE, YIELD_MIN_RECORDS, YIELD_NEW_FAILURES, YIELD_FIX_REPO). State `yield-investigate.json`, `yield-ledger.jsonl`, `yield-batch*.jsonl`, `yield-fixes.json` in the pipeline-ops state folder.
- The score line decides filing (owner 12-16): above it files a fix, below it triggers a follow-up investigation; the gate and rolling benchmark are dropped. The line is the owner's number; pick after reading a replay.
- `node src/yield-score.js --spread` needs a bounded window (loading all records gets killed).

## Running it
- The yield drain is short-lived and respawns per trigger: a merge is live once the worker checkout is fast-forwarded. A long pass keeps old code: after SIGTERM also end its current gpu-arbiter lease child (your own drain only, by exact pid).
- Every worker merge: look for its beat and state file. Old beats on all workers mean the watchdog is stuck in a sweep, not the worker.
- After a prompt fix an already-judged cause is not re-judged: back up the state file and drop that cause's verdicts and seen entries while no model call runs. Judge five answers, show the owner, then continue.
- A withdrawn or archived loop-filed task: check what its dedupe fingerprint does next. A loop-filed fix naming a label that hides several mechanisms: archive it so the cause is investigated again.
- A fix that touches a pipeline file can close a cause by accident (yield-fixed.js matches shared words): check a new FIXED-SINCE-MERGE row against the merge.

## Reading answers and records
- Check answers against their quotes AND the record: a real quote with a wrong label passes; the quote can come from an earlier stop. Cut later blocks (HUMAN DESIGN DECISION) from the task text before judging a first build.
- A cause defined by a label needs a question that asks past the label. Every closed-list answer needs a definition.
- A count groups by the stopping gate, not by why. A first build out of turns that is requeued counts as a failed first pass (owner 12-17).
- A rule found from model quotes or labels is replayed over BOTH failed and approved builds before it is filed (two planned checks failed this).

## Writing tests for it
- agent-manager tests need AGENT_MANAGER_REPO_ROOT (`boxed.sh env AGENT_MANAGER_REPO_ROOT=$PWD node --test ...`). Worker files must contain no model name. Put new tests in new files. Assert the reason, not only the outcome. Settings tests: read the setting back. Mutant patterns must match real indentation; remove old mutant files before a new set. A test never reaches the real model.
