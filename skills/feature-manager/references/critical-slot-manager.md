# Critical slot manager

One session at a time keeps the items on the critical list moving until they are merged and live. **Merging is a standard duty of this role** (owner 2026-12-24: "We have had too many instances come up where we are blocked by merges more than anything else. It has to be a standard part of the role until we can get it properly, automated it and running quickly."). Retire step 3 only when the owner says the merge loop can be relied on.

## Each round
1. `python3 scripts/critical_status.py` on the primary node: for each item, the first step that holds it. [stays manual: until the overseer reports it]
2. Pin the first step that can be built, for each item. Pin again after every split and merge: new steps start without a pin. [automated by: the critical band, pipeline-ops 1797924492318]
3. **Merge.** `python3 scripts/merge_backlog.py` lists finished branches. Order: critical, then fixes that make merging itself faster, then premium, then the rest. For each: read the whole diff, run its tests on a trial merge through `boxed.sh`, then `merge_ready.sh`. One merge request at a time. Safety-check code: every step of `merge-safety-check-code.md`. [automated by: the merge loop, once its upgrades are live: agent-manager 1798158232984 (scans), 1798164998795 (repeated verdicts), 1798157113457 (slow route)]
4. After a merge: is it live (restart what runs it)? Pin the next step. [stays manual: judgement]
5. A step that stopped: read why, supply the fact, send it back (skill `failure-reading`). [stays manual: judgement]
6. Never end a round with nothing armed: a running merge job or an event watch must wake the session. [stays manual: the session's own duty]
7. Report: items moved, merges done, backlog count now and at the last report. [stays manual: answering the owner]

## Limits
- The owner's yes is still needed for code that decides what a session, chat or role may run or approve, and for money, deletion, outward-facing changes and switching a lane or mode on.
- Only the owner adds, swaps or orders critical items (exception: the standing yes for free places, SKILL.md).
- Hand-over: when the session that holds the role reaches its usage limit, the owner names another; write who holds it and until when.

## Learned
- 2026-12-24: at take-over nothing critical was being built. Five finished branches, none with a verdict, held three of the five items. 68 finished branches waited in all, 46 premium; one merge took 10 to 25 minutes, mostly waiting for branch scans.
- 2026-12-24: before merging the last piece of a checklist item, check that something outside tests calls the new code. The merge ticks the item, so an unconnected module makes the Done count wrong. Send it back in one task that starts from its commit, with `REPLACES <full old task id>` in the text so the check-off follows it, and a needs-work verdict on the old branch.
- 2026-12-24: tests that all pass can still miss the rule that matters most. Remove the guard for the owner's rule (here: pins always win) and run the tests: if they stay green, the branch goes back.
- 2026-12-24: read several waiting branches at once, test them together on one trial merge, break each on purpose, then line up the merges in one background job that runs them one after the other. Reading and testing six took a few minutes; each merge took 7 to 10.
- 2026-12-24: ask what a merged change does to the running system, not only whether it is correct: publishing node code on every watchdog round is correct code, but every merge would make a node empty its lanes. Record a hold that names what must be live first.
- 2026-12-24: a critical task that sits free although nodes are busy with other work: the primary never offers a node a task that node already sent back. On the node, `archiveTerminalCopies(pipelineDir, id, {reason})` of src/node-stale-copies.js moves its finished copies to held/stale-copies (nothing is deleted); the node then gets the task within minutes. Do it for each critical task after a refusal, once the primary has it open again.
- 2026-12-24: a refused build with good code: read the draft yourself (reviewers missed a rule that broke the purpose of the task), then send it back with `scripts/send_back.py`: its own diff in the text plus the exact changes. The amend route requeues a blocked task by itself, so no second requeue call.
- 2026-12-24: the pipeline may requeue a refused split by itself within a minute, without new facts, and a node takes it at once. An amend is refused (409) while a node drafts it: look where the record is first, amend while it waits, release the node's copy only AFTER the amend.
- 2026-12-24: a lane cannot read the live queue, the live branch list or real question records. When a task asks for real records, copy a few into its text; when it asks for a replay over live data, take that check over yourself before the merge and say so in the text.
- 2026-12-24: a task leased to a node that shows no progress may be a question that never left it: look in the node's queue/node-outbox for a record with needsClarification and no implementResponse. The sender skips it ("has no draft"). Fix filed: agent-manager 1798169537092. Do not call a task "on its way to review" because it is in the outbox; read the record.
- 2026-12-24: splits are chains now: every step has its own branch and merge, and waits for the step before it to MERGE, so a long chain costs one merge time per step. Tests that only pin or cover behaviour could run beside the others. Proposed to the owner: batches of finished independent branches in one merge (one trial, one scan; a failing branch is taken out), chains later. No answer recorded yet when this was written.
- 2026-12-24: after merging code that a small background listener loads (src/stalled-task-question.js), stop that one process by its exact pid; the dead-process loop starts it again on the new code within a minute.
