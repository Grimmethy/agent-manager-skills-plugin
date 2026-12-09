# Unattended loop: managing many features with nobody to ask

Open this file ONLY when the owner starts a long-running, unattended run ("start a long-running process loop", "this will be unattended").
It is a different job from the five steps in SKILL.md: there you look after ONE feature and may ask the owner. Here you look after every
feature, in priority order, on a timer, and the owner cannot be asked. Rules in SKILL.md section 1 ("never broken") still hold, all of them.

Written 2026-11-30 from one real run (about 20 carries merged in 7 hours). The dated findings are in `history.md` style: short, with what happened.

## 0. What changes compared with SKILL.md

| Topic | SKILL.md (one feature, owner reachable) | This mode |
|---|---|---|
| Carrying a change by hand | needs the owner's words for that change | ALLOWED for a stalled piece of a managed feature (owner 2026-11-30: "If a task you are managing stalls go ahead and carry it instead of waiting for me.") |
| A question for the owner | ask one question at the end | write it under OWNER QUEUE in the state file and move on |
| Turning a switch to `on`, switching the project, a plain-git merge, a restart of the pipeline or lanes | needs a yes | NOT done at all. Write the exact setting or step under OWNER QUEUE |
| Verdicts | only when asked to review | a merge verdict for your own carried branch (the merge script records it); a discard verdict only for a branch a merged carry replaced |

Still allowed without asking, as in SKILL.md: archive a record a merged task replaced, answer a factual question, re-queue once, pin, restart a plugin
or worker after ITS merged code, restart the dashboard with `scripts/dash.sh` when it is unhealthy, merge a branch that has a merge verdict.

## 1. The state file (create it first)

One file holds everything a later wake needs, because each wake starts with no memory of the last. Put it outside the repos, e.g.
`{WORK}/loop/STATE.md`. Sections, in this order:

1. The owner's instruction, in their words, with the date.
2. `Each wake`: the routine below, copied in.
3. `Not allowed while unattended`: the list in section 0, copied in.
4. `CARRY RULES`: section 3 below, copied in.
5. `OWNER ANSWERS`: decisions the owner gave, quoted, with the date. They replace matching OWNER QUEUE lines.
6. `OWNER QUEUE`: what only the owner can decide. One line each: the fact, your recommendation, what happens if the answer is no.
7. `LOG`: one dated line per action (`date -u +%H:%MZ`; never guess the time). Say what you did, the task id, and what the NEXT wake must do.

Read the whole instruction part of the file at every wake before anything else. Write the "next wake" line BEFORE you end a wake, not after.

## 2. Each wake

**Step 0 (since 2026-12-01): `python3 ~/.claude/skills/feature-manager/scripts/wake_status.py`** (read-only, about 2.5 s) prints the cloud lane and pins, the watchdog and a stuck reconcile sweep, merges on all three bases, carries in flight, stuck pieces of mine, the manager ledger and the review queue in one go. Use it instead of the five or six separate checks. It never runs `dead-process-check.js`.


1. `bash scripts/dash.sh health`. Not clean: `references/dashboard-health.md` first.
2. `python3 scripts/overview.py` (read-only: every feature, pipeline repos first, closest to done first). Pick work in the owner's priority order.
3. Do at most THREE small actions, or ONE carry. Preference order:
   a. finish what is in flight: read the merge log of a carry, archive what it replaced, restart what it changed, check it is live;
   b. merge a branch that already has a merge verdict and passes the check;
   c. archive a stale record, answer a factual question, re-queue ONCE a piece that stalled once and asked nothing;
   d. carry the first stalled piece (section 3).
4. Log each action. Schedule the next wake with the same prompt.

**The timer.** 5 minutes (owner 2026-11-30: "Reduce your loop timer to 5 minutes"). Measured that day: about 1.6 merged carries per hour at 25 minutes,
about 4.6 at 5 minutes. Most of the gain is NOT the timer: it is (a) starting the next carry while the last one merges and (b) acting on a merge the
moment it lands. A carry takes 10 to 12 minutes end to end (the local review, apply, the merge check), so a shorter timer buys nothing.

**Two in flight, never more.** While one carry waits for apply and merge, start the next ONLY if it touches different files or another repo.
Run ONE merge script at a time: chain the second behind the first (see section 4).

**A wake with nothing to do is short.** Check, write one log line, reschedule. Do not invent work.

## 3. Carry rules

