# Hand carry: when the owner tells you to build a change yourself

Only when the owner said so for THIS change ("carry it yourself", "build it by hand", "carry the fix through").
A hand carry is still a real pipeline task: it gets a task record, the REAL review, the REAL apply, and a merge through the dashboard.
You do the building; you never skip a stage. The full background is in the skill `act-as-local-agent`.

If you are a small model: carry only small, well-understood changes (one module and its tests). For anything larger, tell the owner
it should be split into pieces for the lanes, and propose the pieces.

## The steps

Use a work folder on the HDD: `W={WORK}` and `export TMPDIR={REPOS}/_work/tmp-tests`.

### 1. Understand before writing
Read the code you will change, including the function bodies, not only where they are called. Write down:
what exists now, the files and lines that matter, the nearest existing pattern to copy, where the edit goes.
Ask: is this ONE change (one module and its tests), or several independent ones? Several = several tasks, not one.
Search first: is it already built, already filed, or already half-built in a hub?

### 2. A scratch worktree off the base
```
git -C <repo> fetch -q origin
git -C <repo> worktree add -q -b scratch/<short-name> $W/wt-<short-name> origin/<base>
```
Never edit the live checkout. Never leave a live checkout dirty.

### 3. Write the change and its tests
- Tests go beside the code, in the repo's own style. Test on real things where you can (a real temporary git repository, a real file), not only on stand-ins.
- Run the new tests, then the repo's existing tests around the change.
- **If existing tests fail:** run the same tests in a clean worktree of the base. Same failures there = not yours: name them in the summary and leave them. Different = yours: fix your change, not the test.
- Python repos: `export PYTHONDONTWRITEBYTECODE=1` so no `__pycache__` lands in the commit.

### 4. Mutation check (do not skip)
For each rule your change adds, break that rule in the code (one small edit), run the tests, confirm at least one test now fails, restore the file.
A mutant that survives means the test does not prove the rule: strengthen the test. Write the list of mutants and results into the summary.
Always restore from a backup copy and re-run the tests once at the end.

### 5. Commit and save the patch
```
cd $W/wt-<short-name> && git add -A && git commit -q -m "<short-name>"
git show HEAD --format="" > $W/<short-name>.diff
```

### 6. Write the two text files (with the Write tool or Python, never an unquoted shell heredoc)

`$W/<short-name>.json`:
```
{"rawText": "<the task text>", "raisedFrom": "claude-code-session (owner instruction <date>: <the owner's words>)"}
```
The task text: first line `CARRIED BY HAND (operator session <date>, act-as-local-agent, on the owner's instruction: "<words>").`
then the shape in `references/friction.md` (Repo, SAW, WANTED, ACCEPTANCE).

`$W/<short-name>-spec.json` (keys for `scripts/fill_record.py`):
```
{"diffFile": "{WORK}/<short-name>.diff",
 "orient": "CURRENT STATE: ...\nKEY FILES/SYMBOLS: path:line -- what it is; ...\nEXISTING PATTERN TO MIRROR: ...\nEDIT LOCATION(S): ...\nOPEN QUESTION: none. Decomposition check: ...",
 "plan": "PLAN:\n1. ...\n2. ...",
 "criteria": ["<one sentence>", "<one sentence>"],
 "principles": [{"id": "P-4", "answer": "<each failure state and who responds>"}],
 "summary": "<what changed, what was measured, the mutants>\n\nAcceptance:\n1. <criterion 1, word for word> -- ran <exact command> (<which tests>) -- PASS\n2. ..."}
```

**Citing principles (optional spec key `principles`, 2026-12-12).** `fill_record.py` stores it as `task.plan.principles`, which the principle review
reads (skills/principles; src/review-principles.js). A hand carry has no plan stage, so without this key it cannot cite one. The review checks every principle the diff
touches (a new catch that only logs or ignores, a poll loop, a new state/ledger data file, a new limit constant, a direct model call, a new non-Rust module). An uncited
touched principle fails and names the P-number. A cited one with a non-empty `answer` passes and the answer is recorded in the history line `principles checked: P-4 ok (response: ...)`.
Cite only what is true (the answer is read by the owner): name the failure states and who responds (P-4), why not Rust (P-2), where the state shows at 375 px (P-5), why no event exists (P-1).

