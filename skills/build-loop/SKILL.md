---
name: build-loop
description: Drive an agent-manager task from placed to MERGED on a 1-minute loop. Each tick runs one read-only status check (scripts/task_status.py: queue stage, branch, branch verdict, merged or not), then does at most one thing, then schedules the next tick 60 seconds out. It REPAIRS the task when it lands in hold, needs-work, blocked or needs-clarification (max 3 attempts), and when the branch reaches verdict merge it runs /check-merge-ready-task and, only if that answers READY, merges that one branch through the dashboard's merge route (scripts/merge_branch.py) and proves it landed. It never discards, never force-merges, never pushes. Use when the owner says "/build-loop <task>", "babysit this task", "take it all the way to merged", or after placing a task carried with act-as-local-agent.
parents: [Developer]
---

# Build loop

A task you carried (or any agent-manager task) is only done when its branch is **merged**. This loop watches the task, one minute at a time, repairs it when the pipeline or the verifier stops it, and finishes the job: it merges the branch once `/check-merge-ready-task` has independently said READY. It is the "what happens after Place" half of `act-as-local-agent`.

**Owner authorization (2026-11-04):** the owner asked for this loop to be able to merge so a whole build can complete. That permission is exactly this: the branch of the task this loop was started for, after a READY from `/check-merge-ready-task`, by the dashboard's own merge route. It does not extend to anything else.

Invocation: `/build-loop <task id fragment> [<fragment> ...]`  (a fragment of the task id is enough; the script finds it). Optional words after the fragment are notes for you (what the task is, where its scratch record and worktree are).

## Hard limits (always)

- **Merging is allowed only as described in "Merging" below**: the task's own branch, a READY from `/check-merge-ready-task` for the current head sha, one request to the dashboard's merge route (plus up to TWO retries of the same request, each after a transient failure that changed nothing on origin: a GitHub push error or the apply-lock 409 'the pipeline is mid-apply right now'; owner-approved 2026-11-04, retries raised from one to two the same day, see Merging step 3), never `force`. Anything else that would merge, and every **discard**, **branch deletion** and **push** stays the owner's. So does a **restart** of anything, EXCEPT the restarts a merge needs to take effect, which this loop does itself and at once (owner rule 2026-11-04, see "Make the merge live").
- **You never hand-edit or move a record in a live queue** (`queue/approved`, `blocked`, ...). Repairs go through the pipeline's own mechanisms (a new real task, the apply-retry mechanism, the operator routes) or through the owner.
- If the auto-mode classifier or the dashboard **refuses** the merge, stop. Do not try another route, another tool or `gh`. Report what was refused and let the owner click Merge.
- One tick = **at most one action**. Never start a second test run or review while one of yours is running (`pgrep -af` first).
- Do not repair more than **3 times** per task. The third failure: stop, report, ask.
- Class, not instance: if the same failure shape hits twice, say so and propose the mechanism fix instead of repairing it a third time by hand (see "Process improvement").

## Default for stepping in: act as the local agent (owner rule 2026-11-04)

Whenever this loop does CHANGE work itself instead of waiting for the pipeline (a repair, a re-apply, a fix for a blocked review, a hand-carried stage, a rebuilt branch), it does it with **`/act-as-local-agent`** (Skill tool), as a real agent-manager task record in a scratch pipeline: orient, the step-2b decompose check, plan, implement in a worktree, the real `review-task.js`, place the approved record, confirm. One task per distinct fix. This is the default for every build run under this loop **unless the invocation says otherwise** (words like "no act-as-local-agent", "direct", "just push it" in the arguments); say in the tick report when you used an exception and why.

