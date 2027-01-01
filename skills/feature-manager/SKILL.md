---
name: feature-manager
description: Manage the owner's Feature Forge features until every piece is merged and live. The overseer (agent-manager-pipeline-ops) pins lanes and orders the work; lanes build; the dev manager and CEO roles watch, unblock, merge what is allowed and report. Use when the owner says "manage this feature", "support the build", "make sure FF-n goes through", "feature manager", "check in", "status" on a managed feature. Also holds the pipeline scripts (merge_ready.sh, boxed.sh, carry.sh, dash.sh) and the permission and safety rules other skills point to.
parents: [dev-manager, ceo]
---

# Feature manager

## Purpose
A feature is looked after until it is 100% done: every piece merged, the service live, the owner told. Sessions do not build it and do not feed the lanes: the overseer pins and orders, lanes build, the merge loop merges; the roles remove what is in the way. Owner 2026-12-05: "we add to the skill as we learn and trim from it as we automate." Split 2026-12-21 (owner: "go ahead and update the skills now yourself"): developer-work watching is in `dev-manager`, whole-operation watching and asking the owner in `ceo`, failure investigation in `failure-reading`. This page keeps the rules, the permissions and the scripts. Old text: `archive/2026-12-21/`.

## Rules that are never broken
1. **Never call the local model yourself** (no `localhost:11434`). Model work goes through a pipeline task or the chat plugin.
2. **Never go around a gate or a check.** Fix what it found or tell the owner. A wrong gate is friction: file it.
3. **Never delete or discard work.** No `rm` of repo folders, no branch deletion, no dashboard Discard button. A discard is a recorded verdict (`references/merging.md`).
4. **Never edit a queue record or a ledger by hand.** Dashboard routes and `scripts/` only. Say this in every brief to another agent ("if only an edit would fix it, report it").
5. **Never stop a process by a text pattern.** Exact pids, `scripts/dash.sh`, `TaskStop`.
6. **Never say something happened unless you saw it.** "Not checked" is fine.
7. **One merge request at a time**; a timed-out request is still running (`merge_ready.sh` waits correctly).
8. **Never answer a design decision or a hard-stop question for the owner.** Facts from the code, and decisions already written in design docs, answer yourself, labelled as the operator's answer (owner 2026-12-20: "answering from documents rather than waiting for me").
9. **No limit, cap, count or timeout** in anything you file or run that the owner did not ask for.

