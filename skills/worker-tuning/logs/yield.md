# Yield worker (agent-manager-pipeline-ops): why did a task fail on its first build

Model: ornith:35b, dry-run. One line per fault.

| Date | Kind | Seen | Fix | Result on the same cases |
|---|---|---|---|---|
| 2026-12-14 | question | The answers had no definitions | pipeline-ops 9d91a4c9 | not measured: no case set yet |
| 2026-12-14 | evidence, checker | Stops with no reason text, silent records counted, lines from outside the first build | pipeline-ops 19821781 | not measured |
| 2026-12-14 | plumbing | A wait for the GPU that ran out ended the run | pipeline-ops 4785ef09 | n/a |
| 2026-12-14 | plumbing | The queue records were read three times a run (over 20 minutes each) | pipeline-ops 26fec30a | n/a |
| 2026-12-14 | plumbing | A slow watchdog sweep stopped every worker trigger for over an hour | agent-manager 5003b8acc | n/a |
| 2026-12-14 | checker | The draft's own status label was accepted as proof: 34 of 41 "needs an owner decision" answers quoted it | pipeline-ops 56afe5e4 | not measured |
| 2026-12-14 | plumbing | A cause with a verdict is not judged again after a prompt change | by hand: drop the stored verdict | open |
| 2026-12-14 | answers | No answer for "the draft should have decided how to build it"; those went to "needs an owner decision" | pipeline-ops 9bbf8347 (also: hold after five, YIELD_BATCH) | first five: 1 right, 1 rejected by the quote check, 3 wrong |
| 2026-12-14 | evidence | The task text is shown as it reads today, with a later decision block appended to it | pipeline-ops f5461a28 | same five: 0 right, 5 "needs an owner decision" (before: 1 right, 1 rejected, 3 wrong). The block was not the cause |
| 2026-12-14 | evidence | The pack still says the answer: the cause name "design question", `resolution=needs-human-decision`, `RESOLUTION:` and `BLOCKER-TYPE:` lines. The label check stops quoting them, not being led by them | pipeline-ops 666b3fd9 | same five: 2 right, 3 wrong ("owner decision" went from 5 to 1) |
| 2026-12-14 | plumbing | No temperature set: the same record answered differently on two runs | pipeline-ops 666b3fd9 | same run as above |
| 2026-12-14 | answers | "missing prerequisite" and "names what does not exist" both fit one record | open | - |
| 2026-12-14 | checker | For the question answers the quoted line need not be the question (2 of the 3 misses quoted something else) | open | - |

## Cases (first five; answers agreed by the owner 2026-12-14; they shaped the fixes, so passing them proves little)
| Record | Right answer |
|---|---|
| HUB1315-02-record-the-dirt-writer-in-the-dirty-clone-hold | a building choice |
| HUB0937-02-wire-classifier-into-pipeline-executor | missing prerequisite or wrong repo |
| HUB1291-05-set-sidebar-feature-forge-dot-tooltip | a building choice |
| HUB1313-02-create-releasedirtycloneblocks-for-a-single-repo | a building choice |
| HUB1313-03-wire-the-release-call-into-the-clean-branch | a building choice |

## Batch 4 (the group "review REJECT", not "design question"; 2026-12-14; the four proposed answers agreed by the owner, the rejected record still open)
| Record | Model | Proposed |
|---|---|---|
| adhoc-watchdog-tick-held-30-minutes | the draft did not do what the task asked | same |
| HUB1295-05-make-the-approved-record-writer-create-missing-queue-folders | rejected: wrote "the task or the code" for the answer "the task or code" | unsure: the stop was a diff that would not apply |
| HUB1310-01-confirm-the-single-api-stream-route | the draft did not do what the task asked | same |
| HUB1313-01-confirm-blocked-record-schema | the draft did not do what the task asked | same |
| HUB1313-04-add-idempotent-sweepdirtycloneblocks | the draft did not do what the task asked | same by the definition; the two failing tests already failed before the change |

- checker: an answer's definition must use the answer's own words, or the model copies the definition and is rejected.
- plumbing: after a batch is released the worker may move to another group, so a batch names its group before it is compared with the last one.

- A changed definition changes every prompt, so the stored replies no longer match and the same records are asked again (which is the rerun step 7 wants).
- 2026-12-14 (session 42bb24e0): a dashboard merge does not update the worker's local checkout. Run 'git merge --ff-only origin/main' there and check that the changed line is present BEFORE releasing a held batch, or the old question is asked again.
- 2026-12-15 (session 42bb24e0): batch 5 (rerun of the same five after the wording fix): four right again; HUB1295-05 still 'already in the task or code' quoting a missing-file error, so the definition now says the quote is never an error or missing-file line. The owner is tired of babysitting the tuning rounds: the goal moves to the CEO skill as a concern.
- 2026-12-15 (session 42bb24e0): owner chose 'a turn of the gate counts only after something changed' (prompt, definitions, evidence, case set or weekly benchmark): temperature 0 gives the same answers on a rerun, so identical reruns prove nothing. The case set therefore starts from the agreed records (9 of the first 10 answers) and grows by agreed ones; live comes after three changed turns, not three reruns.
- 2026-12-15 (session 42bb24e0), gate built in two carries: gate1 = src/yield-gate.js pure (cases file yield-cases.jsonl append-only, weekRate of the last full Monday-Sunday UTC week, score, turnKey, step counting a turn only when its input changed, latch live, tapBack); gate2 = src/yield-gate-run.js + worker (modeOf reads the gate file: neither on nor off + live => on; the hold after five ends when live; gateStage runs before onePass in dry-run). Seed cases = the nine agreed answers of batches 1 to 4 (HUB1295-05 stays out until agreed). One tap back on the card and the card line are a third change in agent-manager.

## 2026-12-15 13:15 batch of five (first-pass cause answers, ornith) shown to the owner in Discord
- 1, 3, 4 agreed (draft missed the task). 2: answer 'already in the task or code' for a diff that does not apply (script missing): wrong, an answer is missing for a broken diff. 5: two failing tests that may predate the change: doubtful, an answer is missing for a test that already failed. Four of five got the same answer: question/answers fault until shown otherwise. Waiting on the owner's agreement; the batch file is not moved.
- 2026-12-15 13:17 owner (Discord, 'confirm it'): taken as agreeing with the read of the five: 1,3,4 right; 2 wrong; 5 doubtful. Next per skill: fix the answer list (add 'diff does not apply' and 'test already failing') and rerun the same five before five new ones. Batch file not moved. If the owner meant another item, this line is wrong.