- This replaces nothing in the Hard limits: a record is still never hand-edited or moved in a live queue, and nothing is pushed, discarded or restarted outside what "Merging", "Make the merge live" and "Close out superseded records" allow.
- Verification is not change work: `/check-merge-ready-task` stays what the loop runs itself when a verifier is late or a hold needs checking. Waiting is not stepping in either.
- Stage stops: `act-as-local-agent` stops for the owner between stages. Under this loop the stops are skipped only when the invocation says so ("skip the stage stops"); otherwise report the stage and continue next tick.
- Record where each carried task stands in the loop's state (`loop_state.py set <fragment> carry "<task id> <stage>"`) so the next tick resumes the right stage, and never carry two tasks at once.

### Build every unlocked step by hand, at once (owner rule 2026-11-04)

The loop exists to get the GOAL built, not to watch a queue. When the goal is a hub (several pieces on one chain), **each piece is built by hand with `/act-as-local-agent` the moment it is unlocked** (piece 1 immediately; piece N+1 as soon as piece N is applied, or at once from the hub branch tip if the chain allows). Do not wait for a lane to claim it, and do not stop to ask whether to take it. A piece that no lane has claimed after **one tick** (2 min at most) is carried by hand; unclaimed work that sits "pending" is exactly the case this rule is for (2026-11-04: HUB0339 piece 1 sat 78 min while the loop waited and asked).

- Taking the piece's record out of the live queue to carry it is NOT forbidden under this rule: the owner authorised it by writing this rule. Do it only through the sanctioned hold: `AGENT_MANAGER_PIPELINE_DIR=<pipeline dir> node <hub-tasks repo>/scripts/carry-hold.js hold <taskId> <who>` BEFORE the record leaves the queue, then carry it in a scratch pipeline, and put the approved record back through `queue/approved/`. Never hand-edit the original in place, never touch any other record, never reorder the queue or set premium to make a lane take it.
- If a lane claims the piece first, stop carrying it and let the pipeline finish it.
- Asking the owner is for real decisions (design, discard, anything outside these limits), never for permission to do the next step of the goal. A tick that ends with "waiting for the owner" while an unlocked piece exists is a failure of this loop.

## Say when the loop is active (owner rule 2026-11-04)

While this loop is active, END EVERY RESPONSE you give with one status line, whatever the response is about (a tick report, an answer to an unrelated question, a tool-result follow-up):

`Build loop: ACTIVE - <fragment> - <phase>, <minutes in phase> min, tick <n>, next check <clock time>`

- **Active** means: a task this loop watches is not in a terminal phase AND a wake-up is scheduled for it (or you are in the middle of a tick). With several fragments, one line each.
- **When it stops** (terminal phase, repair limit, an unresolved refusal, or you stopped it for the owner) the CLOSING STATEMENT of that response must say so, in words and in the last line: that the loop has stopped, why, that no further check is scheduled, and what the owner does to start it again or what it is waiting for. The last line is `Build loop: STOPPED - <fragment> - <why>` (or `FINISHED - <fragment> - merged`). After that response, no line. Never end a stopping response with the loop's last tick report alone, and never stop quietly (a stop with no word to the owner is the failure this rule exists to prevent).
- Get the numbers from the same `loop_state.py tick` / `glance` output you already read; never guess a phase. If you cannot tell whether a wake-up is still scheduled, say `Build loop: ACTIVE (wake-up unconfirmed)`.
- The line is always the LAST line of the response, after everything else, so it can be found at a glance.

## The tick (every time this skill runs, including on a wake-up)

A wake-up can fire after you already acted or after the owner changed things. Never trust the last tick's story: **re-read the state first.**

