# Pipeline working notes (kept lessons from feature-manager, grouped; dates are when learned)

Failure-investigation traps are in the `failure-reading` skill. Full dated originals: `../archive/2026-12-21/`.

## Merging
- `merge_ready.sh`: flags come FIRST (`--reason "..." <repo> <base> <words> <diff|-> <test words>`); call it as `bash ~/.claude/skills/feature-manager/scripts/merge_ready.sh ...` with no env prefix (that is what the allow rule matches; use `--check-only`). Words match the branch NAME (hyphenated). Test command as separate words, never one quoted string (exit 127). A 500-character reason is cut.
- Base branch: take it from origin/HEAD, then main, then master; some repos hold a stray main.
- First run after a new verdict or push is often refused (listing lag): kick `GET /api/git/unmerged-branches?projects=all&kick=1` or `POST /api/git/unmerged-branches/scan-project?project=<repoRoot>`, wait for the row, run once more. The verdict route can answer 200 `succeeded:false` for an older head. A dropped connection or timeout often merged anyway: check the base, do not resend by hand.
- "0 remote agent branches contain <words>" usually means it is already merged: `git log origin/<base>`.
- Tests: with known base failures, compare on a clean detached worktree; skip by full test name (`"--test-skip-pattern=<name>"` is a regex over names; a short word skips many) and put the names in `--reason`. Python repos need their own venv interpreter by absolute path. Rust: `cargo test --offline --manifest-path <crate>/Cargo.toml` with absolute cargo and `--tests`. Slow DB tests: TMPDIR under /dev/shm (but a sandbox hides /dev). A temp HOME breaks scripts that need machine values unless they are provided.
- Never put `spawn(`, `exec(`, `process.exit(` or the words git push / git merge on an added line in checker code: its risky-line detector flags them.
- Verdicts: the verifier's rows are in verifier-ledger.jsonl; the checker reads only branches the verifier marked merge (checker-ledger.jsonl). A hold stays until a later merge verdict. A verifier needs-work ("touches no test") lets defect-readmit delete the branch and requeue the record about an hour later: record a hold at once, and read the verdict before assuming a branch is mergeable. A checker row is not re-evaluated when rules change. RECORD-MERGE does not prove mutants ran. Repeated RECHECK "no trial-merge facts" rows mean a fix is waiting.
- The checker answers NOT-READY above 1500 added lines; a whole-hub carry needs the owner's words.
- A dashboard reload from merging python/dashboard/routes can kill the merge request before the push: check origin and reflog; the merge loop retries.
- Built is not wired: before merging or ticking, read the branch against the item's ACCEPTANCE (grep "placeholder", "for now"), find an importer outside tests, check toggles are read by the code that acts, and browser-check a UI against live data, not only fixtures.
- A carry's hand-over that must not merge: do not push it until the answer is in; the loop merges within minutes.

## Records, hubs, archiving
- Archive route: `POST /api/task/<state-folder>/<id>/archive?project=<repoRoot>` with a reason; refused while a lane or reviewer holds it, or it also sits in done/. Archiving as abandoned releases dependents at once: archive a record others dependOn only AFTER its replacement merges. Feature Forge then shows "lost work" with Refile: never press Refile (duplicate); Mark done with the merge commit.
- Archiving or ticking can make file-next file the entry's next item at once: read which items lose their last dependency first; hold a not-yet-true one with "Milestone 1: out".
- Retire a hub: `POST /api/hub/<id>/retire?project=` (child hubs first), then a discard verdict on its branch at once; say which pieces the replacement does not cover. A hub piece applied but pending-merge never releases dependents: `node src/dependency-release.js <pipelineDir> --repo <repo> <depId>`; the one rule is `dependencyReleased`, require it, never copy it.
- Corrective hub piece: `node src/hub-add-piece.js <hub id> --pipeline-dir <dir> --title ... --prompt-context-file ... --files ... [--before <piece>]` (anchor adhoc or pending; requeue a blocked anchor first), then check the later piece's dependsOn. Trial-merge a whole hub and run the whole suite against a clean base before calling it ready.
- A stranded draft (lane heartbeat names another task): `reclaim-orphaned-drafts.js --borrowed <lane> <id>` (env from `pool-projects.js --env-args`).
- Premium: `POST /api/task-anywhere/<id>/premium-priority?project=<repoRoot>` `{"enabled":true|false}`; a body without `enabled` SETS it. Read the record back.
- `blocks` can only be set when a friction task is filed (plain task ids). Read the SIGHTED line: the dedupe gate can match an unrelated task, and then nothing was filed.
- A pipeline whose task-domains.json has no `adhoc` key never claims items: `scripts/ensure-task-domains.sh <pipeline dir>`.
- File can create two records; check every state folder, archive the untracked duplicate.
- A File item goes into the ENTRY's repo, not its 'Repo:' line: one repo per entry/item. Earlier items file first: an item needing another must say `deps: FF-n`; "run it once after X" with empty deps is filed and drafted blind.
- A piece split into a stacked hub ticks only when all pieces are in: report pieces done of total. An "open" number of ready/stuck tasks must run every claim gate, not only dependencies.

