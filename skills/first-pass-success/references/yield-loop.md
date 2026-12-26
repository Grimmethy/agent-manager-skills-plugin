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

## Why it had produced no result by 2026-12-22 (measured)
- It runs (2,100 wakes, 17 of 27 causes with a verdict) but none of the 11 fixes it filed was merged: 2 archived, 9 open and unbuilt. The rate stood at 17%.
- Its causes are labels. One label holds several mechanisms: 'design question' held 8 of the 16 hand-read cases, 'review REJECT' 7. The answers are a closed list, and 8 of 17 verdicts are 'the draft did not do what the task asked', which names no fault to repair.
- The model reads one record at a time. It never sees the code that stopped the build, the builds that passed, or open requests, so it cannot name a file.
- The fix text asks the lane to find the cause again, in pipeline-ops (YIELD_FIX_REPO), while 8 of the 10 fixes found by hand belong in agent-manager. A lane sees only its own repo.
- Fixes carry no `blocks`, so they stood at places 166 to 278 of the dispatch queue.
- 43 of 59 holds are 'score under the line'. The score measures agreement between answers, not truth; the replay check did not run in 52 of 59.
- What the hand run did that worked: follow one stop to the line of code or template that made it, count that mechanism over failures AND passes, search for an open fix, then file in the owning repo with file names and a test.
