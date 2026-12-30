---
name: post-op
description: Investigate the whole process a finished feature (or finished piece) went through, from the dev manager's view (how the developer work got done) and the CEO's view (whether the whole operation moved), and file what should change. Use when a feature finishes, or the owner says "post-op", "post mortem", "retrospective", "what did that one teach us".
parents: [CEO, dev-manager]
---
# Post-op

## Purpose
Owner, 2026-12-21: "we should have a post-op for every feature where we investigate the entire process holistically from the perspective of both the dev manager and the CEO." and "Make sure we have a skill for it and that the skill is properly maintained and updated." The aim is a smoother, cheaper, higher first-try pipeline. It is triggered by a feature finishing, never by a timer or a usage reset. Investigation only: nothing is built or carried by hand; fixes are filed for the lanes.

## Steps
1. Pick the subject: the feature (entry) or piece that just finished. Note its items, task ids, carry ids, merge commits. Then read the checklist for what comes after: is the next item filed, and if not since when (a feature that stopped is the finding). [automated by: questions-and-work-go-up-a-chain-role-dev-manager-ceo-owner-with-a-talk-to-me-toggle-per-chat (post-op trigger item)]
2. Build the timeline from records, not memory: each task record's history (queue folders), worklogs, checker/verifier/merger ledgers, overseer and Feature Forge manager ledgers, gateway spend ledger. For every step: when it started, how long it waited, who or what moved it (sources: Where the records are). [automated by: same entry, post-op record item]
- Before measuring, flag a feature whose items are all built by hand: `python3 -I skills/post-op/scripts/hand_built_flag.py <feature-folder>` with config from FEEDER_ENV (default ~/.config/feature-manager/feeder.env). If the headline says 'HAND-BUILT', put that at the top of the report, list the measures that do not apply (tries per piece, tokens, pipeline history), record each EXCLUDED line under a 'Not measured' section, and file one friction item naming the hand build and its task ids.
3. Measure: first, does what it built run today (its log and newest output since the last merge; callers of anything it changed, in any repo; an importer for every new module; a count of what it should have produced since the merge: answers, rows, stars)? Then tries per piece; passed first time or not; each failure with its cause class (model, task text, bad split, missing access, pipeline fault, waiting on other work); total elapsed against time actually working; every time a person or a terminal had to step in; tokens by model where known (say unknown, never guess). Check each named deliverable against a commit, and the feature's own promised number against what was recorded since the merge. [automated by: same entry, post-op record item]
4. Dev manager view: would a developer step have caught it? Was the item sized right for a Haiku lane? Did the task text carry the facts? What should the developer roles, their pages or the split rules do differently? [stays manual: judgement of the role]
5. CEO view: which waits were longest and why; which stage stalled silently; what waste (repeat work, duplicate builds, retries with nothing changed); was priority right; what should the system do by itself next time. [stays manual: judgement of the role]
5a. Triggers and owners (owner 2026-12-21): for every step or sweep the feature touched, name the event that woke it and the role that owns it (dev manager for developer work, CEO for the whole operation). Flag a step woken by a broad change (a whole folder) or by a clock instead of the specific event, a step with no owning role, and anything that had to happen and did not with no event to say so. [stays manual: judgement, until each sweep declares its trigger and owner]
6. Check earlier post-ops' fixes: did each number move? (a fix with too few new builds is "not enough to judge yet"). [stays manual until the record carries fix numbers: same entry]
7. File what should change: search first (friction-report skill), one task per fix, premium when it wastes work again and again; put `blocks` (the feature slug or task id) on each entry that holds something up, or the fix queues below every feature; update an existing entry rather than open a new one. No hand carries. [automated by: friction-report entry]
8. Write the post-op to {WORK}/post-ops/<date>-<subject>.md: the timeline, the measures, both views, what was filed, what to read again and when. Tell the owner in plain words: what took the time, the two or three changes that matter most. [stays manual: the report]
9. Keep this skill current: add what the run taught under Learned (a step that could not be done from the records is a lesson and a fix to file), change the step when the method changes, save with skill_commit.py. [stays manual: the role that ran it]