## Lanes, gateways, the model
- `POST /api/instances/<lane>/assign-task` on a running lane CANCELS its task; pin-task is for a lane that is off. Restart lanes only when the heartbeat shows idle. `/stop-task` {taskId, archive} stops one task the owner named.
- After a capacity change MEASURE drafts and calls per hour (gateway spend-ledger); an old cloud-dial count silently holds lanes (`POST /api/cloud-dial {"count":N}`).
- "waiting on <task> until a lane frees up (park N)" means the act did nothing; read the `overseer: parked {...reason}` line above. Leftover pinnedWorker stamps with no pin record make lanes look busy (`src/pinned-lane.js unpin`, save a copy).
- A lane can claim a task while something else is replacing it: check drafting/ and review/ right before archiving.
- A lane-scoped limit (lanes.json `projects`, `raisedFromPrefix`) is bypassed by pins; check the real claim path.
- Every review refused with ECONNREFUSED 11434 = model server down: skill `gpu-crash-recovery`. Reviews run on the primary node only; an enabled cloud lane takes queued reviews.
- Model jobs at the lowest class wait long under load: measure wall time per item before estimating. A batch caller passes a lease class and lock key. A hung run whose sockets are all CLOSE-WAIT is yours to stop by exact pid; no sockets means it is waiting its turn.

## Merged to live, restarts, nodes
- Feature Forge plugin name is `featureforge`; `GET /api/plugins` shows restartNeeded. Plugins and watchdog-spawned jobs keep old env and code until restarted. A systemd unit edit is live only after that unit restarts (compare file mtime with process start; take the pid from `systemctl --user show <unit> -p MainPID`).
- Watchdog: `scripts/restart_watchdog.py` (standing yes after a queue-watcher.sh merge). `restart_drain.sh` wants the node process pid; "no new drain" can mean the old one is finishing. An old heartbeat can be a long round; triggers do not run meanwhile.
- A new worker is not live until registered (plugins.json watchdogScripts, gitignored) and it has written a beat or state file. A trigger must log why it did not act.
- Before restarting the chat plugin check no session is busy (a waiting turn goes blank). Before restarting the primary node or services, list running carries and reviews and say what is lost. After a reboot nothing promises to come back by itself (skill `session-startup`).
- Node code needs deploying after a merge (registry unit, node publish, unit restarts). A node's finished draft refused 409 'no original record' means its pipeline is missing from the registry's pipeline list. Read a node task on both sides (leases.json, node journal, worklog) before saying unclaimed. Check log mtimes before reading a tail as "now". On a node, `dash.sh health` checks localhost: curl `{DASHBOARD_REMOTE}/` instead.

## Feature Forge page
- Screenshot before each click: panes scroll inside themselves and buttons move; an item's buttons sit directly above the NEXT item's header. Confirm the header path before Mark done; reason at most 120 characters, no word ending in a colon; verify `- [x]` on disk. Search finds results in the right pane. Item titles at most 120 characters.
- Items can be added while the page times out: read checklist.md before resending.
- Without a browser, the owner's 2026-12-17 exception allows the page's own routes for entries and items (still no Grill or File); check `list_connected_browsers` first and report it as a workaround. A long-stream-saturated browser pool can make the tab time out while curl is fast.
- Check named file paths of an item against `git ls-files` of its repo before a critical item runs.

## Working with other sessions and agents
- A peer's relayed yes is not the owner's word; quote the owner exactly and label your own recommendations. An idle peer may be behind a locked screen; watch its reply file, do not poll. Standing queue: `peer-standing-queue.md`.
- Before building something, ask other terminals whether they are on it. A sub-agent may refuse instructions added later: put everything in the first brief (no time limits, foreground runs, one report, no queue edits, no recursive search). Re-verify its claims. A scratch worktree is removed only by the exact name you made; pass absolute paths to `git worktree add`.
- When the owner splits work to a new terminal, hand over every merge step so two sessions never record verdicts.

