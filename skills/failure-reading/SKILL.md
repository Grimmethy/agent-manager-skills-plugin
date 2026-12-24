---
name: failure-reading
description: The shared method for investigating a failed, stalled or blocked task before anything is retried or filed - read the record, explain the first attempt only from its own entries, name the cause class, check it is not already fixed or filed, replay a proposed rule over failures and passes, and pick what a developer changes. Use when a task failed, parked, looped or sits blocked, or the owner says "why did it fail", "investigate the failure", "why is it stuck", "developer case". Used by the developer, dev manager, post-op and first-pass-success.
parents: [developer, dev-manager]
---

# Failure reading

## Purpose
Owner, 2026-12-12: "investigate the cause of the block and attempt to fix it before trying it through the pipeline again" (said 12-13 for the unattended run); 2026-12-21: agreed plan that the method lives in one skill. It is the developer role's page for investigating failures. Design owner decision 2026-12-21: failed work goes to a developer first (Haiku, then Sonnet, then Opus developer, then dev manager, then CEO); developer cases take free lanes before new drafts.

## Steps
1. **Read the record before anything else**: history, `blockedReason` or `needsClarification`, `draftAttempts`, the worklog, the checker and verifier ledger rows for its branch, raw logs. Read records, not labels: one label has hidden three or four mechanisms. [automated by: pipeline-ops src/investigate/ (Feature Forge entry "One failure-investigation module", FF-1..FF-13)]
2. **Say which attempt you explain.** A FIRST attempt is only the entries from its first draft start to its first stop. Later history belongs to later attempts and misleads. [automated by: same module]
3. **Name the cause class**: model; task text; bad split; missing access (another repo, a tool, a file); pipeline fault; waiting on other work. Unknown is allowed; say unknown, do not guess. [stays manual: judgement of the record]
4. **Check it is not already fixed or filed**: date the failures against the merges; search Feature Forge, the open queues and merged or in-flight work (`file_friction.py --check`). A file being touched is not a fix; the merge must name the cause. [automated by: yield entry FF-23 and FF-25 (merged); the Feature Forge search part stays with friction-report]
5. **Replay a proposed rule** over the stored failures AND the builds that passed, on real records, before it is filed or carried. A rule that flags both about equally is not a fix or a gate. [automated by: pipeline-ops bin/yield-replay.js for first builds; other stops: stays manual]
6. **A model's explanation, a lane's summary or a label is a lead, not a cause.** Quote the record line that proves it, and say what would show it wrong. [stays manual: judgement]
7. **Change something, then retry once. Never rerun unchanged.** Pick from the table below. The fix goes first and takes priority over the task it unblocks (premium; `blocks` set at filing; watch list). A fault that repeats is premium and fixed at once. Fix the class, not the stuck item, and ship the step that re-admits what the fault stranded. No hand carrying: lanes build; carry only on the owner's explicit words (feature-manager `references/hand-carry.md`). [automated by: the-overseer-orders-the-dispatch-queue entry FF-6 (a `blocks` link takes dispatch first); the choice stays manual: judgement]
   A fix that only gives the model another try (extra pass, ask-back, retry) is a stopgap, never the answer: name and file what made the first answer fail (owner 2026-12-23; first-pass-success step 6).