**The rules for these texts. The review enforces them; each miss costs a round.**
- Every claim is something you ran, in that exact form, against this exact diff. Not something you intend, not something you ran earlier on other code.
- The Acceptance block has one numbered line per criterion, the criterion repeated word for word, the exact command, and `PASS`.
- Numbers must be the numbers you saw (test counts, timings). Recount before you write them.
- Say what you did NOT measure ("the live effect is not measured here; the check is ...").
- The fact-check gate rejects values in the diff that the task text does not ground (a URL, a field name, a setting name).
  Name such values in the task text when they are real. **Never reword, split or hide a value to get past the gate** (this was tried once and was rightly refused).
- Before the FIRST review list every address and every CAPITAL_NAME setting on the added lines of the patch, confirm each is real, and name them all in the task text: the gate reports one missing value per round (2026-12-27: three rounds lost on a move of nine skills). A moved script with a wait loop needs a true P-1 answer in `principles` too, even when the script is unchanged.
- File names in the orient notes must exist. Line numbers must be right.

### 7. Review and placement
```
bash ~/.claude/skills/feature-manager/scripts/carry.sh <short-name> <repo> <pipelineDir> "Carried by hand: <title>" $W
```
- `approved`: it is placed for the apply loop. Remove the scratch worktree and branch:
  `git -C <repo> worktree remove --force $W/wt-<short-name>; git -C <repo> branch -D scratch/<short-name>`
- not approved: read the reason it prints and `$W/review-<short-name>.log`. Fix the WORK or the TEXT for that reason. Run it again.
  Two rounds without approval: stop and tell the owner what the review said.

### 8. Wait for apply, then the MERGE LOOP merges (owner 2026-12-02: no bypass)
Do not merge or record a verdict yourself for your own carry. Watch the branch; if the merge loop does not take it, file the friction with the exact reason. (Old text follows.)

The apply loop pushes `agent/<task id>` within minutes (pool projects and premium tasks are applied even when another project is active).
```
git -C <repo> fetch -q origin; git -C <repo> branch -r | grep <a few words of the title>
bash ~/.claude/skills/feature-manager/scripts/merge_ready.sh <repo> <base> <words> $W/approved/<short-name>.reviewed.diff <test command>
```
Not applied after 30 minutes: look at the record (`feature_status.py` does not know carried records; find it with
`ls <pipelineDir>/queue/*/ | grep <words>`). `blocked` after apply usually means the live checkout was dirty: name the dirty files to the owner, never discard them.

