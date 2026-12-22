---
name: first-pass-success
description: Raise the share of agent-manager tasks that pass on their FIRST build - measure why first attempts fail, group by source cause, file and carry one fix per cause in order of count, then measure again. Use when the owner says "first pass success", "first time success rate", "why do builds fail the first time", "too many reds", "improve the green rate".
parents: [Developer, Operator]
---

# First-pass success

## Purpose
Owner, 2026-12-13: "investigate improving first pass success rates ... investigate what's causing fails on the first build pass ... identifying the source problems then filing and carrying the fixes. Do as much as you can to solve the problems without asking me ... solve the issues in sequence." Fix where the defect enters; no throttles or caps (principles skill, fix-at-source).

## Steps
The reading method is `failure-reading`; this page is the loop over MANY first builds. File fixes for the lanes (no hand carry unless the owner says so); never requeue or answer a task instance just to make it pass. Each fix ships with the step that re-admits what the fault stranded.

1. **Read the report** (Workers tab first-pass card; `yield-report.txt` / `.json` in the pipeline-ops state folder; Failures tab). The rate is "passed AND kept merged" (since 12-19; do not compare older numbers). [automated by: yield-loop FF-1 (merged)]
2. **Group failed first builds by deterministic stop facts** (gate, stop message, partial diff, review verdict; a model only to restate a review's missed requirement), largest group first. Do not tune keys or a closed answer list (owner 2026-12-15). [automated by: yield-loop FF-11 (src/yield-groups.js, merged)]
3. **Find the mechanism of the largest group** with `failure-reading`; a group name or label is not the cause. [stays manual: judgement]
4. **Replay the change over every record of the group AND the passes**, then file it (friction-report; premium when it blocks) with count, ids and replay result, or write "no fix found". [automated by: bin/yield-replay.js (merged); filing: yield-loop FF-3, FF-4 (not built)]
5. **Register the merged fix** (`bin/yield-fix.js add --merged <time from git log>`; `match` words must say the condition the fix acts on) and check the group shrinks the next week; REOPEN-NEEDED means it did not. [automated by: yield-loop FF-11 weekly measure (merged); registering stays manual]

## Scripts
None here. Tools, state files and traps of the yield loop: `references/yield-loop.md`.

## Learned
- 2026-12-13 (owner): "fix the underlying pipeline issues rather than working on resolving the tasks themselves."
- 2026-12-15 (owner): every cycle ends in a filed fix or a written "no fix found", never in a prompt tweak.
- 2026-12-19: check that a merged worker actually runs (beat and state file); read what a cause holds before quoting a rate.
- 2026-12-21 (session 94ddf622): method moved to failure-reading; full earlier log: `archive/2026-12-21/`.

## Automated
- 2026-12-14: steps 1 and 5 use the first-pass report (yield-loop FF-1) in place of hand queries of the failure files.