## Skills repo
- skill_commit "Could not apply": fetch, rebase, keep both lines, continue, then commit a real edit so it pushes. Edit and commit in one command (uncommitted edits are stashed by the dirty-clone quarantine).

## Hung merge checker (2026-12-22, session 94ddf622)
- Sign: merge-verdict branches pile up, the checker and merger ledgers stop, a trial-supervise process is hours old. A test that polls keeps moving I/O, so the output-or-I/O rule never ends it.
- restart_drain.sh only asks: it waits for the current run, which never ends. Stopping the hung test needs the owner's yes; stop the leaf process by exact pid and the drain carries on.
- CHECKER_TRIAL_TIMEOUT_MS in the checker.env settings file is a hard limit per trial command, off unless set; the owner set it to one hour on 2026-12-22.
- src/gpu-arbiter.test.js hung on main (a child waiting on acquire): leave it out of a trial command and say so until its fix merges.
- A finished, approved step that never merged stalls every piece chained behind it: follow dependsOn to the first unmerged one.

- 2026-12-22 (critical-slots session fdf09a): assign-task on the Workers tab writes only the pinnedWorker field on the task. dispatch_claim_tick in scripts/local-worker.sh returns early only when a pin FILE exists in pinned-lanes, so an assigned task waits while its lane takes dispatch entries (2,791 queued). Filed premium (task adhoc-a-task-assigned-to-a-running-lane-...-1797935537033). Workaround that worked: POST /api/unpin-task clears the stamp and the next lane claims it.
- 2026-12-22: POST /api/pin-task refuses a lane that is on, and a project label that is not in projects.json (pass the repo path). For a lane that is on, the one-task route is node src/one-shot-lane.js start <taskId> <model> --project <repo>. It needs the lane environment (MODEL_URL, taken from the running lane's process environ) or it ends at once with "MODEL_URL must be set". It also refuses a task not in pending/.
- 2026-12-22: requeue of a blocked piece takes a feedback text (POST /api/task/blocked/<id>/requeue with project and feedback). Name the tests the reviewer said were missing; without the correction the same block returned.
- 2026-12-22: scripts/record_verdict.py prints 'verdict recorded' also when the route only PARKED it (answer has pending:true, branch not on the list): the verdict is then not in branch-verdicts.json and not enforced. Read it back from the store before saying it is recorded.

## Critical slots, learned 2026-12-22
- The local card is idle while jobs wait and nobody holds the flock (`grep <lock inode> /proc/locks` is empty): print the tickets in the single-flight queue folder with their content (the rank). The node copy serves the lowest rank first, the shell copy the oldest, so they can wait for each other until the 600 s limit. Fix task 1797979015702; after it merges, count the gaps in the model server log again.
- A task pinned first that no cloud lane takes ('is not claimable by this lane'): run `src/next-claimable-task.js <pending folder> <lane>` for a cloud and a local lane. Over the cloud pass cap only a local lane or an explicit lane assignment (`POST /api/instances/<lane>/assign-task`) can take it. Check the lane is idle first: the route stops what it is running.
- Never write 'and any other site you find' in a task: each split is rejected for not covering it. Find the sites first; when there are many, ask for one listener instead of a change in every writer.
- A chain step whose acceptance criterion names a file outside its file list fails every review. A re-review cannot help; requeue with the file allowed.
- A branch on hold 'conflicts with 1 other open branch': look up that branch's task; when it was judged needs-work and replaced, record the merge verdict with that reason.
- The claim-repeat guard counts claims, not results: a task with finished drafts and reviews can be blocked as 'no result'. Read the history before believing it.
- Before replacing a chat `hold` with a merge verdict, read who set it and why. A hold set because the owner must decide (gate code, money, review dispatch) stays until the owner answers; bring all such holds to the owner in one list, each with what it does, test result and a recommendation, so critical slots do not wait on several rounds.
- `blockedReason` can say 'the draft is empty' while `rawDiff` holds a full diff: read the last history entries for the real refusal before requeueing.
- Refused on P-2 with a skipped plan: ask for the tests in an existing test file under tests/ and a closing 'Principles' line with the reason for the language. The review rule does not count `test_*.py` outside a tests folder as a test.
- `merge_ready.sh` refused with 'the pipeline is mid-apply' leaves its merge verdict recorded: check that an apply really runs, then run it once more later.
- A trial-merge check stopped by a time limit leaves its worktree in the tmp-tests folder: remove your own by pid and creation time. Under heavy load run the check in the background instead.
- Merges refused as 'mid-apply' with no apply-task.sh running: a drafting lane holds the machine-wide apply lock, because every shell command of a draft runs inside it. Look only at the drafting processes' fdinfo for the lock's inode (a scan of all of /proc takes minutes). Fix task 1797982154953; until it is live, run `merge_ready.sh` again rather than waiting for the loop.
- A chain step whose first piece merges is free but not first: pin the next step the moment the merge event arrives.
- A 'CHECK FIRST' question in a task must be answerable from the files the lane may read. Look the answer up yourself and put it in the task as a fact; a lane that writes 'not verified' is refused.
- Requeue answered 409 'same underlying problem': send `causeFixed` (what changed since, under 600 characters) together with `feedback`. The overseer may take the task within a minute of the block, so check it is still in blocked first.
- Lane assignment for another project's task needs `project` = the label in projects.json.
- 2026-12-22 (session d770a02d): a restarted watchdog starts a NEW background listener only when its pass reaches the start line, and slow sweeps run one after another before it (more than 11 minutes seen). After a restart check the listener's lock file and log exist before calling it live; put a new listener's start line before the sweeps.
- 2026-12-22 (session d770a02d): a blocked record can say "requeued as continuation 1/2" and still sit in blocked/. Read the folder, not the message. When the answers to a task changed its scope, the requeue text must say "write a new plan": a retry seeds from the old plan and builds the parts that were ruled out.

- 2026-12-23 (session d770a02d): a critical slot can free itself: read critical-slot-changes.log before asking the owner to clear one.
- 2026-12-23 (session d770a02d): "REFUSED: verdict is None" from a merge means the dashboard branch list is old; wait for the next scan and ask once more, do not resend.
- 2026-12-23 (session d770a02d): the automatic branch check runs only touched tests: read the whole diff too. One branch passed it (5 of 5) while deleting nine existing tests of the same file.
- 2026-12-23 (session d770a02d): do not put several fixes in one build: six in one filled the context and ended in needs-clarification; file them as separate tasks and chain with dependsOn.
- 2026-12-23 (session d770a02d): "REFUSED: verdict is hold from worker" (or "merge from worker") right after recording your own verdict is the same stale list. In GET /api/git/unmerged-branches?projects=all the fields `verdict` and `source` are separate; when `source` is `chat` and `verdict` is `merge`, ask once more.
- 2026-12-23 (session d770a02d): the overseer re-grounds a parked needs-clarification task by itself and sends it out at its OLD size. When part of a parked task moves into other tasks, amend its text at once, not when the others merge.
- 2026-12-23 (session d770a02d): a helper script in the scratchpad must not have a Python module's name (a local re.py broke every json import when run from there).
- 2026-12-23: auto mode refuses a script that merges a list unattended or in the background. Merge one branch at a time with merge_ready.sh in the foreground, on the owner's yes; do not look for another route.
- 2026-12-23 (session d770a02d): a correction only in the feedback loses against the task text. A second reader's two fixes were not built because the text still said "finished change: commit X"; the lane rebuilt X and it passed review. Replace the whole text (amend), then read the record to see it stuck: an amend can be lost while a task moves to pending.
- 2026-12-23 (session d770a02d): an archived dependency counts as finished. Ask the rule (node src/dependency-release.js <pipeline dir> <ids>) before calling a task blocked by one; a task that waits may just be unpinned behind its pinned parent. Pin the first unbuilt step, not only the last.
- 2026-12-23 (session d770a02d): the text a split writes can name functions, arguments and files that do not exist. Before pinning a split piece, check each name in its shared contract with git grep on main and rewrite the text against the real modules.
- 2026-12-23 (session d770a02d): a file that only a kept commit creates must be written as create `path` in the task text, else the draft stops for a missing file. Test the text with extractForbiddenPaths (src/adhoc-diff-sanity.js): a plan heading can be misread as a ban.
- 2026-12-23 (session d770a02d): a lane that is "drafting" for hours may hang in a test: look at the process tree under its worker and at /proc/<pid>/io over 30 s. A few bytes on a timer keep it from being ended as stuck.
- 2026-12-23 (session d770a02d): before sending a rewritten task text, run it through both checks that stop a draft early: detectStaleDecomposePremise (src/decompose-premise-check.js) and extractForbiddenPaths (src/adhoc-diff-sanity.js). A made-up file name from a test fixture was read as a missing file.
- 2026-12-23 (session d770a02d): a new text does not replace promptContext.acceptanceCriteria of a split piece: the reviewer still judges by the old list. Until task 1797995609859 is merged, read that list and make the text satisfy it line by line.
- 2026-12-23 (session d770a02d): a change that adds an error path needs its P-4 answer in the task text (each failure state, who responds, by when); the principle review refuses a right diff whose plan does not cite P-4.
- 2026-12-23 (session d770a02d): the merge checker and a lane can both show two test summaries for one file when a test runs the suite again inside itself; prove such a file yourself and take it off the draft.
- 2026-12-23 (session d770a02d): before rewriting a stuck task, look for the check that already does most of it: a task that failed nine times asked for a new check with its own second question; src/local-draft.js already asked once more for another miss, so the work became one rule in an existing function and one prompt sentence.
- 2026-12-23 (session d770a02d): a task that ran out of context while searching a large file needs the exact function and the exact line text in its task text, not a grep hint.
- 2026-12-23 (session d770a02d): after two chat verdict tries with "verdict is merge from worker", wait until the unmerged-branches list shows source chat, then ask once (it took 2 to 4 minutes).
- 2026-12-23 (session d770a02d): when two branches of one chain add the same new test file, the second stops at apply with "already exists": prepare one commit on current main with both sets of tests and send that.
- 2026-12-23 (session d770a02d): a repair of a route that writes first and refuses later: test the refusals too, by comparing the file bytes before and after.
- 2026-12-23 (session d770a02d): a closing text that says "was already in the working tree" or a diff with the same thing twice points to the extra pass before review (a new conversation, not told of its own edits; fix ...1798028402418). Proof: the record's draftAttempts[].tiers[].toolCalls.calls repeats the first edits. Take the diff from the last attempt's rawDiff, remove the double, keep it as a commit.
- 2026-12-23 (session d770a02d): an automatic requeue clears rawDiff and draftAttempts within minutes of a refusal: save the diff in the same step in which you read the refusal.
- 2026-12-23 (session d770a02d): list every new file in a task text as "create `path`" (never only on the Files: line), or the plan stops with "cites missing-file target".
- 2026-12-23 (session d770a02d): a piece that is split or refused again and again with an invented framework: check first that the code it must change is in the repo it is filed in (the "serial watchdog pass" item sat in pipeline-ops, the loop is agent-manager scripts/queue-watcher.sh). Then have one helper scope it from the code and the timing logs (watchdog-logs, lines "sweep X took Ns") into small exact tasks, and reuse open records for them.
- 2026-12-23 (session d770a02d): a reviewer may judge the file on main instead of the diff: say in the task text that main has the old source until the merge.
- 2026-12-23 (session d770a02d): quote test names in a task text exactly as they stand in the kept commit, or the builder renames the tests and its quoted run no longer matches.
- 2026-12-23 (session d770a02d): a plan can write its own acceptance check that counts a name with `grep -c` and so counts the comment line too; the lane then parks with a "design question". Check the commit, answer from the code with a corrected check that counts only the call line, and name such a check in the task text yourself.
- 2026-12-23 (session d770a02d): before a merge of safety-check code, open the second reader's own report and check that it names THIS branch; a summary once turned "land the sibling before it" into "agreed". Note verdicts as branch, commit, verdict.
- 2026-12-23 (session d770a02d): a requeue through the done route or a clarification answer clears priorRejectionFeedback, and the size check then may split finished work (it skips only tasks refused before). Resend finished work from blocked, where the feedback stays.
- 2026-12-23 (session d770a02d): a pinned number 1 task that nobody claims: look for "dispatch queue lock busy" in watchdog-logs/local-worker-<lane>.log; the lane then falls back to the folder order and passes the head of the queue by (filed premium). A lane that is reviewing also claims no draft until the review ends.
- 2026-12-23 (session d770a02d): a task text for a lane never names the main clone's Python environment: a build sees only the copy in its own worktree. Write the path relative to where the test runs (from python/dashboard: `../../.venv/bin/python`), and say no system python.
- 2026-12-23 (session d770a02d): any task text that adds a file, a script or test included, answers P-2 in one line (why the file is needed, what existing place was considered), or the review sends finished work back.
- 2026-12-23 (session d770a02d): the first pass of a new event listener reads the whole old journal: many "record-missing" lines at its first start are old stalls whose tasks moved on, not a fault. Judge it by the first event after the start.
- 2026-12-23 (session d770a02d): a constant named MAX_, LIMIT_ or TIMEOUT_ in a change needs a P-9 line in the task text with the source of the number (the owner, or the existing constant it repeats). No source means the limit goes out.
- 2026-12-23 (session d770a02d): before sending finished code back, check it against the OLD acceptance list too: the reviewer still judges by it. Add what is missing and say in the text which numbers changed.
