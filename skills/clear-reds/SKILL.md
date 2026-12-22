---
name: clear-reds
description: Clear the red (hard-stalled) features on the Feature Forge board - snapshot the reds, triage every one by its cause (answer, re-file, re-run search, carry), batch the owner-only decisions into one list with enough background to decide, and report. Use when the owner says "clear the reds", "knock out the reds", "solve the first five reds", "keep clearing reds", or the board shows features red in the Blocked chip. Built from the 2026-12-06/07 sweeps (65 -> 19 reds).
parents: [Developer]
---

# Clear reds

## Purpose
The owner sees the board's red cards (Feature Forge stall colours, entry `stall-colours-on-the-board-...`) and wants them gone without being asked about each. Red = a hard stall: a piece waiting on a question, blocked, applied but not merged, or a feature's first piece held by a failed prior-art search. This skill is the hand-run sweep; every step points at the item that will take it over (skill-builder K4). Owner rules that apply: two failures -> the third attempt is a carry; use judgment, don't wait; standing merge yes for parked READY branches; owner items are batched and brought AFTER the whole list ("If you need me for any of them make a note and bring it to me after the whole list has been gone through", 2026-12-06), each with enough background to decide without opening a file ("The information provided in the last segment was not tremendous", 2026-12-07).

## Steps
1. **Snapshot.** `curl -s {FEATURE_FORGE}/api/features` -> every feature with `stall.colour == "red"`, in board (rank) order, with `stall.line`, `more`, `piece`. Save to `{WORK}/reds-<date>.json`.
   [automated by: stall-colours-on-the-board-... FF-3 (Blocked N chip, filed 2026-12-07) for the owner's view; stays manual: starting the sweep]

2. **Find the stuck record(s)** per red: the feature's `checklist.md` task ids -> the owning project's queue folders (blocked/, needs-clarification/). Read history, blockedReason, needsClarification. `more` > 0 means more than one piece.
   [stays manual until: invisible-information loop proposals cover it; the board already names the piece]

3. **Triage by cause, quick pass over ALL reds first:**
   | Cause | Action |
   |---|---|
   | question the code or a recorded owner decision answers (design docs `{WORK}/design-*.md`, the entry's request.md / interview.md) | answer through `/api/task/needs-clarification/<id>/answer`, labelled "Operator answer <date> (feature manager, from the code)", with verified paths |
   | already answered by the overseer answerer | leave it [automated by: agent-manager-pipeline-ops overseer-answer-questions (OVERSEER_ANSWER_QUESTIONS=on since 2026-12-06) + backlog walk 1796595594933] |
   | "not reachable / list_roots / code is in repo X" | re-file into X (`node src/queue-adhoc-task.js` with X's env, original text + RE-FILED note), archive the old as "replaced by <new id>" [automated by: pipeline-ops task 1796595669089 (REFILE-TO-PROJECT for questions)] |
   | plan truncated / degenerate | answer "keep the plan compact" + exact files |
   | criteria contradict the code | fix the text; a pending record cannot be corrected (requeue refuses pending) -> wait until it lands in blocked [automated by: agent-manager task 1796556627906] |
   | drafts with no tools ("This session has no file-editing or shell tools") | counts as a worker fault, not a task failure [automated by: agent-manager task 1796596096883] |
   | first piece held: prior-art search failed | read prior-art.md's failure line; re-run `node scripts/feature-search.js <slug>` from agent-manager with agent-manager.env sourced, one at a time, NO time limit [automated by: pipeline-ops task 1796586029230 (re-run failed searches on events)] |
   | applied but not merged | standing merge yes: `scripts/merge_ready.sh` (feature-manager skill) [automated by: checker carry 1796538429131, checker-index fix 1796592448993] |
   | "prerequisite not in the tree / gate not met" | check the prerequisite yourself: `dependsOn` records, and FF-n in the gate means the Feature Forge checklist item (`- [x] FF-n ... task: <id>`), not a sibling hub piece. Merged -> answer with the merged task id and date; never drafted -> set the prerequisite premium and leave the red; really open -> leave it (it clears when that lands) |
   | review failed 2+ times (a real escalation case) | the overseer carries it (to grimm first) once `parkAction` says carry; it reaches grimm only if its pipeline is in the registry's AGENT_MANAGER_NODE_PIPELINE_DIRS, otherwise it waits for a free wok lane. Report which of the two |
   | already built (the work exists live) | archive through the route with the evidence, then tick the Feature Forge item done in the UI: the route records 'abandoned' |
   | needs the owner (money, deletion, outward posting, credentials, a real design choice nothing settles) | do NOT act; add to `reds-owner-list-<date>.md` |

4. **What failed twice** (carry ONLY on the owner's explicit words, owner 2026-12-21; otherwise read it with `failure-reading` and fix the cause), one at a time in rank order, AFTER the quick pass: check master first (archive as built with the commit), else `feature-manager/references/hand-carry.md`; merge with `merge_ready.sh` under the standing yes; archive the record it replaces.
   [automated by: overseer FF-25 carries for managed pieces; carry choice by failure type: pipeline-ops 1796552462831]

5. **Owner list, brought at the end.** One entry per item: what the feature is, why it is stuck, the options, the recommendation and why. Present in rounds of about five in the grilling format (numbered, recommendation, "yes" accepts). Apply each answer the same turn (answer route, re-file, retire + discard verdict, Feature Forge Mark done through the UI).
   [stays manual: owner decisions]

6. **Report:** counts per action, carries (ids, merged), searches re-run, friction filed (premium yes/no), the owner list. Log in `carry-work/loop/STATE.md`; keep the table in `reds-sweep-<date>.md`.
   [stays manual: the chat report]

## Scripts
None of its own: uses `~/.claude/skills/feature-manager/scripts/` (`merge_ready.sh`, `record_verdict.py`, `file_friction.py`, `carry.sh`) and agent-manager `src/queue-adhoc-task.js`, `scripts/feature-search.js`.

## Learned
- 2026-12-06 (session 5a0da114): of 65 reds, 31 were questions the code answered, 6 failed searches, 2 already built (archive with the commit), 1 wrong repo, 11 owner items. Most "needs-human-decision" questions were not design questions.
- 2026-12-06: two of the first three "failed twice" carries were already on master: always check master before carrying.
- 2026-12-06: lanes see only the task's own repo; a piece needing values from another repo (constants, a design doc) must carry them in its text.
- 2026-12-06: a red can hide a pipeline fault (the checker skipping branches, the search GPU waits, drafts with no tools): file it as friction while clearing.
- 2026-12-07: owner items need background in the question itself (what the feature is, why stuck); a one-line summary is not enough.
- 2026-12-07: carries must put no time limit on any run; a mutation check must stub the model call.

- 2026-12-07: Three carries running suites, mutants and searches in parallel drove load to 54 and IO pressure to 98% (owner hold line: 80% io some avg60). One heavy job at a time across ALL carries; check /proc/pressure/io before starting a suite, mutation run, worktree checkout or prior-art search.
- 2026-12-10 (session 7c2da030): owner asked 'are there reds that need our attention or is grimm handling it': classify every red by WHO resolves it (grimm carry, the operator from the code or checklist, or the owner) before acting. Of 19 reds: 9 cleared by the operator (6 'prerequisite missing' answers where the prerequisite had already merged or the checklist showed it, 1 wrong repo, 1 already built, 1 contradiction settled by the recorded decision), 3 carries, 4 stuck carries on repos grimm cannot claim, 6 owner items.
- 2026-12-10: read the task text before putting 'needs a new repo / credentials' on the owner list: a draft read the New feature form's Create button as 'create a repository' and blocked itself; the owner said yes to creating a repo that was never needed.
- 2026-12-10: owner decisions are applied the same turn through the answer route, labelled 'Owner answer <date> (via operator, clear-reds)'; a decision that needs new work in another repo is queued there (queue-adhoc-task with that repo's env) and named in the answer.
- 2026-12-10: a red whose blocker is 'the diff does not apply' after a node draft can hide a good diff built in the right repo but filed in the wrong one: check it before re-filing (feature-manager Learned 2026-12-10).

- 2026-12-11 (session 7c2da030): when the top reds are carries to grimm, read the overseer ledger before guessing (`~/.local/state/agent-manager/overseer-ledger.jsonl`, rows action carry-node-skipped with the reason): 'plan limit (five-hour window, resets <time>)' and 'paused' are the usual ones; the next hourly pass carries once the window resets. A repo not in the node registry's AGENT_MANAGER_NODE_PIPELINE_DIRS can never be carried to grimm (feature-forge, books, readme-keeper): that is the 'grimm on all repos' task. Measured cost of widening to all 76 pipelines: claim read 3894 files in ~0.5 s (fine); the settle-timer orphan walk grows from 33k to 70k files (3 s to 16 s warm), so keep it off the claim path.
- 2026-12-11: board counts moved 19/206/10 -> 16/218/1 red/yellow/green in one night; reds_now.py in carry-work prints the ranked list.

- 2026-12-11 (session 7c2da030): a node-stopped design question (`stopped on grimm: design-decision`) is answered through POST /api/task/needs-clarification/<id>/answer (body {answer, project}); the route requeues to adhoc/ then pending/ but does NOT re-stamp it for the node, so a local lane (which cannot plan these tasks) can claim it first. Right after the answer stamp it: `stampTaskForNode({taskId, nodeId:'grimm', pipelineDir:<repo>, carryModel:'claude-sonnet-5-5'})` from agent-manager src/node-stamp-task.js (sourced env), then re-read pinnedWorker, carryModel and premiumPriority. A node draft that stops loses its worktree (the package carries no diff), so the answer must tell the redraft exactly what to keep and what to drop; answer with the split that principles P-11 and P-14 already settle instead of waiting for the hourly overseer pass.

## Automated
(none yet)
