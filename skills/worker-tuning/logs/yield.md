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

## 2026-12-15 gate turns 1-4 (session 42bb24e0): the answer-list change made the answers worse
| Turn | Change before it | Right | Benchmark | Count |
|---|---|---|---|---|
| 1 | gate built, nine agreed cases | 7 of 9 | 52% (323 of 617, week of 12-07) | 1 |
| 2 | definition fix 'quote is never an error line' | 6 of 9 | 52% | 2 |
| 3 | two new answers 'the diff did not apply', 'a test that already failed' | 2 of 9 | 52% | 0 (reset) |
| 4 | the two answers narrowed ('never because a reviewer rejected ...'); turn row now names misses | 4 of 9 | 52% | 0 |
- Turn 4 misses: three 'a building choice' cases (HUB1315-02, HUB1313-02, HUB1313-03) answered 'needs an owner decision'; adhoc-watchdog-tick answered 'the diff did not apply'; HUB1313-04 answered 'a test that already failed'.
- The real first-attempt benchmark the gate uses is 52%, not the 31-35% quoted by hand: it counts first attempts by the week they were decided.
- The owner called HUB1313-04 doubtful at 13:15 (the two failing tests may predate the change), so 'a test that already failed' may be the right answer there; the agreed case still says 'the draft did not do what the task asked'. A case answer changes only by the owner's agreement.
- Lesson: every definition added to the list shifts answers on cases it is not for (three building-choice cases moved to 'needs an owner decision'); with temperature 0 the shift is repeatable, so look at the miss list before the next change, never guess a second time.
- Process lessons: the gate's turn key reads files on disk, so restart the worker after each merge (friction filed); a merge by the merge loop happens within minutes sometimes, so a script waiting for a remote branch must also accept 'already merged'.

## 2026-12-16 (session 42bb24e0): the building-choice vs owner-decision confusion, read before any change
- Misses on the last gate turn (12-15 21:13Z, 4 of 9): HUB1315-02, HUB1313-02, HUB1313-03 (agreed 'a building choice') answered 'needs an owner decision'. Read their packs (scripts/yield_packs.js, no model call): each draft ends with OPTIONS and asks someone to pick (where a field is stored, where a call is placed, how pre-block state is restored). The model reads 'pick one' as the owner's choice. Fault kind: answers overlap (the failure list names it 'answer list unclear') plus a checker that accepts 'owner decision' for an options question about HOW or WHERE to build.
- The pool: 50 failed first builds since 12-09 in the group 'after implement-done | draft needs-human-decision' all have OPTIONS; a read of 50 questions found almost all are building choices (which file, which field, which test framework, wait for a sibling) and a few owner-level (delete a branch too; a retry cap policy; routing a held grill to the owner). A word list for owner-level topics hits 17 of 50 and 12 of those are the 'outward' words (client, deploy, production) used as code words: a bare word list is too loose. The proof must look at the QUOTED question, not the whole pack.
- Not done on purpose: rewording the answer list again (12-15 turns 2-4: 6, 2, 4 of 9 right) and changing the case set before the owner agrees the new cases. Saved replies cannot replay a check: yield-escalations.jsonl holds 69 calls but only 2 say 'needs an owner decision' and they are from older prompts. A rerun needs the worker's own path (arbiter), and 17 of 24 QUEUED rows say the GPU arbiter did not grant a place.
- Next: owner agrees five new cases (3 owner decision, 2 building choice or task-text-names-what-does-not-exist), then a scripted proof for 'needs an owner decision' (quoted question about money, an outward step, a delete or a product choice) rejecting what it does not prove, so the escalation model sees it; replay it on the agreed cases both ways before any model rerun. Filed as FF-12 on the yield-loop entry (score from script checks, owner sets the line).
- 2026-12-16 merged fe72920a: owner-decision proof (check e of FF-12) live. Next: owner agrees the five proposed cases; GPU arbiter queueing; FF-12 checks a-d + score. Measure on the next gate turn.
- 2026-12-16 (session 42bb24e0): checker: a real quote with the wrong label is accepted (watchdog-tick record answered 'the diff did not apply' with a quote about sub-tasks not covering the deliverable; HUB1272-04 got 'missing prerequisite' from an earlier stop's line). 2 of 5 in batch two. Fix: per-answer quote rules in code, filed as an item on the yield entry. Batch one's 2 faults (diff did not apply, test already failed) were already fixed by new answers.
- 2026-12-16 (batch three, session 42bb24e0): all five 'draft did not do what the task asked' answers; two checked against their record (review said a criterion was unmet, right), three judged from the quote only because the record was not found by id; no new fault seen. The gate (agreed-case turns against a weekly benchmark) was retired by the owner: score line decides filing (FF-20), under-line causes get a follow-up (FF-21).
