# Failure reading: traps (each cost a retry)

## Reading the record
- Never read the last history entries to explain a FIRST build: take the entries between the first draft start and the first stop (2026-12-17: the "reasons" read overnight were tails of later attempts).
- Check the filed text before blaming the lane: items have been filed with only their header lines. Read `rawText` against the checklist block.
- Worklogs store shortened messages ("[+N more chars]"): a parse of a cut copy is an artifact; judge from the record's history and say so.
- A gate's group name is not its cause: read the stored reply (`draftAttempts[].plan.text`, `plan.thin`) and the model in `model-stats.db` (table model_calls) before touching the gate.
- A `prerequisite-stop` on an item listing callers in several repos is a misfiled umbrella: grep the Feature Forge checklists for the caller items first; they often exist. Do not retire the umbrella until merged work replaces it (needs the owner's word if the owner put it on the critical list).
- A false stale-premise block ("cites line N of the wrong file") comes back after a requeue with corrected facts: the checker ignores the feedback.
- `Plan pass degenerate: truncated`: answer "keep the plan compact", exact files, then the test command.
- A criterion that needs a tool the sandbox lacks is DROPPED from the draft ("dropped N plan-derived acceptance criterion(s)"): run it yourself before calling the feature done.
- The same read repeated many times in a draft trajectory (`<pipelineDir>/instances/trajectories/<task>/`) means the model does not trust the results (a gateway rendering fault once), not a weak model.
- Records have one folder per state and lane folders under drafting/; follow the most advanced copy, not the first match. Two reviewers can leave an approved copy in done/ and a blocked one in blocked/: the done copy is real.
- A blank reply or a lost draft after a restart is the restart, not the model: check the restart time first.

## Answering and requeueing
- Never tell a hub piece to create a file that is not on its `Files:` line; point at an existing test file or give a new `Files:` line. Keep the file names the plan and criteria already use.
- The plan-target guard refuses a file the task must CREATE: say which is a new create target and which existing file is edited.
- A lane that decomposes one item instead of building it: requeue with exact exports, call site and "Do NOT decompose", quickly, or the redraft starts without the facts.
- A requeue that repeats the same failure can be refused ("same underlying problem as an earlier attempt").
- A lane sees only its own repo: evidence a fix needs is written into the task text. Never tell a lane to read the queue.
- Acceptance lines state outcomes; the words fail/fails read as a failed check. Name every ALL_CAPS or new identifier the diff will add (ungrounded-name gate).

## Proving a cause
- Run the same tests on a clean copy of the base before calling a failure the change's. Without a worktree: `git -C <repo> archive origin/<base> <dirs>` into a scratch folder, then run.
- A fix written from one record is checked against every record of its cause.
- A recommendation that rests on a guess says so. A failing test that also fails on the base commit is not the change's; say so.
- Count the same window the same way; check every number in a filed text against the data. De-duplicate projects by repoRoot (agent-manager is listed twice).
- Cross-repo: the checker and review look inside one repo. For every command line, route or file format a merge changed, find the callers in other repos and compare the exact form.
- A blocker claim from a brief or a peer goes stale: re-read it, and check claims of a sub-agent against the record.

## Challenge checklist (answer before you are asked)
Is the cause proven by records I read, or a guess? Which line proves it? What would show it is wrong? Does the fix change the cause or only the label? Can the lane that builds it see the evidence? Are the numbers for the same window?
- 2026-12-29 (session 73162fd0): never name a file to create and a "do not touch" file in the same sentence or line of a correction: extractForbiddenPaths (agent-manager src/adhoc-diff-sanity.js) forbids every path on it, and the right draft is refused until its retries are gone. Run that function on the wording first (it must return an empty list), and move the test-file name in the acceptance criteria too.