A piece is stalled when it is `blocked`, `needs-clarification` or `awaiting-confirm`, or it failed once with "ran out of turns" / "exhausted its turn
budget" / "a decomposition with no actual implementation" and a second try would be the same.
A piece that stalled ONCE without asking anything gets one unchanged re-queue first. A piece a lane is drafting is never carried.

1. **Read before you build.** Read the piece text AND the code it names. On 2026-11-30 three stalled pieces named files that do not exist or create
   nothing (`src/decompose-loop-autoroute.js`, `server/routes/features.py`, `src/file-decompose-to-hub.js`): that was why the lane stalled. Say every
   wrong name in your task text.
2. **Check the foundation.** A piece whose record says archived or done may have nothing on the base branch (a hub that was retired, a hub parent
   stamped merged by the coordinator). `git grep` the base for the function the next piece needs before you build on it.
3. **Split a piece that is two.** If the piece has independent parts, carry each as its own task ("part A of ...") and archive the lane record only
   when ALL parts are merged.
4. **Stage named files only.** NEVER `git add -A` in a carry worktree. Then check the diff: `grep -c 'pycache\|GIT binary' <diff>` prints 0 and the file
   count is what you edited. (2026-11-30: 50 compiled files rode along in one commit; review could not apply the diff, apply failed, a lane split the
   record into a hub, and it had been reported as approved.)
5. **Read the real review result.** After `scripts/carry.sh`, open the placed record and read its `approved` history line. Only `votes: N/3 real`
   with N of 2 or 3 is a review. `pass-with-caveat ... 0/3 real` is NOT: fix the carry and submit again.
6. **Tests that fail before your change.** Run the same tests on a clean checkout of the base. Name the ones that fail there in your task text and
   summary. An acceptance line must still END with the word PASS (`carry.sh` refuses it otherwise): put the caveat before it.
7. **A mutant that survives is a missing test.** Add the test, run the mutant again, say so in the summary.
8. **Built is not wired.** If nothing calls what you built yet, write that sentence in the summary and in the log, with what will call it.
9. **Anything that acts by itself ships in dry-run or report mode.** The switch is the owner's.
10. Two review rounds at most. A gate that refuses twice goes to OWNER QUEUE with what it said. Never reword to pass.

## 4. Merging a carry

**Replaced lane branch (owner 2026-12-02: "Yes, go ahead and file the discard"):** a carry that REPLACES a lane branch is held by the Needs-Work worker because the two branches touch the same files and each conflicts with the other. When that hold is the ONLY thing stopping the carry, you may record a DISCARD VERDICT for the replaced lane branch with `scripts/record_verdict.py` (never the dashboard Discard button), naming the carry id and the defects of the lane branch; the merge loop then takes the carry. Friction task filed: the conflict check should ignore a branch the record says it replaces.

**CHANGED 2026-12-02 (owner): do NOT run `merge_carry.sh` or send a verdict/merge request for your own carry.** The merge loop merges carries like every other task ("instead of codifying a bypass into the system"). After `carry.sh` approves and the branch is applied, only WATCH it (`wake_status.py`, the branch list); when the merge loop will not take it, write the exact reason and file friction. The text below is the old procedure, kept for the checks it describes (`merge_ready.sh CHECK_ONLY=1` is still a fine read-only look).

```
bash scripts/merge_carry.sh <repoRoot> <base> <the number at the end of the task id> <approved/<name>.reviewed.diff> "<words of the title>" <test command...>
```
Run it in the background with its output in a log file; read the log's last `RESULT:` line at the next wake. It waits for apply, asks for a scan,
waits for the branch on the list, checks, records the verdict, waits for the list to show it, and sends ONE merge request.

- `RESULT: merged (by the merge loop)`: the merger got there first. Fine.
- `RESULT: not ready`: read the check line. If the failing test also fails on clean base (measure it: run it 30 times there), the test is the
  problem: carry its fix as premium friction, and run the merge script once more. Do not loop it.
- `RESULT: not applied after 40 minutes`: read the record's history. An `apply-failed` line means the diff is wrong (rule 4).
- A second carry in flight: start its merge script as `until grep -q '^RESULT:' <first log>; do sleep 20; done; bash scripts/merge_carry.sh ...`.
- Always confirm on the base yourself afterwards: `git -C <repo> grep -c <a new function name> origin/<base>` and `rev-list --count HEAD..origin/<base>` is 0.

## 5. After a merge

