---
name: first-pass-success
description: Raise the share of agent-manager tasks that pass on their FIRST build - measure why first attempts fail, group by source cause, file and carry one fix per cause in order of count, then measure again. Use when the owner says "first pass success", "first time success rate", "why do builds fail the first time", "too many reds", "improve the green rate".
parents: [Developer, Operator]
---

# First-pass success

## Purpose
Owner, 2026-12-13: "investigate improving first pass success rates ... investigate what's causing fails on the first build pass ... identifying the source problems then filing and carrying the fixes. Do as much as you can to solve the problems without asking me ... solve the issues in sequence." Fix where the defect enters; no throttles or caps (principles skill, fix-at-source).

## Steps
Rules for every step (owner 2026-12-13): follow the ghost in the machine protocol (feature-manager skill, "Ghost in the machine protocol"). Fix the pipeline mechanism, not the failing task: no hand carry, requeue or answer of a task instance to make it pass. A carry here is of the mechanism fix only, and each fix ships with the step that re-admits what the bug stranded. Count every hand step and name its class.

1. Read the data: the first-pass report (worker card in the dashboard's Workers tab; `yield-report.txt` and `yield-report.json` in the pipeline-ops state folder), and the Failures tab for how failures were resolved. Print compact summaries only. [automated by: feature-forge yield-loop FF-1 (merged 2026-12-13)]
2. Search for work already done or filed before filing (CLAUDE.md 1a). Known related entries: missing-trigger-sweep-..., weak-tests-from-drafting-lanes-..., node-lanes-draft-with-grounding-..., a-task-that-stalls-a-second-time-..., feature-forge readiness checks (checks a piece before it files it, FF-1). [stays manual: judgement of overlap]
3. Take the report's causes in order of count, first attempts only, with task ids as evidence. A count groups by the gate that stopped the task, not by why: the cause is still to be found. [automated by: feature-forge yield-loop FF-2 (merged, in dry-run; not yet confirmed working)]
4. For each cause in rank order: find why in the raw records, file one fix (friction-report skill; premium when it blocks), carry it (act-as-local-agent / feature-manager rules; only the merge loop merges). [automated by: feature-forge yield-loop FF-3, FF-4 (not built)]
5. Measure the first-pass rate again with the same report; report per cause. [automated by: feature-forge yield-loop FF-3 (not built)]

## Scripts
(none yet; move any analysis script used twice into `scripts/`)

## Learned
- 2026-12-13: ff-entry-update step 4a records that 13 of 19 reds on 2026-12-10 came from piece text: prose-only prerequisites, missing cross-repo facts, unresolved outside facts, wrong file names, criteria contradicting owner decisions.
- 2026-12-13: owner: "fix the underlying pipeline issues rather than working on resolving the tasks themselves."
- 2026-12-13: before changing a gate, replay it over every record it has stopped (the external-state gate: 5 of 5 were false positives, not only the reported one). A replay over all queues takes over 2 minutes: run it in the background.
- 2026-12-13: mutation loops and the local-draft suite take longer than a foreground timeout; run them in the background with `python3 -u`, and restore files in a `finally` (a killed loop left a mutant in place).
- 2026-12-13: a reviewed carry that does not merge: read `~/.local/state/pipeline-ops/checker-ledger.jsonl` for its branch. "no trial-merge facts in the pack" loops forever (pipeline-ops HUB0179-02); merge_ready.sh --check-only, then merge, per the owner's standing rule.
- 2026-12-13: a carry can pass review 2/3 and still not merge: a change to local-draft.js gets a checker "hold" because its touched tests time out (hub adhoc-local-draft-test-js-takes-7-minutes), and a review with 1/3 real votes is later recorded needs-work. Check `queue/branch-verdicts.json` for the head sha, not only the review result.
- 2026-12-13 (session 42bb24e0): a pipeline-ops worker ships as two changes: the worker in agent-manager-pipeline-ops, then its Workers card in agent-manager (python/dashboard/routes/pipeline_ops_workers.py WORKERS + pipeline-ops-workers-panel.js). Its registration is a watchdogScripts line in agent-manager plugins.json, which is gitignored live config: add it after the worker merges; no diff can carry it.
- 2026-12-13 (session 42bb24e0): build a carry in a background agent with its own worktree under the carry folder, then re-run its tests and read its write paths yourself before carry.sh.
- 2026-12-13 (session 42bb24e0): owner: no A/B test of the first-tier model; it does the work, escalate on failure, investigate why. Designs and task text name the tier, never the model (principle P-22).
- 2026-12-13 (session 42bb24e0): before carry.sh on a new module, put these in the spec or review refuses one at a time: P-2 (why this language), every new setting name the diff introduces (ungrounded-field gate; fix filed agent-manager ...-1797222645902), and a source for every limit or size number (P-9: remove invented caps).
- 2026-12-13 (session 42bb24e0): when a first live model run 'fails', replay its real answer against the check before blaming the model: 4 of 4 yield quote failures were the check (label, list dash/backticks, one sentence of a long line). A long-running drain keeps the old code after a merge; take its flock before editing worker state.
- 2026-12-13 (session 42bb24e0): waiting for a process to exit with 'until ! pgrep -f <text>' never ends, because the loop's own shell carries the text and matches. Write the pattern as '[b]in/yield-report.js --drain'.
- 2026-12-14 (session 42bb24e0): a passing check is not a right answer; read the answers against their quotes. Quote check fixed (45 of 46 quotes real), but review-rejection answers were often wrong because the closed list had no answer for 'the draft did not do what was asked' or 'needs an owner decision'. A tier that fails on ONE bad record almost never finishes a cause with 121 records: design per-record fallback before batch size grows.
- 2026-12-14: a carry answers a principle in the spec's "principles" list ([{id, answer}]), not in the plan text; citing 'P-4' in the plan still refuses.
- 2026-12-14: reminder point fix MERGED 4d2f388 (learns only from full-context compactions; idle = 50 min or more after the last reply; points file compact-points-v2.json). The idle wake-up hook was NOT built: asyncRewake exit 2 does wake an idle session per docs, but idleCompaction:false is simpler and testable. One skills test fails on main: a 'roles' folder without SKILL.md.

## Automated
- 2026-12-14: steps 1 and 5 use the first-pass report (yield-loop FF-1) in place of hand queries of the failure files.
- 2026-12-14 (session 42bb24e0): yield loop state at 10:41Z: replies save to yield-progress.jsonl (resume after a cancel not yet seen); arbiter class audit made 8 of ~121 replies in 30 minutes. First replies often wrong because the prompt names the answers but defines none and does not ask for the line that shows why the build stopped: give every closed-list answer a definition BEFORE a long live run, since a prompt change discards saved replies. After merging worker code, restart the drain from its card (Turn off, wait for it to exit, Turn on): it keeps the code it started with.
- 2026-12-14 (session 42bb24e0), corrects the restart note above: Turn off/Turn on and a plain SIGTERM do NOT stop a drain in the middle of a cause (it finishes the whole tick, hours). After SIGTERM, end its current gpu-arbiter lease child (ps --ppid <drain pid>, kill that pid): the call returns as taken back, the tick ends, the drain exits, and the trigger starts a new one with the new code.
- 2026-12-14 (session 42bb24e0): before judging the yield model, check what evidence it is given: 95 of 99 review-reject stops record only the vote count (no reviewer reasons in the record lines), history before the counted first build is included (node drafts write no draft-started, so a later attempt is counted as first), and the quote check rejects a real line whose label the model half-copied ('blocked] ...'). Compare answers with the record, not only with their quotes.
- 2026-12-14 (session 42bb24e0): evidence faults above fixed (pipeline-ops 19821781). Before fixing a 'missing data' fault, date the bad records: the bare vote counts all predated agent-manager 90b0dfabe, so the writer needed no change. A queued arbiter lease helper ignores SIGTERM (it is blocked in acquire): end it with SIGKILL.
- 2026-12-14 (session 42bb24e0): a slow yield run is usually waiting, not answering: each reply is 3-4 s of GPU, and one timed-out wait used to end the whole tick. GPU lease events (waitedMs, not-granted reason) are in the core repo's instances/pipeline-history.log ('gpu-lease' lines); read its tail, do not glob across repos (slow under disk pressure). A retry loop in a drain must check the off file, the pipeline-stopped/paused markers and SIGTERM itself, because the drain only looks at them between ticks.
- 2026-12-14 (session 42bb24e0): a yield tick reads every project's queue records from disk, once per use (report, the no-reason filter, the chosen cause); under disk pressure that alone ran over 20 minutes before any GPU request. Count the full loads a change adds; load once per tick.
