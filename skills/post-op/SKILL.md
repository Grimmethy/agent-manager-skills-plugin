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
3. Measure: first, does what it built run today (its log and newest output since the last merge; callers of anything it changed, in any repo)? Then tries per piece; passed first time or not; each failure with its cause class (model, task text, bad split, missing access, pipeline fault, waiting on other work); total elapsed against time actually working; every time a person or a terminal had to step in; tokens by model where known (say unknown, never guess). Check each named deliverable against a commit, and the feature's own promised number against what was recorded since the merge. [automated by: same entry, post-op record item]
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
- What the owner said and when: the session transcript (large: match lines in Python, print short snippets).

## Carried over from the first-failure work (first-pass-success)
The first-failure solver looks at one failure (or a group with the same stop) once the task is through; the post-op looks at the whole feature. A post-op reads the solver's results for its pieces and does not redo them.
- Explain a FIRST attempt only from the entries between its first draft start and its first stop; later history belongs to later attempts and misleads.
- Read the records, not the label: one label has hidden three or four different mechanisms.
- Before proposing a fix, check it is not already fixed (date the failures against merges) or already filed.
- Test a proposed rule over the failures AND the pieces that passed; a rule that flags both equally is not a fix.
- A finding built from a model's own words or labels is a lead, not a cause; confirm it in the record.
- Register every fix and read its number again later; too few new builds means "not enough to judge".
- End each cause with a filed fix or a written "no fix found", never with a prompt tweak tuned by eye.
- Check that anything built actually runs (a merged worker nobody launches does nothing).

## Scripts
None yet. A query used in two post-ops moves into scripts/.

## Learned
- 2026-12-21 (session 94ddf622): written at the owner's request; first run follows.
- 2026-12-21 (session 94ddf622, first run, sweeps stage 1): the worst wait was after the merge (next stage unfiled on a critical entry, nothing on screen), so look past the finished piece. A lane's failure can be the task text (one item, two repos): read the item before blaming the model.
- 2026-12-21: compare cache reads per gateway, not per model: one gateway read none while the others read most.
- 2026-12-21: not in the records: why a queue record appeared 31 minutes after filing, who ticked an item, the tokens of a hand carry. Say unknown.
- 2026-12-21: a session that did the work and then writes its post-op judges its own task text; say so at the top.
- 2026-12-21 (owner, after the first run): prefer a specific trigger per sweep, owned by the role it suits, over a minimum gap between runs; a gap is a number to tune, a trigger removes the need. Ask about triggers and owners in every post-op.
- 2026-12-21: before saying a mechanism is missing or an item is held, check the merged code and its state files: a page badge and a remembered design were both stale (the solver already learns from closed cases; the held item was merged).
- 2026-12-21 (second run, grill hold trigger): "all items ticked" is not "works". First look at what the feature runs today: its log, the newest row it wrote, against the merge time. The last merge had stopped the live worker for 27 hours with exit 0.
- 2026-12-21: the checker and review look inside one repo. For every command line, route or file format a merge changed, find the callers in other repos and compare the exact form.
- 2026-12-21: read the worklog's finalMessage for questions a lane asked and where the answer went; an answer written on one piece does not reach its siblings. Look for "supersedes" in item titles.
- 2026-12-21: in records: stage history in `<repo>-pipeline/queue/done/<id>.json`, the lane's own words in `queue/worklogs/<id>.json`, sweep output in `~/.local/state/pipeline-ops/<name>-drain.log`. Match records by the full trailing number: short globs such as `ff-1-1c*` hit other features.