1. Archive the lane record the carry replaced: `POST /api/task/<state>/<id>/archive?project=<repoRoot>` with a reason naming the carry. Not while a
   lane has claimed it. A record in `coordinating` cannot be archived; it closes by itself once its pieces are resolved.
2. Archiving a record RELEASES the piece that depends on it (seen four times on 2026-11-30). So the chain moves without touching `dependsOn`.
3. Restart what the code runs in: a worker drain by exact pid, then its trigger; a plugin by exact pid (check the command line first), then
   `POST /api/plugins/<name>/ensure-started`. Feature Forge answers within a second since 2026-12-01 (it listens first; its start-up sync runs in the
   background: `GET /api/startup-sync` says running or done). Check the page in the browser. The dashboard reloads its own code.
4. A piece that asked a factual question: answer through the requeue route (`feedback` + `causeFixed`), then read the record to see the text is there.
5. Look at what the next lane did with the released piece before you carry anything else: lanes built two released pieces within ten minutes.

## 6. What is already a worker (do not do these by hand)

| Was manual | Owner now |
|---|---|
| A hold with no test that is asked again every hour | Needs-Work worker: an untested hold stays settled until the head changes or a day passes |
| Re-queue after a lane-side failure (no edit tools, truncated output) | stalled-task worker, once per task |
| "This stalled piece waits on that fix" | Feature Forge manager (`server/core/manager.py`): link, track-fix, owner gates; dry-run until the owner turns it on |
| A discard decided on the bot's level alone | grill bot discard gate (unused code AND a retired hub); the act switch is the owner's |
| Which feature first | claim order by feature rank (`src/feature-rank.js`); live once Feature Forge pushes an order |

Each manual action you still repeat is evidence for the next worker: note it in the state file under a tally, with the event that should trigger it.

## 7. Reporting

The owner reads the last message of each wake. Lead with what merged or what went wrong. Say every workaround, every mistake, and every
"not checked". Friction you filed or carried: `premium: yes/no` and the one-line reason. Never write "approved" or "merged" from a script's
closing line alone: you read the record or the base branch first.

## Added 2026-11-30 (late): re-check before you submit

11. **After any gap, look again.** A pause, a long turn or a resumed session: before you commit or submit a carry, re-read the lane record's state and
    `git grep` the base for the piece. On 2026-11-30 a lane built and merged the piece during a pause; the carry that was "in hand" was then a duplicate
    whose diff no longer applied. A dependency on a hub parent is NOT proof a piece is stuck: the dependency gate releases it once the work is on the base.

12. **A carried record whose apply failed is resubmitted, never requeued.** A requeue clears the carried diff and hands the record to a lane, which drafts it
    again from nothing. Fix the cause, archive the failed record, and run `carry.sh` again with the same diff. (2026-11-30, two gateway carries.)
13. **Check the apply result, not only the review.** After `carry.sh`, the record must reach `applied`. `apply-failed: apply clone is dirty` means the repo's
    apply checkout has uncommitted files: name them, keep them (stash, or carry them as their own task), never discard them. Some repos (cloud-providers)
    apply in their LIVE checkout, so one stray edit there blocks every apply for that repo.

## Added 2026-12-01

14. **After a merge that changes what runs when a page opens, open a page in the browser before saying it is live.** A check-off change made one
    feature take 9.5 s to open (a misspelled task id sent a lookup through a slow fuzzy fallback); curl of the route and the tests were all green.
15. **A lookup that has a fuzzy fallback is not a lookup.** When code you add resolves ids taken from free text (an archive reason), use the exact
    path only; a fallback that matches by prefix or title can return a different task.
16. **A refused requeue is a gate.** The dashboard answers 409 when a rejection looks like the same problem as before. Do not send it again in any
    form; carry the task instead.
17. **Archive reasons are data.** Write the replacing task's id exactly (copy it from the record, do not retype it): the check-off rule in Feature
    Forge reads `replaced by <task id>` from the archive reason and ticks the item when that task merges. In a carry's task text write
    `It REPLACES <task id>` on ONE line for records that cannot be archived (hub parents).
18. **Read the result lines before you write the summary.** After the last test run, look at the `ok` / `not ok` and pass / fail lines themselves, then
    write the numbers. On 2026-12-01 a fix went to review with "2 pass" in its summary while one of its two new tests failed; review approved it.
19. **Parse the page.** A page whose script has a syntax error loads as an empty shell and no route test notices. Feature Forge now has
    `tests/page-script-syntax.test.js`; run it for any change to `web/`.
