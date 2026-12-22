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

- 2026-12-22: 'split refused' was the largest Haiku first-build ending (47 of 183), and 44 came from the PRELIMINARY size check, not from the lane: its prompt never said pieces must cover the request and dropped `covers`, so split-covers never fired on model splits. Fixed in agent-manager-hub-tasks 4c9426e (yield-fix split-told-coverage). Replay a prompt change by rebuilding the prompt from stored records, asking the same model old vs new and judging both with buildVerdictPrompt (cloud gateways from lanes.json, ~1 h for 26 records). A lane-population table: filter firstBuilds rows by lane worker-cloud*; loading all queues takes many minutes under IO load, so read wanted ids by filename afterwards.
- 2026-12-22 (second run): when a follow-up or check pass exists, count its history line in the population first. The 12-16 extra check pass ran in 0 of 269 Haiku first builds because it was gated on capped runs.
- 2026-12-22 (session 'First Failure Solver', Haiku dry run): the already-fixed check goes BEFORE choosing a group, not after reading it. The largest group ('missing Principles section', 22 builds) already had a known-fixed entry (agent-manager af500333f, 12-20) and a registered fix (`plan-reply-no-tools`, 12-21 19:11 -07:00). Before investigating, check yield-fixes.json, the known-fixed registry (agent-manager src/known-fixed-failures.js) and yield-investigate.json / yield-closed.json for the ids; investigate only ids that no merge and no closed verdict covers.
- 2026-12-22: the adhoc ids end in a creation time in milliseconds (`...-1797624104106`). That is filing time, not failure time, and the yield ledger does not index adhoc ids. Use the id time only as a lead. Convert with UTC: the report stamps are Z, git and the registry are -07:00 (one wrong conversion this run).
- 2026-12-22 (same session, second target): the unprocessed 'review call failed N times in a row' group (19 Haiku builds, no registered fix; the only match is the classifier in agent-manager src/lib/failure-reader.js) has NO record in queue/blocked, done, needs-clarification, coordinating or adhoc of the six likeliest repos. A broad find is refused by the search guard. Next time: take the record path from the yield state or the drain log first, or ask; do not guess repos.
- 2026-12-22 (record lookup, solved): a task's record sits in its PROJECT's pipeline dir (agent-manager `projects.json`, 120 entries, field `pipelineDir`), not necessarily the repo root: e.g. `{REPOS}/<project>-pipeline/queue/<stage>/<id>.json`, and a record moves folders (done, blocked, pending). Look up the folder by walking each registered pipelineDir's queue folders with a bounded readdir. The WikiLinks index did not return projects.json for 'record location'; it did return `queue-owner.js` and `config.js` (`AGENT_MANAGER_PIPELINE_DIR`). Filed as context friction in the report.
- 2026-12-22: first attempt of the hung-test record (blocked 09:07 -07:00 today): review calls on reviewProvider 'local' returned 'Ollama HTTP 404 ... URL not found' five times in a row, then blocked 'review call failed 5 times'. Earlier local votes in the same record do return REJECT. A 404 from the review endpoint is a pipeline fault candidate, not a model verdict. Do not call Ollama to test it (CLAUDE.md); check the review route's URL in the code.
- 2026-12-22 (the 404 solved): 'review call failed ... Ollama HTTP 404' was script lanes (worker-tuner, worker-uiconf; LOCAL_MODEL=script) taking reviews because AGENT_MANAGER_LANE_DOES_REVIEW=true is global; their OLLAMA_URL is the GPU broker (HTML 404) or the dashboard (JSON 404). The body of an HTTP error names the server that answered: compare it with a plain GET of each lane's URL. One stop label held three causes (404, EHOSTUNREACH to the GPU VM, a lock timeout): tally the reason text over the whole group before reading one record deeply.
- 2026-12-22: it was ALREADY FILED (pending since 12-19, premium, four draft attempts, not built). Search the queue file names by symptom words (404, reviewer, script lanes, unreachable) BEFORE investigating a group; yield state and fix registries do not list open tasks. A filed, unbuilt fix is the real finding: read its draftAttempts to see why it is stuck.
- 2026-12-22: two fixes on the Principles path were merged with commit subjects 'Carried by hand' (agent-manager 5fbe5d8a4, af500333f). Step 7 says no hand carry without the owner's words: report that to the owner before counting them as the loop's fixes.
## Automated
- 2026-12-14: steps 1 and 5 use the first-pass report (yield-loop FF-1) in place of hand queries of the failure files.
- 2026-12-22 (owner-run cycle, lessons to apply): (1) do not carry the fix; file it premium with the mechanism, the files and the replay numbers so a lane builds it (owner: stop carrying; carry only on his words). (2) Count from the records before stating a number; say what the count covers ('35 of 183' could not be reproduced by the next agent, which found 49 first builds). (3) A command cut off at the draft time limit appears as 'spawnSync /usr/bin/bwrap ETIMEDOUT' with timedOut false: searching for RC=124 misses it (4 of 149 commands on 12-21). (4) Separate Haiku from local lanes and split before and after the 12-21 queue fix. (5) Write findings to a file as you go: a run can be cut off by the usage limit. (6) A split on Haiku lanes skips the size check once the filed change lands; check before measuring split refusals.