1. **Status and timing, one command:** `python3 ~/.claude/skills/build-loop/scripts/loop_state.py tick <fragment>`. It reads the task's phase (`task_status.py`, read-only), keeps a timestamp for every phase change in `~/.local/state/build-loop/<slug>.state.json` (a first tick backfills the phases the record's own history already shows), and prints ONE JSON line: `phase`, `changed`, `previous`, `minutesInPhase`, `ticks`, `repairs`, `notes`, `terminal`. That file IS the loop's state: the scratch record path, the worktree and the branch go in with `loop_state.py set <fragment> <key> <value>` (and `set <fragment> repairs <n>` after each repair). For several fragments run it for each and handle the most urgent one this tick. For the full details of the task (blocked reason, branch verdict, history) run `task_status.py <fragment>`.
2. **Act on the phase** (table below).
3. **Report in one line** (`tick 7: in-review, 4 min, nothing to do`). Say more only when you acted or the phase changed.
4. **Schedule the next tick** with `ScheduleWakeup`: `delaySeconds: 60`, `prompt: "/build-loop <the same arguments>"`, `noop: true` when nothing changed. Do NOT schedule when the phase is terminal or you stopped for the owner. A phase that is stuck for 10 ticks in a row is not terminal: say how long it has been waiting (`minutesInPhase`), once.

## Phase table