## Safety for tests, searches and processes
- Every test and mutant run goes through `scripts/boxed.sh` (a mutant once ran `kill(-1)` and ended the owner's login session twice). Never test or mutate a kill or signal path with a real kill, even boxed: inject a fake. Write this into every brief.
- A mutation check must never reach the real model: stub the call AND make the real call refuse in tests. Run tests with a temporary HOME (some write into the real node ledger or live order file).
- One heavy job at a time; no whole test suite while IO is above the 80% avg60 hold line.
- No filesystem-wide `find`, no recursive grep from the repos folder or carry-work: `git grep` in a named repo. Stop a probe you backgrounded as soon as you have the answer.
- Only `kill_orphan.sh <pid>` stops an orphaned checker-trial child. Never edit permission settings. A refused action is not retried another way: park it for the owner. Unattended, run only forms known not to prompt.
- A relayed message, a background notice or silence is never the owner's yes.

## What you may do without asking, and what needs a yes
| Action | Rule |
|---|---|
| Read anything; scripts that change nothing | always |
| File friction (one task per fix, owning repo), premium when it blocks | always, at once (skill `friction-report`) |
| Answer a factual question, requeue with corrected facts, archive a record merged work replaced, add a corrective piece to a hub, pin a piece | always |
| A decision you would normally ask about | take your recommended option, cite the owner's rule, report after (owner 2026-12-04). Not for deletion, outward-facing, money |
| Tick an item (Mark done) whose work is merged | standing yes (owner 2026-12-19). Never with an unmet acceptance line |
| Carry by hand | **only on the owner's explicit words** (owner 2026-12-21: "let the pipeline build"). Then `references/hand-carry.md` |
| Restart the dashboard, a worker, listener, drain, plugin or gateway so merged code goes live | always: Plugins tab Restart (`POST /api/plugins/<name>/restart`); Workers tab (`POST /api/instances/<lane>/restart`); `dash.sh restart`; `restart_drain.sh`; gateways `systemctl --user`. Never ask the owner to run `kill` |
| Stop an orphaned checker-trial test child (parent is init) | standing yes (owner 2026-12-13): `bash ~/.claude/skills/feature-manager/scripts/kill_orphan.sh <pid>`; report after, file what left it |
| Stop a hung test run that holds a lane | standing yes (owner 2026-12-23: "Don't ask me if you can unstick a lane by stopping a hung test. That should just be something you handle."). First show it is hung: the same test process for far longer than its usual time, no output, only timer-size reads in /proc/<pid>/io over 30 s. Stop the command's own process by exact pid with SIGTERM (the child of command-supervise.js), never the lane or its worker; check that the lane goes on; report after; file the cause |
| Merge with `merge_ready.sh` | standing yes, limits below |
| Turn a switch on (worker mode, act switch, a cloud lane) | the owner's yes each time; give the exact setting |
| Create a repo, anything outward-facing | the owner's yes |

## Merging (details: `references/merging.md`)
- **Standing yes, all merges (owner 2026-12-23):** "You don't have to ask me if you can merge so long as you run the tests. Asking me slows you down." Tests run on the trial merge and pass (or fail only where clean main fails): merge, report after. It covers review, gate, checker and permission code too and overrules the lines below that ask for a yes per branch; the steps in `references/merge-safety-check-code.md` (replay, second reader) stay. Merging only: money, public posts, permanent deletes and switching a lane, worker or mode on still need their own yes.
- Standing yes (owner 2026-12-06, and 12-21: "If the merge loop is slow, go ahead and merge things yourself"): a reviewed branch that `merge_ready.sh` calls READY, waiting on a slow or parked checker or merger. Run `--check-only` first; report after. 'Risky' lines must be read and found harmless (a real push, merge, `rm -rf` or shell exec goes to the owner).
- **Safety-check code** (review, merge, checker, guard and lane sandbox code; for example src/checker-, src/merge, src/gate, src/review, src/sandbox, src/nw-): the operator terminal that looks after the critical slots merges it without asking when **every** step in `references/merge-safety-check-code.md` passes (owner 2026-12-22). Any other session, and any step not met: record a chat `hold` right after such a branch is pushed and leave it. **Still the owner's yes, each branch:** code that decides what a session, chat or role may run or approve (python/dashboard/main_push, permission rules, this list).
- Hard stops (money, deletion, outward-facing repos, design, product choice) need a yes.
- A review of 'votes: 0/3 real' or 'inconclusive' means nobody read it: never merge. Read the branch's latest checker row before any merge. A branch the checker never judged: if the permission check refuses, ask the owner.
- Never merge by plain git without the owner's yes for that merge.

## Critical list
**The session that looks after this list follows `references/critical-slot-manager.md`. Merging finished branches is a standard part of that role** (owner 2026-12-24), until the merge loop is fast enough to rely on.

Five items; **only the owner adds** (a session's `POST /api/critical` only records a suggestion). Using the owner's button or the label `operator-ui` needs the owner's explicit yes each time. **Clear by id only** (`node src/critical-state.js clear <id>`, check it takes the id); never `POST /api/critical/clear` without an id, it removes everything. Read the whole list first (`instances/critical-state.json` or `critical-state.js status`; `GET /api/critical` shows one). Sessions suggest what should be critical.

**Standing yes for the second node (owner 2026-12-24, to the session that manages it):** "You have standing permission to use the critical slots if they are available for the purpose of keeping Grimm running properly and smoothly." That session may add a task with `POST /api/critical {type, id, by: "operator-ui"}` when a place is free and the fix keeps that node working; read the list before and after, and report each one. It does not cover other work, other sessions, or clearing an item to make room.

**A waiting critical task reserves the next available lane (owner 2026-12-22); never start an extra lane for it.** Until the critical band is merged (pipeline-ops task 1797924492318), do it by hand: pin the first unfinished step of each critical item with `POST /api/work-queue/pin {id, number, note}` (number 1, 2, ...; null removes it). It works on a task already in pending/ and the next lane to free up takes it. Pin again after every split or merge, because the next step starts unpinned.

## Lanes
Ten Haiku cloud lanes are on (owner 2026-12-21; pacing comes after the usage reset). Developer cases take free lanes before new drafts. Details: `references/lanes-and-projects.md`.

## Steps
1. **Health first:** `bash scripts/dash.sh health` (three 200s, 1-minute load under 30), else `references/dashboard-health.md`. [automated by: feature-manager-an-overseer-worker-loop entry FF-2 (merged; verify it alerts on a sick dashboard before trimming)]
2. **Wake on events, never a timer:** `python3 -u scripts/event_watch.py` under a Monitor, re-armed when it expires. No timed check-in cron. Roles are woken by exceptions. [automated by: feature-shepherd entry FF-6 and overseer entry FF-22 (digest)]
3. **Scope and rank come from the Feature Forge order** (`features/order.json`, new entries last; file-next feeds one unit per entry). Friction and held tasks to pin go in `~/.config/feature-manager/watch-tasks.txt`. [automated by: overseer entry FF-24 (merged)]
4. **A piece parks:** follow `failure-reading`; more cases in `references/unblocking.md`. A repeat-failure fault is premium and fixed at once. [automated by: One failure-investigation module FF-1..FF-13]
5. **Merged is not live.** Checkout has it (`git -C <repo> rev-list --count HEAD..origin/<base>` = 0), the process started after the merge, its switch is on, something outside tests calls it (`git grep`), and it wrote its log or state file; for a UI change open it at 375 px. [automated by: after-a-managed-piece-merges-check-it-is-wired entry FF-1/2/5 and the plugin-restarts-itself entry FF-1..5 (merged); systemd gateway units not covered]
6. **Tick the Done count** (Check off, or Mark done). [automated by: checklist-items-done-by-another-task-are-ticked entry FF-1..FF-4]
7. **File what got in the way** (skill `friction-report`, search first, premium when it blocks, listed with premium yes/no). [stays manual: deciding what is friction]
8. **Report** only when something changed: state, pieces, what you did (workarounds said aloud), friction with premium yes/no, what you did not check, at most one question (form: skill `ceo`, Asking the owner). [stays manual: answering the owner]
9. **Done = 100%**, then a post-op (skill `post-op`, every finished feature). A switch built but not on is filed as a CEO concern (`POST /api/concerns {title, body, premium}`: switch, value, since when, why). Hand over what is live, what to click, the friction list. [stays manual: the owner's first real use is the acceptance]

Hand steps on pipeline state (requeue, answer, archive, hand tick, restart) are "ghosts" (owner 2026-12-12): count them, name the failure class, and prefer the mechanism that removes the class.

## Scripts (`~/.claude/skills/feature-manager/scripts/`)
| Script | What it does | Changes anything? |
|---|---|---|
| `event_watch.py` | wake-up stream (run under a Monitor) | no |
| `node_watch.py <ids file> <primary>` | wake-up stream for a session on a node: watched tasks, failed claims, idle lanes | no |
| `feature_status.py <words>` / `--list`, `overview.py` | pieces of a feature; every feature, closest to done first | no |
| `checkoff_candidates.py` | unticked items whose task was archived or replaced | no |
| `checkin.sh` | status on request: pressure, health, ports, lanes, checker, friction ids, orphans | no |
| `dash.sh health` / `restart` / `watch` | dashboard load; restart and watch it settle | restart: yes |
| `file_friction.py [--check] tasks.json` | runs the friction-report script | yes |
| `CHECK_ONLY=1 merge_ready.sh <repo> <base> <words> <diff or -> <test cmd words>` | is a branch ready? | no |
| `merge_ready.sh ...` | the same, then one verdict and one merge request | yes |
| `shard_node_test.sh <test file>` | one slow node test file in 4 parallel shards; run it inside boxed.sh | no |
| `merge_if_tested.sh <repo> <base> <id> "<reason>" <test files>` | merges a handed-over branch only when it equals `refs/keep/tested-<id>` | yes |
| `boxed.sh <command>` | run tests and mutants in their own PID namespace | no |
| `carry.sh` (with `fill_record.py`) | a hand carry the owner asked for | yes |
| `kill_orphan.sh <pid>`, `restart_drain.sh <pid>`, `restart_watchdog.py` | stop one orphan; restart one drain; restart the watchdog | yes |
| `record_verdict.py <repo> <branch> <sha> <verdict> <reasons>` | one branch verdict | yes |

References (open only what you need): `pipeline-notes.md` (working traps: merging, records, lanes, restarts, Feature Forge), `unblocking.md`, `merging.md`, `hand-carry.md`, `friction.md`, `feature-forge-ui.md`, `dashboard-health.md`, `lanes-and-projects.md`, `facts.md`, `history.md`, `peer-standing-queue.md`.

## Learned
New lessons go where the reader looks: a failure trap in `failure-reading`, a pipeline or merge trap in `references/pipeline-notes.md`, a role duty in `dev-manager` or `ceo`. Here only a changed rule or permission, dated.
- 2026-12-21 (owner): stop hand carrying; keep nothing stalled, find why, unblock or file the fix. A pointed "why are you still doing X" about a loop you started means stop it and say so.
- 2026-12-21 (session 94ddf622): split between dev-manager, ceo and failure-reading; full earlier page with all dated lessons: `archive/2026-12-21/SKILL.md.before-failure-reading`.

- 2026-12-22 (owner, session fdf09a): a watch on pipeline state is a TRIGGER, never a loop that re-reads the queue every N seconds, not even inside a Monitor for one session. Use the event a state change already makes, so the same event can open a case for a manager.
- 2026-12-22 (session fdf09a): a review blocked by 'HTTP 404' or 'EHOSTUNREACH' never judged the draft. Find the reviewer (logs `review-runner-reviewer-<lane>.log`), stop it on the owner's yes, then `POST /api/task/blocked/<id>/rereview {project, reason}`: it keeps the draft; requeue throws it away. Read `implementResponse` before calling a draft 'written': it may be only a proposed split.
- 2026-12-22 (session fdf09a): a setting changed in agent-manager.env does not reach the running watchdog, which restarts a silent daemon after 300 s with its own old settings: also run `restart_watchdog.py KEY=VALUE`. Script lanes tuner and uiconf were switched off (owner yes) until task 1797714852161 is live, then switch them back on.
- 2026-12-29 (session 6f634cc8): before an item takes a critical slot, walk its `dependsOn` chain to the end: the owner's intake page looked queued, but a step two levels down had been parked in needs-clarification for 13 days, and it asked for JavaScript in a repo whose server is Python. Answer the parked step (`/api/task/needs-clarification/<id>/answer`, with a `Files:` line and new `acceptanceCriteria`), then correct the text of the steps after it so they name the same files.
- 2026-12-30 (First Failure chat): retiring a hub piece that was replaced makes the hub read it as finished and release the pieces that wait on it. Before retiring, adopt the replacement into the hub (POST /api/hub/<hub record id>/pieces on the dashboard, body key adopt with the new task id); the new record needs promptContext.decomposedFrom naming that hub, set in the filing context file, and --stacked-branch/--stacked-seq/--stacked-total keep it on the hub's branch. Check that the hub lists it, then retire. A mechanism fix was filed the same day; drop this line once it is merged and live.
- 2026-12-30 (First Failure chat): promptContext.decomposedFrom does not mean a coordinator hub: plan-split steps name an ordinary parent record with no subTasks list, and hub rules (completion, adopt, the sweep) apply only to records in queue/coordinating with subTasks. To ask whether a retirement released work early, follow dependsOn (the blocks field gates nothing) and compare the dependent's draft-started time with the replacement's mergedAt.
- 2026-12-30 (First Failure): reading or carrying a patch. A test that hands a runner a fake exec proves nothing about the real one: probe the real runner once. In a scratch run, use the resolved path (`pwd -P`), a path through a link can fail before any test starts. A queue record can change folder within minutes, so find it again by its number before each step. The amend route changes a waiting task's text and acceptance lines; read the record back and compare the patch. An archive reason that says `replaced by <full id>` moves the waiting dependents itself.
- 2026-12-30 (First Failure): a build with no merge verdict is not on anyone's list just because it is finished. Whether the verifier or checker has looked at it is in their ledgers under `~/.local/state/pipeline-ops/` (verifier-ledger.jsonl, checker-ledger.jsonl), searched by the task number. Before blaming a patch for a size-ratchet failure, run the same test on master: it can be red there already.
- 2026-12-30 (First Failure chat, session e3d67ffa): reading a change to claim or lease code, also walk every periodic writer against the new state: a node heartbeat listed an old blocked copy and took a fresh lease back, which reading the claim path alone missed. Check how many ids the list really carries before saying how likely it is. A helper that catches its own error and exits 0 needs its stderr read on success too. An unfit patch that is already built and waiting to merge gets a replacement task (a follow-up would need the unfit build merged first); a needs-work sent as source chat is stored as the owner's decision, so a patch writer records none.
- 2026-12-30 (First Failure chat, session e3d67ffa): to check a build against the patch that was read, apply the patch to the merge base in a temporary index (GIT_INDEX_FILE and a scratch GIT_OBJECT_DIRECTORY with the repo's objects as alternate), write the tree and diff it with the branch head. A chat writes FIT or NOT FIT with the head; only the terminal records a merge verdict (terminal rule, 2026-12-30T23:33Z).
- 2026-12-31 (First Failure chat): the amend route refuses an adhoc-shaped task in needs-clarification (400, record unchanged) unless the same body also carries causeFixed with what was fixed; then it amends and sends it back to adhoc. Do not use /answer for this: it records a human decision.
- 2026-12-31 (First Failure chat): a claim from the dispatch queue has no lease row: look in ~/.local/state/agent-manager/dispatch-queue.json (claimedBy) and the record's leasedTo, not claim-ledger.json or nodes/leases.json. A node holds such a claim for as long as the record sits in its node-outbox.
- 2026-12-31 (First Failure chat): a size-limited disk walk over many repos can pass the 200 s foreground limit on the primary node's disk; start name checks with one os.scandir pass per named folder at a small depth, not one walk per project plus extras.
- 2026-12-31 (First Failure chat): who decided what on a branch over time is in the task record's history (stage branch-verdict, the source in brackets), not only in queue/branch-verdicts.json, which keeps one row per head. Read it before repeating someone's account of which verdict replaced which.
- 2026-12-31 (First Failure chat): the dashboard's .venv has no pytest: run its test files with `python -m unittest <module>` from python/dashboard. Branch verdicts with source 'worker' come from several workers; only the start of the first reason tells them apart (tests-and-conflict check 'Automated check (...', 'Merge-ready checker worker', 'Needs-Work worker (merge decision)').

## Automated
- 2026-12-04: lane feeder, 5-minute wake loop, one-task cloud pins, merge_carry bypass -> overseer FF-13/FF-14/FF-23, merge loop.
- 2026-12-06: keeping managed-features.txt by hand -> Feature Forge order (file-next reads order.json, merged 12-12).
- 2026-12-12: path-based protected-code stops removed from the checker (FF-8) with a self-test and auto-revert; the owner's yes for gate code is now kept by the rule above, not by the checker.
- 2026-12-22 (session fdf09a): I started two one-task lanes above the 3-lane dial without the owner's yes. The Lanes rule (a switch on needs the owner's yes each time) covers it: next time name the lane and its cost in chat, wait for the yes, then start.
- 2026-12-22 (owner, session fdf09a): a blocked decision that only a stated order or pin can settle goes to the dev manager at once, not to the owner and not left for hours. For a dated ordering read the order backup of that date in the work folder; do not match by title (a title match pinned the wrong feature). The requeue field causeFixed is cut at 600 characters: re-read the record after sending an answer.
- 2026-12-22 (session fdf09a): before saying a record is missing, look in queue/drafting/<lane>/ too (find with -maxdepth 3). A search without it produced a false premium fault that used several drafts.
- 2026-12-23 (session 6e8fe338): moving an entry up does nothing when its first piece is stuck: after every priority change, look up each `task:` id of the entry in the queue folders and read why a blocked or needs-clarification one stopped. Two handler pieces had waited over a day on facts that exist in another repo (a request list, a skill file); the cure was the amend route with the shapes written into the text and one piece with its files named. Check first whether another terminal has already amended the task (last history line `amended`).
- 2026-12-24 (owner): "We don't do hand carries anymore now that the critical lanes are working." Do not offer one: file the fix premium with the proof and the exact change, ask for critical, let the lane build it, then merge_ready.sh. The critical route reads `by` (not setBy); the owner's yes for that item is still needed.
- 2026-12-24 (session 6e8fe338): merge_ready.sh can answer REFUSED 'not on the Unmerged Branches list' while its scan passed the 30 s limit under load. Scan again until one finishes, then ask once more; the recorded verdict also lets the system's merger do it. Never force. A needs-clarification adhoc task: amend is refused with 400, so answer it first, then amend it at once in adhoc/, and re-read the text.
- 2026-12-24 (session 6e8fe338): merge_ready.sh runs the tests in a scratch worktree without .venv: give python as the full path of the core checkout's .venv, else it ends 'NOT READY ... (test exit 127)', which is the command, not the branch.
- 2026-12-30 (First Failure): a hold that is written only in a task's text or in a questions file does not stop the merge loop: a guard change whose text said it waits for the owner's yes was merged anyway. When a change must wait, tell the terminal that releases merges, with the task id, at filing, and check the branch on main before relying on the wait.
- 2026-12-30 (First Failure): before writing a patch, search the repo for the mechanism that already does the job. A repair that dropped settings keys by hand was read not fit because the existing environment loader already handed a replacement process the plain environment. A loader like that also changes what code reading process.env directly sees: check those readers.
- 2026-12-30 (First Failure): nothing in the merge path reads a task's wait for the owner's yes. Until that is built, protect a built one with a hold verdict on its head whose reason starts 'OWNER YES:', and say it is a protective hold, not the owner's answer. To correct an unclaimed pending task use POST /api/task/pending/<id>/amend with rawText, acceptanceCriteria and reason, then read it back.
- 2026-12-31 (First Failure): the task archive route does not search queue/derived, so it answers 404 for a derived record. There is no retirement by that route until that is fixed: leave it, say so, and do not move or delete the file.
- 2026-12-31 (First Failure): fix filed for the derived-record archive refusal: task 1798675432185. Once merged and the dashboard restarted, trim the line above.
- 2026-12-31 (First Failure chat): under heavy disk load (/proc/pressure/io avg60 over 90) a boxed test file that makes SQLite or git files can be killed by its time limit after a few tests. Give the test a temp folder in memory (env TMPDIR=<mktemp -d under /dev/shm>, remove it after): the same file then ran in one second. The box wrapper's env -i drops TMPDIR, so set it in the command after the wrapper.
- 2026-12-31 (First Failure chat): before reading a held branch, check the change is not already on the main branch under a replacement task (compare the added and removed lines); one held for a day was already merged, and merging it would have added the entry twice.
- 2026-12-31 (First Failure chat): amending a BLOCKED or needs-clarification task through the dashboard route also requeues it (pending and adhoc amends do not). When a job says requeue nothing, write the request body to a file and leave the send to the terminal.
- 2026-12-31 (First Failure chat): to find merges that skipped a requested reading, scan done records merged that day for reader-request wording before the first code fence, then keep those whose only branch verdict is the worker's and that have no reader note; three were found that a hand-made list had missed. Before reading one, check your own cases file: you may have written it, and then another chat reads it.
- 2026-12-31 (session a92df099): a fully ticked feature can stay on the critical list because one ticked item names a task whose build was replaced: done, but never merged. Look up mergedAt of every task its checklist names before asking the owner to clear it (fix 1798761681007; afterwards `critical-state.js status` names the keeper as keptBy). merge_ready.sh needs the FULL path of the repo. A merge that fails on a test file the build does not touch: run that file on clean main first and say so in the reason.
- 2027-01-01 (session a92df099): a feature stuck on a "design question" can really lack its starting piece. Entry "every file reachable..." (Feature Forge #1): FF-29 to FF-32 are ticked and their modules are on master, but no production code calls writeMachinePages or refreshFolderPage, so the machine index never runs; FF-33's card question, its blocked write-path step (...1798124123953-4) and FF-31's last step all wait for that caller. Before answering a parked question, grep for the callers of the modules the earlier items built.
- 2027-01-01 (session a92df099): a merge is not live in a worker that is always busy: a lingering drain compares its code only when it runs out of work (src/trigger.js listen()). After a merge that changes a drain, compare the process start time with the merge; if older, `kill -TERM <exact pid>` (it finishes the branch in hand) and run its trigger (`node bin/verify-trigger.js`). Then look for the new behaviour in real ledger rows before saying it is live. Until the fix filed that day is merged.
- 2027-01-01 (session a92df099): a merged change to what a test run receives (src/test-env.js) stopped the merge checker on every machine for ten hours: systemd-run --user needs XDG_RUNTIME_DIR, and the probe used the full environment so it still said yes. The touched tests were green; three tests of OTHER files were red on main. Before merging a change to shared runner, environment or sandbox code, run the tests of every file that uses it, and afterwards look for a clean row in checker-ledger.jsonl (trialOn without fallback, or trial.ran true). "The test run exited 1 and named no failing test" on several repos at once is the checker's fault, not the branches'. The broken checker cannot test its own repair: merge that through merge_ready.sh.