## Where the records are
- Item stamps and earlier states: `{REPOS}/feature-forge/features/<slug>/checklist.md` and `.history/` (local time in the file names); order of filing: `features/order.json`; manager decisions: `features/.manager-ledger.jsonl`.
- Task history (stages, reasons): `{REPOS}/<repo>-pipeline/queue/done/` and `done/_archived_no_action/` (times are UTC).
- Lane, model and wall time per try: `<repo>-pipeline/instances/pipeline-history.log`; turns: `instances/tool-loop-audit.log`.
- Tokens and cache use per call: `~/.local/state/cloud-providers/gw*/spend-ledger.jsonl` (match on `taskId`; terminals and local models are not in it).
- Overseer: `~/.local/state/pipeline-ops/overseer-drain.log` (no times), `overseer-carry-lanes.json` (pin times), `overseer-reorder.jsonl`.
- Cost of each sweep run: `~/.local/state/pipeline-ops/*-wakes.jsonl` (`cpuSeconds`, `bytesRead`).
- Requeue and archive calls: `~/.local/state/agent-manager/logs/dashboard.log`; the critical list: `GET {DASHBOARD}/api/critical`.
- First-try and stall ledgers: `~/.local/state/pipeline-ops/task-entry-ledger.jsonl` (one row per task entering, `firstTry`, `firstTryAt` = build end) and `stall-ledger.jsonl` (one row per stall, `closedAt` empty = open; source `dead-end register` rows are open dead ends, not live stalls).
- Project labels and repo paths: `{REPOS}/agent-manager/projects.json` (label to `repoRoot` and `pipelineDir`; the pipeline's queue is `pipelineDir/queue`, see the agent-manager note in Learned).
- What the owner said and when: the session transcript (large: match lines in Python, print short snippets).

## Failures inside the feature
Read each failed piece with `failure-reading` (first attempt only from its own entries, records not labels, already fixed or filed, replay, what a developer changes). The first-failure solver (first-pass-success) looks at one failure or one group; the post-op looks at the whole feature: read its results for the pieces and do not redo them.

## Scripts
- `python3 -I scripts/task_timeline.py <trailing number> ...` - compact stage history of each task record (step 2).

A query used in two post-ops moves into scripts/.

## Learned
- 2026-12-21 (session 94ddf622): written at the owner's request; first run follows.
- 2026-12-21 (session 94ddf622, first run, sweeps stage 1): the worst wait was after the merge (next stage unfiled on a critical entry, nothing on screen), so look past the finished piece. A lane's failure can be the task text (one item, two repos): read the item before blaming the model.
- 2026-12-21: compare cache reads per gateway, not per model: one gateway read none while the others read most.
- 2026-12-21: not in the records: why a queue record appeared 31 minutes after filing, who ticked an item, the tokens of a hand carry. Say unknown.
- 2026-12-21: a session that did the work and then writes its post-op judges its own task text; say so at the top.
- 2026-12-21 (owner, after the first run): prefer a specific trigger per sweep, owned by the role it suits, over a minimum gap between runs; a gap is a number to tune, a trigger removes the need. Ask about triggers and owners in every post-op.
- 2026-12-21 (second run, grill hold trigger): "all items ticked" is not "works". First look at what the feature runs today: its log, the newest row it wrote, against the merge time. The last merge had stopped the live worker for 27 hours with exit 0.
- 2026-12-21: read the worklog's finalMessage for questions a lane asked and where the answer went; an answer written on one piece does not reach its siblings. Look for "supersedes" in item titles.
- 2026-12-21: in records: stage history in `<repo>-pipeline/queue/done/<id>.json`, the lane's own words in `queue/worklogs/<id>.json`, sweep output in `~/.local/state/pipeline-ops/<name>-drain.log`. Match records by the full trailing number: short globs such as `ff-1-1c*` hit other features.
- 2026-12-21: the method lessons from earlier runs (check merged code before saying something is missing; find callers in other repos) moved to failure-reading.
- 2026-12-22 (session post-op, first-try measuring): a feature whose items are all `superseded: Built by hand carry` has numbers that describe the pipeline, not its own build. Flag it first (see step 2) — the HAND-BUILT headline goes at the top, measures that do not apply are listed, and friction is filed for the hand build itself.
- 2026-12-22 (third run, prior art in Feature Forge): every item was ticked, yet one module had no importer and the headline output (adopt-or-build answers) was zero after 16 days, because the step that feeds it runs after the step that reads it. Count the output and check the order the two really run in; read later owner decisions on the same subject before calling it a defect.
- 2026-12-22: when one failure reason repeats inside a feature, count it across all queues and split before/after the merge of its fix: the fix may miss a path (P-2 line: skipped plans).
- 2026-12-22: a history line such as 'cause is fixed, the next attempt runs on <model>' is a plan, not a fact: check which model drafted next.
- 2026-12-22: agent-manager's queue is `{REPOS}/agent-manager/queue`, not under `*-pipeline`; a count over `*-pipeline` alone misses it.
- 2026-12-22 (session post-op, first-try measuring run): a feature whose items are all `superseded: Built by hand carry` has numbers that describe the pipeline, not its own build. Flag it first (see step 2), and list which measures do not apply. Friction filed as its own task (agent-manager-skills-plugin).
- 2026-12-22: the card's first-try rate counts by `firstTryAt` (build end) in `src/investigate/card.js`; the report's counting was not verified in that run, so check the date field of the report module before saying the two match.
- 2026-12-22 (stall investigation): read the field the code writes before concluding. `deadend-register.json` has no `open` key; the open cases are `counts.distinctCases` (2,995) and `rows`. A check against the wrong key said 'zero open, rows never close' and was wrong. The stall ledger's 2,995 open rows do match the register's open cases.
- 2026-12-22: the register's 2,995 open cases are mostly not failures in progress: 413 needs-work branches are gone from origin (counts.needsWorkBranchesGoneFromOrigin), and 463 cases got their `since` today, 412 of them needs-work branches in agent-manager-trial-pool and pipeline-ops-apply. Check a count's `since` range and `lastActionAt` range before reading it as a backlog.
- 2026-12-22 (why hand-built): the feature manager filed each item as a pipeline task (manager.jsonl FILE-NEXT, records created with detail 'manual'). A human then archived each pending task from the dashboard and merged a carry in its place (history 'abandoned: archived by a human from pending/ ... replaced by merged carry'). The hand carry is recorded only as those history lines and the checklist's 'superseded' marks. Read the done/_archived_no_action history for the reason, not the checklist. Open question for the next run: what the owner decided at the archive, and whether the pending task was stuck or simply not picked up. Facts found: the FF-1 and FF-3 records were humanQueued true, source manual, domain adhoc; no lane ever claimed them (no worklog, no pipeline-history line); each was archived about an hour after creation by a human from pending/. Why no lane claimed them is not in the records.
- 2026-12-22: a stall row reopens when its case comes back (`closed` list in the register holds 68 closed cases). The stall ledger's top keys have 24 rows each: count opens per key before calling the backlog 'stale'.

- 2026-12-22 (fourth run, trash handling): for every worker or trigger the feature added, check it is in the plugin's watchdogScripts (plugins.json) and has a beat or log; a docs/ schedule entry runs nothing. For every command it added, look for its output (a manifest, a ledger) and for the instruction that tells anyone to use it.
- 2026-12-22: open the live state files and read their rows: a readiness count can come from a test or mutant run (temp paths, a fixed timestamp, mtime seconds before the checker verdict).
- 2026-12-22: before switching anything on, read what its live mode would touch with the default settings.
- 2026-12-22: 'dropped ... acceptance criterion(s) that need a JS toolchain' in a history means the lane could not run its proof: check the repo's node_modules resolves (`git ls-files -s node_modules`, `test -e node_modules`).

## Automated
(none yet)
- 2026-12-22 (lessons from the night, check them in every post-op): could the lane actually RUN what it had to prove (command time limit, missing tool, missing second repo)? Did a piece's split drop a requirement? Did priority do what it says (is a critical or blocking item really ahead in the dispatch queue, or only listed)? Did the next item get filed? Did a decision the owner had to make ever reach them (adopt-or-build questions never did)? Is what the feature built called by anything and still running? How many upgrade drafts ran for it, and did an upgrade redo work a hand carry or another lane was already doing?
- 2026-12-22 (owner: 'Yes, I absolutely make it premium'): when a post-op finds a fault that has now happened before (a second or later case), search for the existing task, add the sighting and make it premium in the same run; do not leave it non-premium and ask.