### 9. Make it live and say what is not
After the merge: bring the checkout up to date (`git merge --ff-only origin/<base>` when clean), restart what runs that code if the permissions table in SKILL.md allows it.
Report: what merged, what is live, which switch is still off (the owner's step), what you did not measure.

## If a lane already tried the same piece

`feature_status.py` will show the Feature Forge piece as `blocked` or `needs-clarification`. Say in your task text that your record replaces it,
with its task id. Do not move or edit the lane's record; tell the owner it can be archived.

## Mistakes made in real carries (so you do not repeat them)

| Mistake | What to do instead |
|---|---|
| Edited files in a worktree that had been removed; nothing changed | `git worktree list` before editing; check `git status` after |
| `git stash -u` swept up `__pycache__` | `PYTHONDONTWRITEBYTECODE=1`; do not stash in carries |
| A test passed for the wrong reason (the stand-in always exited by itself) | run the mutant; add the case the mutant exposes |
| The new code reached the LIVE arbiter queue from other tests | make live access off inside a test run unless a test asks for it |
| A MUTANT reached the live arbiter queue through an existing test (2026-12-04: a lease mutant made an atomizer test run the real lease command; it sat 2 minutes in the 3090 queue) | stub the lease/arbiter in every test path the change touches, run mutants against the new test file first, and stop a stray by its exact pid |
| The permission check refused `worktree remove --force` / `branch -D` after the carry | leave the scratch worktree and branch, list them in the report; never work around the refusal |
| Wrote "3 unknown" style numbers into the summary from memory | copy numbers from the output |
| A test of mine counted three malformed rows and hit an unrelated limit | read the failing assertion before changing the code |
| Assumed a ref name; the real one had a time stamp suffix | dry-run on a COPY of live data before the review; it catches wrong assumptions |
| A test used a stand-in for a script that SOURCES another (local-worker.sh sources orc-common.sh), so the real exit 64 for a missing MODEL_URL never ran; the merged unit would have restart-looped (2026-12-09, session 7c2da030) | when a wrapper execs a real script, copy the real sourced files beside the stand-in, or run the real script once with the unit's exact environment, before the review |
| The reviewed branch was requeued by the redraft sweep | fixed 2026-11-30 for check-only verdicts; if it happens again, restore the approved record from `$W/approved/` and tell the owner |

## Two checks added 2026-11-30 (both cost a wasted cycle)

- Stage the files you edited by name. Never `git add -A`: compiled files ride along, the review cannot apply the diff and passes it through unread.
  Check: `grep -c 'pycache\|GIT binary' <diff>` prints 0.
- After `carry.sh`, read the placed record's `approved` history line. `votes: 2/3 real` or `3/3 real` is a review. `pass-with-caveat ... 0/3 real` is not.
- Your own carry is merged by the merge loop, never by you (owner 2026-12-02). Watch for its merge verdict and the MERGED event; then archive the lane record it replaced. If the merge loop will not take it, find why (checker ledger, branch verdicts) and file the friction. A diff for carry.sh is `git diff origin/<base> HEAD` (never `git show` of a merge commit: it leaves out cleanly resolved changes).

**Cut the patch from your own commits (2026-12-09).** After `git fetch`, rebase the carry worktree onto origin/<base> and cut the patch with
`git diff origin/<base>..HEAD`; check `git diff --stat` lists only your files. A worktree based on an older main diffed against a newer origin/main
also deletes what landed meanwhile; the review and the checker both passed such a patch (grill reviewer FF-1, branch ...1796785299169)
(review fix: agent-manager ...1796787293658).

**Lessons 2026-12-09 (session 5a0da114):**
- "Merged" is not "done": before ticking an item, compare the merged diff with the item's acceptance. claude-skills FF-1 (repo rename follow-ups) merged as a one-line README change; the real work was carried by hand. Review now blocks drafts that hand their work to "follow-ups" (agent-manager 9da51020a); the plan-stage fix is agent-manager ...1796790214283.
- Run new tests the way the workers run them: alone, and with the workers' env (NW/verifier run AGENT_MANAGER_ADHOC_ACCEPTANCE_GATE=false). A test that sets or relies on a gate switch pins it itself and restores it. An older test clearing an env var at its end hid a carry's bug in full-file runs (agent-manager ...1796791957538).
- Never edit carry.sh (or any shared script) while a carry is running it: the running bash reads the file as it goes and died with a syntax error. Edit between runs, backup first.
- A checker "N new test failure(s)" park without names: re-run the trial and each failing test alone on main and on the trial merge before deciding; a timing test under load is the usual cause. Names and re-run-alone come with HUB0131 (carry in review 2026-12-09).
- The archive route refuses records already in done/ (final). A replaced carry there is held off by a needs-work verdict on its branch instead.
  CORRECTION 2026-12-09 (session 7c2da030): a needs-work verdict does NOT hold it: the defect-readmit sweep requeued a superseded carry (batch 2, replaced by a merged redo) from done/ 40 minutes later, deleting its branch and putting the old task in pending/ where a lane could rebuild it. After the replacement merges, watch the old record; once it is back in pending/ or adhoc/, archive it there (POST /api/task/<state>/<id>/archive, reason naming the replacement).
- 2026-12-09: a checker RECORD-MERGE that still lists a surviving mutant or "a test follow-up" is refused by the main-push gate as class other from a worker verdict, and the merger re-sends every ~7 s (pipeline-ops ...1796766243107, premium). Under the standing rule: merge_ready.sh CHECK_ONLY, then merge; a 500 from the route can still land, so check origin/main before retrying.

## Brief template line (2026-12-12)
Every carry-agent brief ends with: "Run long commands (tests, mutation runs, carry.sh) in the foreground or wait for them to finish. Send your hand-back ONCE, when nothing of yours is running; a stop with background work re-sends the same report."


- 2026-12-13 NEVER mutate or test a kill/signal path with a real kill. A mutant that removed a `pid <= 1` guard, under a test calling killGroup(1) with the real process.kill, ran kill(-1,SIGKILL) and ended the whole login session twice (desktop, pipeline, lanes). For any change that signals processes: every test injects a fake kill except for children the test itself started, no mutant may remove a signal guard unless the run is inside its own PID namespace (`unshare --user --pid --fork --mount-proc`), and say so in the carry brief.

- 2026-12-13 (session 7a7eb23d) SAFETY, overrides any step above: run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>` (its own PID namespace; it refuses to run if it cannot box). A mutant removed a `pid <= 1` guard, a test called the kill helper with 1, and `kill(-1)` ended the owner's whole login session twice. Never mutate or test a kill/signal path with a real kill, even boxed: inject a fake. In a brief to a subagent, write this rule in.

- 2026-12-13 (session 7a7eb23d) Before carrying a hub piece, check the hub still has a purpose on current main: read `git log` of the files the pieces feed into, not only whether the piece's own file exists. An archived or superseded hub can leave its pieces queued (FF-6 HUB0194: FF-8, carried 2026-12-12, removed the stop the pieces were meant to tier). Then report and stop; do not carry. [stays manual: judgement]

- 2026-12-14 (session 7a7eb23d) A change that lengthens a timer can make its test run hang: a failing test that never finishes its stand-in child leaves the timer keeping node alive for the whole new limit, so the run prints nothing for minutes. Find it with a `--require` preload that unrefs long `setTimeout`s and prints the test lines still holding one at exit; use the same preload for mutant runs and the pre-change run. [stays manual: test diagnosis]

- 2026-12-14 (session 7a7eb23d) Comparing with the clean base: `scripts/local-worker*.test.js` in one `--test-concurrency=1` run takes over 25 minutes per tree under load, and many daemon tests fail on a clean base too (a `--once` tick's stderr is dropped, a host-RAM yield). Run the whole set once on the change, then run the base with `--test-name-pattern` for only the names that failed.
- 2026-12-14 (session 7a7eb23d) Before believing a run's BLOCKER-TYPE label or a "sweep is broken" symptom, read the attempt's trajectory (`instances/trajectories/<id>-*/`) and the sweep logs (`/proc/<pool-sweeps pid>/fd/1` points at them): a wrong infra-error label was the model's own tag (no correct value was offered), and a 36-minute drafting stall was a --once tick with no next tick, not the sweep.

- 2026-12-14 (session 7a7eb23d) Worker daemon tests yield under host RAM pressure ("yielding this tick -- host RAM pressure") and then fail as "never claimed": compare trees only with `AGENT_MANAGER_MEM_PRESSURE_MARKER` set to an ok marker, or the first tree run looks broken. And before calling a change-only failure noise, read its message: here it was a real effect (tests read `drafting/` as proof of a claim) and reading the neighbouring code then found a real regression the tests missed (pinned lanes).
- 2026-12-14 (session 7a7eb23d) A carry review started while a Forge image session holds the GPU returns `status: review` with no reason on the record; the review log says `paused: the Forge family holds the GPU`. Wait for `comfyuiLeaseHeld()` (src/gpu-guard.js) to be false and run carry.sh again; nothing is wrong with the work.

- 2026-12-14 (session 7a7eb23d) Do not put a mutation runner under an outer `timeout`, and run a long one in the background: a `timeout` that fires mid-mutant kills the runner before it restores the file and leaves a mutant in the source. Bound each test with `node --test --test-timeout=<ms>` instead, and after any interrupted run compare every mutated file with its original before going on.
- 2026-12-14 (session 7a7eb23d) Browser check of a dashboard page before it is merged: serve the worktree's template styles, static scripts and the real data CLI from a small localhost server in the scratchpad with fixture order/record/feature files, then write a 375 px iframe over a blank path of that server (same trick as chrome-ui-session). This is a pre-merge check only; the check on the live dashboard through the main port still follows.

- 2026-12-14 (session 7a7eb23d) `carry.sh` can print approved with `votes: 1/3 real`: the branch checker then marks it needs-work. Read the votes on the approval; if fewer than 2/3 are real, run carry.sh again and leave the first record as superseded.
- 2026-12-14 (session 7a7eb23d) The reviewer judges mostly from the diff: a true statement about unchanged code, another repo or a release commit reads as made up unless the task text quotes the lines. Ground it; never reword to get past.
- 2026-12-14 (session 7a7eb23d) Do not run a mutation check while the full suite runs in the same worktree: the suite reads the mutated source and its failures mean nothing. Under heavy disk load, point TMPDIR for pytest at the session scratchpad (SSD); on the HDD the same tests take many times longer.
- 2026-12-14 (session 7a7eb23d) A git commit or `worktree add` in a repo with many worktrees can stall for minutes in `git gc --auto` on a busy disk and end a background command with exit 255 after the commit has landed: pass `-c gc.auto=0 -c maintenance.auto=false` on carry commits, and check `git log` and `git worktree list` before redoing anything.
- 2026-12-14 (session 7a7eb23d) Under disk load, run tests and mutation checks with TMPDIR on the session scratchpad and `--test-timeout=60000` or more (the flag bounds a whole test file, not one test): a mutation run failed at its baseline on the HDD TMPDIR with a 30 s limit.
- 2026-12-14 (session 7a7eb23d): the branch checker runs a touched Python test as `python -m unittest <path>` from the repo ROOT, so a dashboard test that imports its neighbours must put its own folder on `sys.path`; run it that way before the carry, or the approved branch comes back needs-work.
- 2026-12-14 (session 7a7eb23d): a test that runs a CLI which walks the registered repos must give it its own projects list (`AGENT_MANAGER_PROJECTS_PATH`), or the trial merge scans the live neighbours and times out.
- 2026-12-14 (session 7a7eb23d): `merge_ready.sh` saying `verdict is None` on its second request is a timing miss: post the project rescan again and rerun it.
- 2026-12-14 (session 7a7eb23d): archiving a queued lane task through the dashboard stamps `terminalDisposition: abandoned`, which RELEASES every task that dependsOn it. Before archiving, list the queue records that depend on the id; if one must keep waiting (an item the owner has not approved, an unbuilt one), remove that field from the archived record and check with `dependencyState` (src/dependency-release.js) that the dependent reads released: false.

- 2026-12-14 (session 7a7eb23d) Archiving a lane record has two side effects in Feature Forge: an archive reason that names a merged task id (or a commit sha) ticks the item, and the archive can auto-file the next item at once (seen twice: a piece the carry had already built, and a "Milestone 2: later" piece). When only part of an item was built, word the reason without any task id or sha so the item stays open; after every archive, read the entry's notes.md for "filed automatically".
- 2026-12-14 (session 7a7eb23d) A recorded design decision that moves deliverables out of a task does not narrow the split coverage judge (agent-manager task ...1797302928651): carry the part that stays rather than redrafting.

- 2026-12-14 (session 7a7eb23d): run a data script's dry run on the live queues before the carry, and read the rows: a fixture-green backfill listed one queue twice (the projects list reaches a folder through a symlink, so compare by realpath) and counted feature slugs containing the word it searched for.

- 2026-12-14 (session 7a7eb23d): after a merge, compare the drain's start time (`ps -o lstart= -p <pid>`) with the live checkout's fast-forward time (`git reflog -1 --date=iso`): a drain restarted seconds before the fast-forward still runs the old code, so check an output of the new code (here the order file) before calling it live.

## Learned (2026-12-15, session 7a7eb23d, friction run)
- `POST /api/git/unmerged-branches/scan-project` takes the project LABEL (for example `inventory-plugin`); `merge_ready.sh` needs the repoRoot the branch list shows (`{REPOS}/<repo>`).
- A merge request that prints REFUSED, or drops the connection, can still have landed: check origin/<base> before rerunning.
- An archive request through the dashboard can take over 3 minutes: never resend while one is in flight.
- The merger can ignore a branch the checker just approved (the branch list still shows the older verdict): rescan, then `merge_ready.sh`. Premium friction filed in pipeline-ops.
- The deferred-work gate reads a phrase like "left for the owner" in carry text as handed-over work: word acceptance lines without it.
- `carry.sh review` wants P-2 cited for a new non-Rust module.
- Never stop a process with `pkill -f` / `pgrep -f`: a carry agent killed its own shell that way. Exact pids only.
- Friction filed after the ranking change (2026-12-14): a fix outranks a feature only when it names it in `blocks`; file every blocking fix with `blocks` set, or pin it.

## Learned (2026-12-16, friction run 2026-12-14/15; the run itself is the `friction-run` skill)
- Test interpreters: feature-forge tests need `{REPOS}/feature-forge/.venv/bin/python` (flask); agent-manager python dashboard tests need `{AM_REPO}/.venv/bin/python` run with cwd `python/dashboard` (or its tests folder); hygiene tests need `NODE_PATH={REPOS}` and a `node_modules/agent-manager` link in the worktree. Always pass the venv python to `merge_ready.sh` by ABSOLUTE path (a relative one exits 127).
- A merge test-name pattern must not match a test that is already red on the base: use an anchored pattern, and name each skip in `--reason`.
- Two carries that append to the same test file, or edit adjacent lines of one `index.html`, conflict: carry and merge one, then rebase the second and re-carry it under a new name; the first record of the pair stays as a rival (archive it, never discard).
- The merge words must be unique among remote branches: a rebased re-carry shares its words with its rival, so use the numeric id suffix as the word.
- Unique names per carry (worktree, branch word, log, status and meta files): parallel agents otherwise overwrite each other's files. Never put two mutation runs in one worktree (they race), and run a helper script alone before backgrounding an `&&` chain after it (a backgrounded chain turned a clean exit into exit 1).
- A branch pushed for the owner as `owner-merge/<name>` is not seen by the merge route, which only lists `agent/*`: when the owner says yes, push the SAME commit unchanged as `agent/owner-merge-<name>-<id>`, check it equals the saved reviewed diff, then merge it. The first merge request is often refused "not on the Unmerged Branches list" even after the scan; request it again once.
- A carry for a pipeline-ops task uses the pipeline directory (`...-pipeline`), not the repo directory. `git worktree add -C <repo> <relative path>` lands inside the repo: use an absolute worktree path under `{WORK}`.
- `sed -i` on a bash script that is running does not change the running copy: stop it by exact pid and start it again.
- Review texts that bit carries: a new line that polls needs a `poll-ok:` note, and the task text must not name a script that is not in the repo.
- Waiting: a foreground `sleep` is blocked here. Wait with a background command (an `until` loop on a log line or a `find`, started with run_in_background) and read its result when it exits; do not poll with repeated short calls.
- The archive route can take 10 minutes under IO load (it scans every queue): run it in the background, never resend it, never chain a merge behind it. Check the record's folder before deciding it failed.
- The archive route refuses a record while another record lists it in dependsOn: pass body `dependents: release` only when the dependent should now run. A record archived WITHOUT release leaves its dependents waiting for ever and no route releases them afterwards (agent-manager friction ...1797354221759, non-premium, open at 2026-12-16): check the dependents first, and say so in the log line.
- 2026-12-17 (chat multi-chat build): a profile-style carry with no lane task yet needs no archive (check drafting/ and review/ for the name first). The review gates seen: P-9 wants a cited source for a new constant, and the fact-check gate wants every outside identifier (for example UNIX_EPOCH) named in the task text. Keep "fail" words out of acceptance lines.
- 2026-12-17 (profession profiles FF-2..FF-6): after carry.sh approves, the apply loop can take 10 to 55 minutes to push (the record sits in queue/approved/ then done/); leave it alone and wait with an until-loop on the hold watcher log. One mutant script (list of file, old text, new text; copy, mutate, run boxed, move back) covers a whole profile carry. When an item says "proposal, no values invented", leave the optional keys out and add a test that they are absent.
- 2026-12-17 (FF-10 carry): the review voters can reject an acceptance line that cites boxed.sh by path ("the file does not exist"), because the fact-check flags a path outside the repo; it is voter variance, the same wording was approved before. Operator decision: acceptance lines state OUTCOMES (the full unittest run ends OK, the file has these values) and do not name boxed.sh or its path; the method (every run through boxed.sh) stays in the task text method paragraph and in the hand-back. A review that blocks on the same cause three times: stop and report.
- 2026-12-17 (overnight multi-chat carries, session-host FF-2 / profession registry / spend report): restore a mutated Rust file with `cp` (or `touch` it after): `mv` of the saved original keeps its OLD mtime, cargo then reuses the build of the last mutant, and the next full run shows failures that are not in the source. Wait for a carry with an until-loop on a line in its own log (`grep -q "REVIEW RESULT" run-<name>.log`), never `pgrep -f` (the loop's own command line matches). One generic hold watcher (repo, branch fragment = the numeric id suffix, reason text) covers every carry; the apply push took under 10 minutes each time, and a Rust carry can already be merged by the merge loop before you look, so compare the pushed branch with `git diff origin/<base>...origin/<branch>` only while the branch still exists.
- 2026-12-17 (GPU failure carry): inside boxed.sh the test process can itself be pid 1, so a guard test that passes `process.pid` or relies on "pid 1 is not self" is satisfied by the self-guard and the mutant that removes the `pid <= 1` guard survives. Inject an explicit `self` (for example 424242) into signal helpers under test. Daemon tests in scripts/worker-switch.test.js need `AGENT_MANAGER_MEM_PRESSURE_MARKER=/nonexistent-ok` to compare trees, and test 4 there fails on clean base.
- 2026-12-17 (GPU failure carry): the review gates seen: a model unload outside src/local-client.js needs an `io-ok: <reason>` comment on the call line or the line above; an acceptance line that says a shell path was "read, not run" is blocked, so run the real script tick in a test (review-runner.sh reviewer --once with an empty review/ for the control case; a waiting item starts a real review call); a respond test that replaces the arbiter wholesale does not prove "unloads through the arbiter": inject only `post`.
- 2026-12-20 (session dec188bc): the reviewer twice rejected a correct diff whose test lines were long and packed (one said the test bodies were empty, one reported a syntax error and a missing fixture field that did not exist). Write tests as ordinary short multi-line statements, one value per line, BEFORE the first review; a reformat passed the next round.
- 2026-12-20 (session dec188bc): merge_ready.sh answered 'verdict is None' twice although the verdict was recorded; once GET /api/git/unmerged-branches?project= showed the verdict on the branch, running it again merged on the first request. Check that listing before running it again.

## Learned (moved from the feature-manager page, 2026-12-21; applies only to a carry the owner asked for)
- Pipeline folder is the third carry.sh argument (agent-manager: the repo itself). Write spec, record and diff files first; diffFile absolute. One carry at a time (the review uses the local model).
- Gates: name in the task text every ALL_CAPS or outside identifier the diff adds (grep `[A-Z][A-Z_]{3,}`), one numbered PASS line per criterion, keep the words fail/fails out, answer principles in the spec's `principles` list. A gate flag is fixed or told to the owner, never reworded past.
- Press Carry by hand first; lanes can still claim: check drafting/ and review/. Archive the lane record (and any hub pieces plus parent) as "replaced by <carry id> (merged <sha>)" only after it merges when others depend on it; that archive also ticks the item.
- Run every test file that mentions the changed module (src/ and test/). Replay new behaviour on real stored records before writing the carry.
- Never put backtick-containing text inside a double-quoted ssh command; never start a command with a bare `cat >> file` (it waits on stdin).
- A carry's real model is the claude child's `--model` (`ps`), not the reply label. Review through a gateway: CARRY_REVIEW_OLLAMA_URL / CARRY_REVIEW_MODEL.