8. **End with a filed fix or a written "no fix found"**, never a prompt tweak tuned by eye. Register the fix and read its number again later; too few new builds is "not enough to judge yet". [automated by: pipeline-ops bin/yield-fix.js (weekly measure); registering is the role's step]

## What a developer changes
| What the record shows | Change |
|---|---|
| Depends on work that is not built, or the prerequisite exists but the lane could not find it | link to the unbuilt work (dependsOn / item `deps:`); if it is merged, answer with its file and export |
| Bad split: deliverable in no piece, gates refuse the split, split of an item that said do not decompose | rewrite or re-cut the split (one repo per item; size before filing, skill plan-split-patterns) |
| Task text wrong or thin (only the item header, wrong `Files:`, false premise) | requeue with corrected facts; give a new `Files:` line with real paths |
| Missing file, tool or repo access | give the file or tool in the task text, or split the item per repo (a lane sees only its own repo) |
| Question the code or a recorded owner decision answers | answer through the answer route, labelled as the operator's answer |
| Pipeline fault (same refusal on every task, worker broken) | file it premium and fix that first |
| Built another way and merged | archive as replaced, merged id in the reason |
| Money, deletion, outward-facing, product choice, loosening a check | pass up (dev manager, CEO, owner), with the facts; do nothing |
| Unknown | read raw logs and data; file what you found (premium if it blocks) BEFORE any retry |
| Empty draft, truncated plan, infra error, first time | nothing, the pipeline retries; second time is a developer case |

Routes (on the dashboard): needs-clarification goes back through `POST /api/task/needs-clarification/<id>/answer?project=<repoRoot>` `{"answer","project"}` (`/requeue` answers 400 for it); blocked goes through `POST /api/task/blocked/<id>/requeue?project=<repoRoot>` `{"feedback","project","force":true}`. Never edit a queue record.

## Safety while investigating
Never call the local model. Tests and mutants only through `~/.claude/skills/feature-manager/scripts/boxed.sh`; never a real kill under test or mutation. No recursive search from the repos folder (`git grep` in a named repo). Stop only processes you started, by pid or task id.

## Scripts
None of its own. Traps and worked lessons: `references/traps.md`.

## Learned
- 2026-12-21 (session 94ddf622): created from feature-manager (block triage), developer (evidence rules, challenge checklist), post-op (first-failure lessons) and first-pass-success. Archived originals: each skill's `archive/2026-12-21/`.
- 2026-12-23 (session d770a02d): a replay must cover ALL records of the kind (about 750 split records), not the sample a script happened to scan (148): the second reader found the two wrong lifts outside the sample. Print scanned and total side by side.
- 2026-12-23 (session d770a02d): when a check reads a split, read the whole split: a file mentioned as existing in an earlier piece and created in a later one was wrongly let through by a check that looked at one piece at a time.
- 2026-12-23 (session d770a02d): an example file name inside an operator answer is read as a cited file by the stale-premise check, and a word like the runtime name ending in .js is read as a path by the plan check. Describe such examples without the file name.
- 2026-12-23 (session d770a02d): before filing or rebuilding a "first attempts fail" fix, sort its quoted records by cause: six of seven plan-gap records were refused splits already owned by two open fixes, and one case is not enough for a new rule.
- 2026-12-23 (session d770a02d): match a transport error on the start of the reason field, never on the whole result: a server that is up can quote ECONNREFUSED in a 502, and an uncounted release then retries without end. Test with a server that answers the probe and fails the call.
- 2026-12-23 (session d770a02d): when a gate is suspected dead, count its recorded outcomes per month over the queue records. A return shape changed on 2026-11-26 left the failing-tests check with 0 passed and 610 inconclusive in December, and nobody saw it.
- 2026-12-23 (session d770a02d): two boxed runs of one test file at the same time can share /tmp file names (same process ids inside each box). Rerun alone before calling such a failure new.

## Automated
(none yet)
- 2026-12-23 (session d770a02d): when two or more rejections in one hour quote the same sentence, stop fixing drafts one by one and look for one cause in the reviewer. Compare the record (is the field the sentence is about there at all?), run the same function by hand on a copy of the record, and count the field over the last two days by hour of review: a gap that is old may only have started to do harm when a later merge began to show it.
- 2026-12-23 (session d770a02d): a function's answer changed shape (field `status` became `outcome`) and its only reader was not changed, so for four weeks every pass and every failure of the reviewer's own test run was dropped in silence; tests stayed green because they stubbed the answer in the old shape. When a result is "missing", compare what the function returns at EVERY exit with the exact field its caller tests, and ask for one test that joins the real two.
- 2026-12-23 (session d770a02d): a tests-only piece whose criteria forbid touching the code can never finish once its tests find a real fault. Withdraw that criterion and let the same piece fix the fault. Run such tests at the real hour too: one built "today" as now minus 6 hours and failed from 00:00 to 06:00 UTC.
- 2026-12-23 (session d770a02d): "claim-contradicts-output" on a finished draft had three different reviewer causes in one night: a test run from before the last edit, a test output cut off part-way, and files on main (diff not applied) read as the result. Keep the diff, apply it to origin/main and run its tests before believing the rejection. When it passes, send it back with the commit, one short test command (one line per test) and nothing to redesign.
- 2026-12-23 (session d770a02d): two sibling pieces that were each refused for the other's half carried the same criterion naming two files. Look at the sibling's draft before correcting either, never say "already merged" without a grep on main, and combine both drafts in one piece.
- 2026-12-23 (session d770a02d): "claimed 3 times in 15 minutes with no result (claim-repeat-guard)" is usually false: a claim that ended in blocked, prerequisite-stop or a question counts as no result, so two quick corrections trip it. Read the history: if each claim ended in a recorded stop, just requeue (the trip clears the count). Fix: task ...1797976948462. Until it merges, no more than two requeues of one task in 15 minutes.
- 2026-12-23 (session d770a02d): before calling a rejected draft right, run EVERY test that uses the changed file (`git grep -l <module name> origin/<main> -- "*test*"`), not only the test file in the diff. I called a draft finished three times on its own 28 passing tests; another file that requires the same module failed 3 of 3 and showed a real fault. When a new check blocks a draft you believe in, look for the fault in the draft first.
- 2026-12-23 (session d770a02d): a correction or task text must stand alone. A lane cannot see "the newest correction", an earlier list or another repo's file: write the full list, and settle such facts yourself in the task text (say what you compared and with which file).
- 2026-12-23 (session d770a02d): before requeueing on "criterion-not-checked", grep main for every outcome word, function and file the criterion names. A criterion asked for `backup-write-failed` while main says `backup-failed`, so no draft could satisfy it. Correct the word in the task text (blocked amend route), not only in the feedback.
- 2026-12-23 (session d770a02d): a quoted grep excerpt or "title only, not verified" is refused as test proof. Ask for the complete compact output (spec or dot reporter, no pipe), the deciding assert line per criterion, and put the operator's own run in the task text.
- 2026-12-23 (session d770a02d): a right fix can switch on old code that has not run for weeks. The second reader of a safety-check change must run the whole path the fix re-enables (real small repo with an origin, large output, a flaky test), not only the changed lines.
- 2026-12-23 (session d770a02d): a plan-made criterion "node --test <file> exits 0" can never be met when that file already fails on main or in the sandbox; the draft is right and is refused each time. Check the file on clean main first, and write the criterion as "the named new tests pass and no test fails that passes on main".
- 2026-12-23 (session d770a02d): "its test only" in a task text blocks a right change when an old test in ANOTHER file asserts the removed behaviour. Grep the tests for the removed text before filing and name every test file that may change.
- 2026-12-23 (session d770a02d): a review refusal can be about the closing text only ("I did not edit X" while the kept commit edits X). Keep the diff as a commit and send it back with every changed file listed; do not have the code rebuilt.
- 2026-12-23 (session d770a02d): before naming a stall's cause, run the rule that decides it. Two causes named from a record alone were wrong the same day: an archived dependency, and a "30 s limit" that is only how often the question is asked.
- 2026-12-23 (session d770a02d): a block "chose RESOLUTION: decompose with no usable pieces" can be a finished build: read the END of the answer and the last attempt's rawDiff. The parser takes the first RESOLUTION words anywhere, a quotation included. In a task text never quote those words, and ask for the verdict once, in the last line.
- 2026-12-23 (session d770a02d): "the draft is empty: no code and no diff" can hide another refusal: read the last `needs-work` line of the history (twice in one day it was a principle check) before resending.
- 2026-12-23 (session d770a02d): "the plan did not cite P-n" on a task whose history says "skipped plan pass: deterministic checklist": no text can cure it, because only a plan can cite a principle. Resending repeats the refusal. Move the fix up (...1798011384218), or build the change inside a task that gets a plan.
- 2026-12-23 (session 6e8fe338): to find a queue entry's task record use the project's pipelineDir from projects.json, never '<repo>-pipeline': three projects use another folder, and the guess reported 199 lost tasks where 19 was right.
- 2026-12-23 (session 6e8fe338): of 102 premium tasks past the try limit, about 40 were already built or no longer needed and 18 had failed on a fault fixed since. Review such a pile before raising a limit. 'A fix commit is on main' is not 'the task is done': compare the task's own acceptance (one 'done' task still had its whole screen part to build).
- 2026-12-23 (session 6e8fe338): the amend route (POST /api/task/<state>/<id>/amend, pending and adhoc too when unclaimed) clears old attempts only when `acceptanceCriteria` is sent with it (at most 8 lines of 240 characters; the old plan, attempts and criteria move to `setAside`). With only `rawText` the Claude-lane try limit still refuses the task. Use it for a really corrected task, never to get round the limit.
- 2026-12-23 (session 6e8fe338): before rewriting a stuck task, check its claim in the code: of 16 'wrong text' tasks one asked for behaviour that was already there, one called a function that exists nowhere, and several asked for tools the lane sandbox lacks (pytest, flask, clippy, rustfmt). Search without a filter such as `grep -v test`: it hid the very line being looked for.
- 2026-12-23 (session 6e8fe338): run the rewritten text through the gates that refused the old one (extractForbiddenPaths, deferredWorkLines) before sending it; a task about a gate usually quotes words that trip the same gate.