| Phase | Meaning | Do |
|---|---|---|
| `not-found` | no record in a live queue | If the loop's notes (`loop_state.py tick` prints them) say the record is still in a scratch pipeline: the carry has not been placed yet, so do the next `act-as-local-agent` stage and stop there for this tick. If it was placed earlier: look for the merge commit (`git log origin/<base> --merges -F --grep=<title start>`); a hit means merged, otherwise ask the owner. |
| `queued`, `approved`, `in-review` | waiting for a lane, the apply loop or a review | Wait, EXCEPT a hub piece or task in `queued` that no lane claimed after one tick: carry it by hand (see "Build every unlocked step by hand"). Over ~15 minutes in `approved`: look for an apply block (git timeout: run the pipeline's own `apply-retry-check` once, see "Blocked"), never move the file. |
| `blocked`, `clarification`, `awaiting-confirm`, `coordinating` | the pipeline stopped | **Repair** (see "Blocked"). |
| `applied` | branch pushed, no verdict yet | Wait for the verifier (usually under 10 minutes). Over 15 minutes: check its drain is running (`pgrep -af 'verify-tick.js --drain'`); if it is not, or it is over 30 minutes, run `/check-merge-ready-task` yourself (it records the chat verdict). |
| `verdict-merge` | the verifier or a person says merge | **Run `/check-merge-ready-task <fragment>`** (use the Skill tool). `READY` -> go to "Merging". `NOT READY` -> it recorded a `needs-work` verdict with the reasons: the next tick is a **repair** (see Needs-work), counted in `repairs`. |
| `verdict-hold` | hold | **Repair** (see "Hold"). |
| `verdict-needs-work` | needs-work | **Repair** (see "Needs-work"). |
| `verdict-discard` | discard | **Terminal.** Report why; ask whether to re-file. Do not re-file on your own. |
| `merged` | in the base | Run "Make the merge live" FIRST, then "Close out superseded records", then (if the build has more pieces, see "A build of several pieces") start the NEXT piece in the same tick instead of reporting; only when the last piece is merged is this **terminal**: remove your worktrees and temp dirs, note it in the project memory file if one exists, report (what you restarted and the proof it is live, plus anything the owner must still do). |
| `branch-gone` | branch deleted, no merge commit | Discarded, or deleted by the defect re-admit sweep. Read the record's history for `requeued` or a redraft, report which, ask. |
| `done-nobranch` | done with no branch (noop, direct to main, recorded) | **Terminal.** Report the outcome. |

## Hold

A `hold` comes from the automated verifier worker or from a person. Read `branchVerdict.reasons` first.

- **"Automated check (touched tests and conflict check only ...)" is not a defect.** The worker never goes beyond hold. Run `/check-merge-ready-task <fragment>`: it does the full verification of THIS branch (trial merge, tests against a clean-base baseline, mutants, reading the change against the ask, a real-data smoke) and records a chat verdict itself (`merge` when READY, `needs-work` with concrete reasons when not). If it answers READY, go straight to "Merging" in the same tick (do not run the check twice). `discard` is never your call: for redundant or false-premise work record `needs-work` saying so and tell the owner.
- If the only objection is "overlaps another open branch on the same files (keep one)", find out which is the older/redundant one. Your verdict goes on yours; tell the owner which to discard.
- A hold with a real reason (waiting for a hub sibling, a prerequisite not merged): say what it waits for and stop repairing; wait or ask.

## Needs-work

Read the reasons, then pick ONE:

1. **Conflicts with the base** (README.md, package.json, a moved line): build a **re-apply**: a new premium task whose branch is current `origin/<base>` plus the same reviewed change with only the conflicting lines redone (carry it with `act-as-local-agent`; the unchanged files must be byte-identical to the reviewed diff, check it; trial-merge before review).
2. **A defect the worker or a person named** (a failing test, a missing test, a surviving mutant, a wrong behavior): build a **repair task**: premium, in a scratch pipeline, whose text says what the defect is and quotes the verdict reasons; branch off current `origin/<base>`, same change plus the fix, tests that fail without the fix, carried with `act-as-local-agent` (real review, place, verify the pushed branch equals your patch). The old branch is left for the owner to discard.
3. **A false alarm from the automated check** (for example "the touched tests ran no test" for a slow suite): verify properly and record a `chat` verdict, which wins over the worker's for that head sha.

After any repair: `loop_state.py set <fragment> repairs <n+1>`, log the friction (`loop_state.py friction ...`, class `check-not-ready`, `test-gap`, `base-moved`, `record-error` or whichever fits, with the minutes it cost), and say which kind of repair it was.

## Blocked / clarification

Read `blockedReason` or `needsClarification`. Known shapes:

- **Review blocked by the fact-check gate** (an ALL_CAPS_UNDERSCORE name in the diff that the task text never mentions): put the name in the task text and re-review. Do not rename around it.
- **A 2-1 reject**: read the dissent, fix what it found (usually a stale or unproven claim in the record), say so on the record, review again. Never argue around a reviewer.
- **Apply blocked by a git timeout** (`git fetch ... timed out`): run the pipeline's own mechanism once, `node src/apply-retry-check.js` from the core checkout with the pool environment (`node src/pool-projects.js --env-args <pipeline dir> <pipeline dir>/instances`), never move the file by hand.
- **Apply blocked by a stale base or a conflict**: that is a re-apply (see Needs-work 1), carried with `/act-as-local-agent` (see the default above).
- Anything else, or if you do not know what the owner would want: stop and ask, quoting the reason.

## Merging

Only from `verdict-merge`, only after `/check-merge-ready-task` answered `READY` **in this tick or the one before it, for the same head sha** (if the sha moved, run the check again).

1. Make sure no merge or apply of yours is already running (`pgrep -af merge_branch`), and that the listing still shows this branch with a current chat/manual `merge`.
2. `python3 ~/.claude/skills/build-loop/scripts/merge_branch.py <branch> <sha> --project <repoRoot>`. The script re-reads the listing, refuses on any mismatch (sha, stale, verdict, conflict), POSTs `{}` to `/api/git/branches/<branch>/merge?project=<repoRoot>` (no `force`), then fetches and proves the branch is an ancestor of the base. It prints `VERIFIED merged into origin/<base>` on success.
   **Stagger (owner request 2026-11-04):** the script takes a machine-wide lock (`~/.local/state/build-loop/merge.lock`) so only one build session merges at a time, waiting up to 5 minutes. Exit 3 / `WAITED` means another session is merging and nothing was sent: do not treat it as a failure, run the same command next tick. It appends one line per run to `~/.local/state/build-loop/merges.jsonl` (lock wait, HTTP status, request seconds, load average, io pressure, heavy processes running): read it with `tail -n 20 merges.jsonl` when merges feel slow.
3. Read the response: `warnings` and `restartNeeded` go into your report word for word (a merge response of `restartNeeded` is a TO-DO for this loop: do it in "Make the merge live" below, in the same tick, without asking). A refusal (409/404/classifier) means stop: report the reason; for a 409 about a hub sibling or an unfinished hub, say which sibling must merge first. Never retry with `force`. A 500 or 503 is not a refusal, and it is NOT yet a failure either: **the script already looks at the remote for you** (`MERGED despite the route answering 503` = merged, exit 0, do not merge again; `NOT MERGED ... retry once` = exit 4, the retry rule below applies). By hand it is: **first look at the remote**, because the push may have landed (2026-11-04: a 503 "took longer than 30 s, may or may not have completed" came after the merge was already on GitHub). `git -C <repoRoot> fetch -q origin`, then `git ls-remote origin refs/heads/<base>` and `git merge-base --is-ancestor <sha> <that head>`:
   - the branch head IS in the remote base: it **merged**. Do not merge again. Treat the task as merged and continue to "Finishing".
   - it is NOT, and the base head is unchanged (a plain push failure, e.g. GitHub `Internal Server Error`): retry the same merge on the next tick, up to **twice** (two retries after the first attempt, three requests in all), and look at the remote again before each retry. A third failure, or any 409/404/classifier refusal other than the apply-lock one below: stop, report, and let the owner click Merge.
   - a 409 whose description is `the pipeline is mid-apply right now -- try again in a few seconds` is the shared apply lock held by ANOTHER apply (2026-11-04: an unrelated uiforge batch held it for seconds): it changed nothing on origin. Wait until no `apply-task` process is running (`pgrep -af apply-task`), then retry on the next tick; it counts toward the two retries. Every other 409 (a hub sibling, an unfinished hub, a conflict) is still a stop.
   - a leftover `refs/remotes/origin/<base>.lock` (0 bytes, no git process in that repo holding it, minutes old) from a timed-out merge makes fetch fail with "unable to update local ref": that is a stale lock. Removing it is a change to a live checkout, so ask the owner first (they approved it once, 2026-11-04). Until then judge "merged" from `ls-remote` and the objects, not from the local ref.
4. Next tick the status script should say `merged`. If the merge landed but the status still says `verdict-merge` after two ticks, say so (a stale listing), and do not merge again.
5. When the merged task was a prerequisite of other pieces, say which pieces are unblocked.

## A build of several pieces (owner rule 2026-11-04: the goal is the whole system)

When the owner's request was to build a system, the unit of "done" is the WHOLE system, not the task whose fragment you were given. One piece merging is a milestone, never a stopping point.

- At the start, write the piece list into the loop state (`loop_state.py set <fragment> notes "pieces: 1 <name> | 2 <name> | 3 <name>"`), from the owner's request and the plan you were given. Update which are merged as they land.
- After each merge (and "Make the merge live"), start the next piece in the same tick with `/act-as-local-agent`. Do not stop to ask "shall I continue", do not report a remaining-pieces question back to the owner. Stop only for what the Hard limits say stops you (a refusal, the repair limit, a design decision that is truly the owner's) and say which piece you stopped at and why.
- A piece that is only a prerequisite found on the way (for example a fix to apply itself) is added to the list, built first, and does not end the build.
- The final report is written when the LAST piece is merged and live, and lists every piece with its merge commit.

## Close out superseded records (owner rule 2026-11-04: automatic)

A merged task often leaves an earlier draft of the SAME work parked in a live queue (a worker's attempt in `needs-clarification`, `blocked` or `awaiting-confirm` that asked a question the build then answered). Right after the merge, look for them (`grep -l <distinctive words of the title> queue/{blocked,needs-clarification,awaiting-confirm}/*`) and archive each one that the merged change supersedes with the dashboard's own route, never by moving the file: `POST /api/task/<state>/<id>/archive?project=<repoRoot>` with a JSON body `{"reason": "Superseded by <merge commit / branch>: <one sentence>"}` (the route stamps disposition `abandoned`). Only records whose work this merge delivered; anything unclear stays and goes in the report. Say in the report which ones were archived.

## Make the merge live (owner rule 2026-11-04: just do it, no permission, no better time)

A merge that changes code the running system has already loaded does nothing until the process is restarted. When a task lands (phase `merged`, or the merge response lists `restartNeeded`), work out which running things load the changed files and restart exactly those, **immediately**. Do not ask, do not wait for the pipeline to be idle, do not offer it as a next step. Report what you did.

1. **Decide what loads what** from the merged diff (`git diff <old base>..<new base> --stat`) and the merge response: `python/dashboard/**` -> the dashboard; `scripts/*.sh`, `src/**` run by lanes, the review runner, the apply loop or the watchdog -> the pipeline; a plugin repo -> that plugin (`restartNeeded` names it). Docs, tests and `.gitignore` need nothing.
2. **Dashboard.** It runs under the Flask reloader and usually reloads itself within seconds of the live checkout changing: first prove it (a changed route or field answers in `curl localhost:7420/...`, or the child `app.py` has a start time after the merge). Only if it did not reload, restart it the way its own pid file and log show.
3. **Pipeline (lanes, review runner, apply loop, watchdog).** Running bash loops keep the code they started with, so they need a real restart through the dashboard's own routes: remember the plugin pids first, `POST /api/pipeline/stop`, wait for the lane scripts to drain (poll `ps`, up to ~5 minutes; never `kill -9` a lane that is working), then `POST /api/pipeline/start` with the status route's `activeRepoRoot`, `includeApply: true`, `skipPush: false`. Stop has been seen to kill Forge plugin servers: compare the plugin pids after and `POST /api/plugins/<name>/ensure-started` for each that died. Starting pre-warms the local model (~100 s): `running: true` with no processes yet is normal.
4. **A plugin** named in `restartNeeded`: use the dashboard's plugin route for it (`ensure-started`, after removing a stale pid file whose pid is dead); only stop it by pid if the route cannot.
4b. **A new worker (trigger plus drain) from `am-loop-builder`** (owner rule 2026-11-04): when the merged task is the LAST piece of such a worker, going live in dry-run is part of this step: fast-forward the plugin's live checkout (`git merge --ff-only`, clean tree first), write `~/.config/pipeline-ops/<name>.env` with `dry-run` (never `on`), back up agent-manager's `plugins.json` to a dated `.bak`, add the plugin entry and its `watchdogScripts`, check it parses, never `POST /api/plugins/add`. Then wait one watchdog tick and prove ONE drain per worker plus `lingering: true`. Flipping to `on` stays the owner's. A drain already running is replaced by the fast-forward; a changed mode needs the drain restarted by exact pid.
4c. **The merge route does not fast-forward a plugin's live checkout** (2026-11-04: it stayed behind after every merge): run `git merge --ff-only origin/<base>` there yourself (clean tree first, untracked files are fine). A trigger-plus-drain worker then replaces itself within seconds WHEN ITS DRAIN IS IDLE (lingering): `src/trigger.js` compares the code signature only while lingering, so a drain that is busy working through a backlog (for example after a change to the settle key re-opened every branch) swaps itself in when the backlog is done, not before (2026-11-04: not replaced after 4 min, 7 min and 40+ min while busy). That is by design: do not restart it by hand just for that; check `needswork-drain.log` for 'handled' lines (busy) versus 'idle' (about to swap). Hand-restart by exact pid with SIGTERM only when it is idle and still on the old pid, or the owner needs the new code now. The proof is new drain pids.
5. **Prove it is live** and say so in the report: process start times after the merge, and one observable of the new behaviour (a route field, a log line, a file the new code writes).
6. **Never in this step**: the P40 passthrough VM (qemu), another session's processes, any process you did not find through the pipeline's own pid files or the dashboard's routes, a GPU reservation (the pipeline already yields to a Forge lease; do not start or stop ComfyUI). A stray duplicate daemon of the same pipeline (same env, older start time, not in the pid files) is part of the restart: check that it is idle, then stop it. If something does not come back, say exactly what, and stop; do not improvise.

## Process improvement (every task leaves evidence)

The loop's job is also to make the NEXT build faster. Three small habits, all through `loop_state.py` (writes only under `~/.local/state/build-loop`; never the pipeline):

1. **Log friction when it costs time.** Whenever a tick ends in a repair, a NOT READY, a false alarm, a wait you could have avoided, or a manual step you had to improvise, run
   `loop_state.py friction <fragment> --class <class> --minutes <n> --detail "<what happened>" --prevented "<what would have stopped it>"`.
   Classes (closed list; `other` needs `--prevented`, so it can become a real class): `automated-hold-overlap` (the worker held it only for overlapping an old or redundant branch), `automated-hold-other`, `verifier-false-alarm`, `test-gap` (a mutant survived, a missing test), `record-error` (a wrong count or wrong text in the task record or script), `base-moved`, `review-reject`, `apply-block`, `check-not-ready`, `merge-failed` (the merge route answered an error), `stale-lock` (a leftover git lock file), `host-slow`, `owner-wait`, `tooling`, `other`. Be specific in `--detail`: a number, a name, a file. Do not log noise: a normal wait is not friction.
2. **Retro at the terminal phase.** Before the final report run `loop_state.py retro <fragment>`. It prints the phase times and the five fixed questions with the logged evidence filled in (where the time went; what was repaired and why; which check caught each defect and whether an earlier one could have; which step was manual and could be scripted; what automation got wrong) and appends one line to `retros.jsonl`. Answer questions 3 and 4 in your own words in the report: one sentence each, from the evidence, not a wish list.
3. **See it at a glance.** `loop_state.py glance` prints one line per task: its phase, how long it has been there, repairs, and the LAST friction entry in plain words, so what went wrong is visible without reading logs. Run it whenever the owner asks "where are we" and at the start of a session.
4. **Look across tasks.** `loop_state.py report [--since YYYY-MM-DD]` shows the median time per phase, repairs per task, the share of tasks that hit an automated hold, NOT READY checks, and the top causes by minutes lost. A cause marked `<- seen in 2+ tasks` is a CLASS: do not repair it by hand a third time. Tell the owner, and offer to draft ONE premium mechanism task for it (scratch pipeline, `act-as-local-agent`; file nothing live without a yes). At most 3 proposals per task, each backed by logged entries.

You may propose changes to these skills (a new check in `gather.py`, a new class, a better step), but as a diff shown to the owner. Never edit a skill's hard limits yourself, and never edit a skill silently.

`IMPROVEMENTS.md` (next to this file) is the running list of what went wrong and what fixed or filed it: read it at the start of a build and add a row at each retro. Use `scripts/mutate_strict.py` for mutation runs of node tests (it requires a green baseline and never counts a crash as a rejection).

Tests of the scripts: `cd ~/.claude/skills/build-loop/scripts && python3 -B -m unittest test_loop_state test_task_status`.

## Finishing

On a terminal phase (`merged`, `verdict-discard`, `done-nobranch`, an unresolved refusal, or the repair limit): after a merge do "Make the merge live" first, then run the retro, then report using the format of `am-loop-builder` section 10 (what was built, the evidence, what you did NOT run, any deviation, exactly what the owner does next) plus the retro's two sentences. The report ENDS with the stop statement from "Say when the loop is active": the loop has stopped and why, no further tick is scheduled (so call `ScheduleWakeup` with `stop: true` if one is pending, and confirm none is), and what restarts it (`/build-loop <fragment>`) or what it waits for; then the final `Build loop: STOPPED/FINISHED` line. Do not schedule another tick.

- 2026-12-13 (session 7a7eb23d) SAFETY, overrides any step above: run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>` (its own PID namespace; it refuses to run if it cannot box). A mutant removed a `pid <= 1` guard, a test called the kill helper with 1, and `kill(-1)` ended the owner's whole login session twice. Never mutate or test a kill/signal path with a real kill, even boxed: inject a fake. In a brief to a subagent, write this rule in.
