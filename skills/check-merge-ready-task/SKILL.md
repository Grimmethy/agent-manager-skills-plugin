---
name: check-merge-ready-task
description: The last gate before a task's branch is merged. Re-checks a pushed agent/* branch from scratch, trusting no earlier verdict - the branch still equals the reviewed diff, it is not stale, it merges cleanly, the tests pass on the trial merge (any failure also fails on clean base), a spot-check of mutants is rejected, the diff does what the task asked and nothing else, no secrets or risky code, prerequisites and rivals are handled - and answers READY or NOT READY with evidence. Activated by /build-loop when a task reaches verdict merge; also usable by hand ("is this task safe to merge?"). It never merges; it records a chat verdict (merge or needs-work) and returns the answer.
parents: [Developer]
---

# Check merge-ready task

`/build-loop` may merge a task's branch, but only after this check says **READY**. The check is deliberately independent: earlier you built it, the pipeline reviewed it and a verifier looked at it, and any of those can be wrong or out of date. Start from the branch as it is on origin NOW.

Invocation: `/check-merge-ready-task <task id fragment>`.

## Hard rules

- You do not merge here. You read, run tests in scratch worktrees, record ONE verdict, and answer.
- Everything you run uses scratch worktrees under the session scratchpad and temp directories, never the live checkouts and never the real `~/.local/state`, `~/.config` or `~/.claude`. Remove them at the end.
- Do not claim a check you did not run. If a check is impossible here (no test runner, the host is too loaded), say so and treat it as NOT READY unless the owner told you to accept it.
- A failed check is never explained away. Either the branch is fixed (that is `/build-loop`'s repair) or the answer is NOT READY.

## 1. The deterministic facts (one command)

`python3 ~/.claude/skills/check-merge-ready-task/scripts/gather.py <fragment>` (read-only except a `git fetch`). It prints `PASS|FAIL|NOTE <check>: <detail>` lines and `GATHER fails=<n> notes=<m>`. It checks: the pipeline phase, the branch exists and its verdict is a CURRENT chat/manual `merge` for the exact head sha, the list's conflict flag and hub readiness, that the branch commit is identical to the diff the reviewers voted on, commit count and merge commits, `git merge-tree` against the base, whether the base moved under the same files, the files against the task text's FILES line, forbidden paths (node_modules, .venv, queue, secrets, live config), credential-looking and risky added lines, size, `dependsOn` and prerequisite text, and open branches that touch the same files.

- **A HUB branch (many pieces on one branch) is checked commit by commit** (`scripts/hubcheck.py`, run by `gather.py`): each piece commit must carry the added/removed lines of the record in its `Task:` trailer, and a merge commit passes if git's own merge of its parents already equals it (a clean merge) or if a REVIEW of exactly what it changed beyond git's merge was recorded. To record one: carry that delta as a review-only task (`/act-as-local-agent`, real `review-task.js`, never placed), then `python3 scripts/record_merge_review.py <reviewed record.json> <merge sha> --repo <repo root>`; it refuses unless the record is approved with 2 real votes and its diff is this merge's delta. Tests: `python3 -B -m unittest test_hubcheck`.
- **Any FAIL = NOT READY.** Skip to section 7 (record `needs-work`).
- Resolve **every NOTE** by reading what it points at, and write one sentence per NOTE in your answer. A NOTE you cannot resolve is NOT READY.
- The verdict check says a worker `hold`/`merge` is not enough: the merge needs a **chat or manual** verdict for this exact head. If everything else passes you record it yourself in section 7.

## 2. Tests on the trial merge (not on the branch alone)

1. `git worktree add --detach <scratch>/chk origin/<base>` then `git merge --no-commit --no-ff origin/<branch>` in it (abort on conflict = NOT READY). Link `node_modules` / `.venv` from the repo if it has them.
2. Run the project's tests the way its own docs say (`package.json` scripts.test with explicit file names, `TMPDIR=/dev/shm/<dir>` on this host; Python: the repo's `.venv/bin/python -B -m unittest <dotted modules>`). For the core repo run the touched tests and their neighbours, plus any test that names the changed module; the whole core suite takes 25 to 50 minutes, so run it only if the change is wide, in the background. **Always also run the repo-wide invariant tests on the trial merge, whatever the diff touches** (added 2026-11-10: master's size ratchet went red because no stage ran it): for the core repo that is `src/size-ratchet.test.js` (several minutes; once `scripts/size-ratchet-check.js --base origin/<base>` exists, use that instead) and `src/plugin-import-boundary.test.js`. A branch that grows a frozen file or function past its allowlist cap is NOT READY; if the failure is already there on clean `origin/<base>`, name it as pre-existing and tell the owner the allowlist is stale.
3. Every failure must be run ALONE on a clean `origin/<base>` worktree. Only failures that also fail there may remain, and you name them. A new failure = NOT READY.
4. If `gather` said the base moved under the same files, this trial-merge run is the evidence that the combination works; the branch's own test run does not count.

## 3. Mutation spot-check (a change that adds logic or tests)

Pick at least **3** guards at the heart of the change (a core rule, a boundary, an error path), mutate each one in the trial-merge worktree (`sed`/a small script; the mutated text must really appear: a no-change run is not a pass), run the tests that should notice, and require a failure for each. Restore the file after each and make sure `git status` shows only the staged merge. A mutant the tests miss = NOT READY (the branch needs a test). A branch that only moves text or docs is exempt; say so.

## 4. Read the change against the ask

Open the task record (`promptContext.rawText`, the plan's CRITERIA, the Acceptance block) and the diff. Answer in your own words: does the diff do what the task asked, and ONLY that? Re-run two of the Acceptance claims yourself (pick the ones that matter most; a claim that cannot be reproduced = NOT READY). Look for dead code that nothing calls, scope that grew, a changed default that affects something running now.

## 5. The real thing (if the task has one)

If the Acceptance block names a smoke on real data (a real map, a real directory, a real route), repeat it read-only with temp directories and compare counts. For a change that the running system loads, write down the consequence for the owner in the answer: a core dashboard change needs a restart before it shows; a plugin worker replaces itself when its checkout is fast-forwarded; a settings file is read at drain start. Do not restart anything.

## 6. Order and rivals

From the `rival-branches` NOTE and the hub/prerequisite lines: is there an open branch that must merge FIRST (the prerequisite), that this one duplicates, or that would conflict after this one lands? Name the order. A rival that is a plain duplicate or the older copy is for the owner to discard: say which. If merging this branch would make another open branch conflict, say which and what the fix is (usually a re-apply).

## 7. Answer and record

Every merge, held or not, first answers the owner's three questions (2026-12-22), in ordinary words: **what problem it solves** (from the original request), **what it changes** if merged, **what is waiting on it** (`python3 ~/.claude/skills/feature-manager/scripts/held_blockers.py`). Then print exactly this block:

```
CHECK-MERGE-READY <READY | NOT READY>  branch=<branch>  sha=<8 chars>  base=<base>
  gather: <fails> fail, <notes> notes (each resolved: ...)
  tests: <command, counts, pre-existing failures named>
  mutants: <n spot-checked, n rejected>
  ask vs diff: <one or two sentences>
  real-data check: <what, counts> | none in the task
  order/rivals: <...>
  three questions: problem <...>; changes <...>; waiting on it <n tasks>
  after the merge: <restart needed? what the owner should know>
```

- **READY, auto-class branch (owner decision 2026-11-16): DO NOT record a chat verdict.** First read the checker's class for the branch: `grep -h '<branch>' ~/.local/state/pipeline-ops/checker-ledger.jsonl | tail -1` (or the class in `gather.py`'s scope line). When the class is docs-only, tests-only or new-files-only, the pipeline's merger merges it by itself after the checker writes RECORD-MERGE, and a chat/manual verdict for the head makes the checker answer ALREADY-DECIDED and the merger refuse a non-`worker` verdict, so the branch would sit unmerged (10b, 2026-11-16). Answer READY with the evidence in the block, say "left to the checker, no chat verdict recorded", and let the checker merge it. Only if the checker has written LEAVE-FOR-OWNER or NOT-READY for the head (for example 9a: risky non-test lines) record the chat verdict as below and tell the owner a click is needed.
- **READY, any other branch (it edits existing files: class other, always LEAVE-FOR-OWNER): record the chat verdict.** Make sure a chat `merge` verdict for this exact head sha is recorded (`POST /api/git/branches/verdicts`, `source: "chat"`; reasons = the evidence above, specific, no claim you did not run) and read it back (`verdict`, `source`, not stale). `/build-loop` will not merge without that, and the owner's "merge" (or a click) does the merge.
- **NOT READY**: record a chat `needs-work` verdict for the head sha with the specific reasons (they become the repair brief), read it back, and answer NOT READY. Do not discard anything and do not try to fix the branch here.

Then remove your worktrees and temp directories (`git worktree remove --force`, `git worktree prune`), and answer.

## Learned
- 2026-12-08 (session 4fb6dd9b): `/api/git/unmerged-branches?projects=all` now returns `{branches, scan}`, not a list; task_status.py and gather.py crashed ("'str' object has no attribute 'get'") until patched to read `.branches` (backups `*.bak-2026-12-08-api-shape`). Inventory-plugin: run test files one at a time with `timeout 300` - tests/test_pick.py hangs on clean main (premium task ...1796676566485), which also leaves the verifier with "test facts are unavailable" and no verdict.
- 2026-12-10 (session 7c2da030): Python mutation checks: run with PYTHONDONTWRITEBYTECODE=1 (and remove __pycache__ after restoring). A mutant the same size as the original (max -> min), restored within the same second, leaves a stale .pyc that Python keeps running: the restored code then fails its own tests while inspect.getsource shows correct source.
- 2026-12-10 (session 7c2da030): to compare test failures branch vs master, run master in a clean detached worktree of origin/master, never `git stash -u` (it stashes untracked files the tests need; the master run produced nothing and the comparison looked like 20 new failures). agent-manager dashboard Python tests are unittest (no pytest in the venvs); run them with the dashboard's own Python (pgrep the dashboard process for its interpreter).

- 2026-12-13 (session 7a7eb23d) SAFETY, overrides any step above: run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>` (its own PID namespace; it refuses to run if it cannot box). A mutant removed a `pid <= 1` guard, a test called the kill helper with 1, and `kill(-1)` ended the owner's whole login session twice. Never mutate or test a kill/signal path with a real kill, even boxed: inject a fake. In a brief to a subagent, write this rule in.
- 2026-12-14 (session cb40d18d): when the verifier recorded no verdict (tests timed out), this check plus a chat `merge` verdict is enough: the checker picked it up and the merger merged it within a minute. For a branch of the ACTIVE project leave `project` out of the verdicts POST ('agent-manager' is refused as 'not a registered project').
- 2026-12-16 (session 94ddf622): a repo whose dashboard branch scan times out (`scan.errors` 'Scan timed out after 30s', PF-Client-Portal with 112 remote branches) never lists its branches: gather.py FAILs 'listing' and a chat verdict POST answers `recorded:false, pending:true` (parked, never attaches). That FAIL is about the list, not the branch: say so, run sections 2 and 3 anyway (trial merge, boxed checks, 3 mutants), and still record the verdict. The pipeline's own checker/merger see the branch without the dashboard list: the branch merged by itself about 3 h after the verdict (checker RECORD-MERGE, merger MERGE, a class-other branch with a test follow-up note), before the owner's merge click was needed. Friction filed premium: agent-manager ...1797382422578. Check origin/main before clicking merge.
- 2026-12-22 (pool drain): a test wrapper that fails only on "not ok" names PASSES a run that was killed by timeout or crashed (no names printed). Require the node summary line "# fail"/"ℹ fail" (or unittest "Ran N") before calling a run green; put timeout -s KILL inside the boxed run.
- 2026-12-22 (session 73162fd0): a test that also fails on clean base is left out by a small unittest loader that skips that one id and requires a minimum number of tests run; name it in the merge reason. merge_ready.sh may print 'Remote end closed connection' and then 'MERGED (landed after the client stopped waiting)': check origin, do not resend.

- 2026-12-22 (session 73162fd0): before recording a merge verdict (above all from a list the owner approved earlier) re-read the newest verdict for that exact head. A needs-work or hold recorded after the list, naming a defect, stops the merge and goes back to the owner: one approval replaced a 5-minute-old needs-work and the faulty branch merged.
- 2026-12-22 (session 73162fd0): a boxed test run that points the model-server URL at a dead address makes dispatch and review tests fail once the code pre-flights the server: point it at a small stub server instead, and compare any leftover failures with the same files on clean base.
- 2026-12-23 (session 73162fd0): a checker needs-work of 'the touched tests ran no test' on a feature-forge branch can be a missing pytest; run it with the repo's .venv pytest before judging.
- 2026-12-24 (merger terminal): a hold note does not say whether the OWNER held it back. A drain replaced a hold on a branch the owner had been shown and not approved (manager link routes), and it merged. Before replacing any hold, look for an owner non-approval in the drain log and task history; when the owner declines a branch, write "OWNER HELD, <date>" in the hold reason on every copy of the repo, and never replace such a hold without the owner's words.
- 2026-12-24: merging a piece can be followed by the merge loop merging its "turn it on" piece with no further check. Before merging a piece something is waiting on, read what the waiting piece switches on.
- 2026-12-24: leans from titles or diff excerpts are guesses (7 of 21 approved changes then failed their tests); say "untested" or test first.
- 2026-12-24: before merging in a session, ask the other running terminals whether one is already merging (ListAgents, SendMessage); two merge requests at once starve the dashboard. A held branch that turns up merged may have been merged on the owner's yes in another terminal: ask that terminal before calling it a mistake.
- 2026-12-24: when the pool grows while the merger is alive, read the last checker row of each old merge-verdict branch. Most were NOT-READY 'the task record was not found' (wiki-index page branches made outside a task record), which no amount of waiting clears.
- 2026-12-24: a critical item can show 'blocked' only because a finished piece's branch has no verdict at all. For each critical item take its open task refs (or dependsOn) and look for their branches in the unmerged list, verdict None included. Run critical-state.js from the agent-manager folder; elsewhere it prints an empty list.
- 2026-12-24 (merge monitor): when the owner asks how the merge pool is going, the dashboard count alone misleads: new approvals keep arriving, the same branch is listed once per clone (a repo and its -apply clone), and many cannot pass for one shared reason. Report merges landed per hour, then split the waiting ones by their latest checker row (not checked, record not found, approved and waiting, refused), and name any single trial that is holding a checking slot.
- 2026-12-24 (merge monitor): "wait until no merge_ready.sh is running" does not stop two terminals starting at the same moment (both waited, both started). Agree a branch split with the other terminal; a slow request is still never resent.
- 2026-12-25 (second reader of a merge gate change): when a check is moved from a full list to a smaller one, look for: a time limit that got shorter, members that the old way grouped by another key (own branch, sub-task id, commit trailer), a helper that writes while it reads and now sees a partial list, and an error the old helper swallowed. A live replay with no difference proves nothing for a case that has no live example: say so.
- 2026-12-26 (session 6f634cc8): merge_ready.sh refuses a branch that carries an older "hold for the owner". Once the owner has said yes to that branch in chat, run it with REPLACES_TIME (the time of the old verdict) and SUPERSEDE_REASON (the owner's words, and why the held point is settled, for example a token that is only test text). Never without the owner's words.
- 2026-12-26 (session 6f634cc8): PostForge tests: put TMPDIR in /dev/shm (0.2 s instead of 50 s and more). test_server's approve and edit test can fail on the slow disk because the server answers before it has saved; it fails on clean master too (fix filed premium), so name it in the reason.
- 2026-12-29 (session d770a02d): when code retries inside something that calls listeners on release (chat plugin `hold_session`), count the write attempts for 2, 4 and 8 items with every write failing. The listener re-enters, and a two-item test hides that the attempts double per item (8 items: 255 writes).
- 2026-12-29: "a damaged file is harmless" needs a file that PASSES the check and has wrong inner fields. Then run the later readers (the list, the next turn), not only the start.
- 2026-12-29: read what a feature calls, not only the feature: a tested approval button never appeared, because the kind of chat it serves had no way to propose a command. The tests had handed it a ready-made proposal.
- 2026-12-29 (session d770a02d): a test file that hangs prints nothing when boxed. Run it with `python -X faulthandler -c "import faulthandler,unittest; faulthandler.dump_traceback_later(12, exit=True); unittest.main('<module>', argv=['x','<Class>'], verbosity=2)"`: the last test name and the stack name the loop at once. The loop that day was a retry on "busy": where the holder calls listeners after letting go, no retry is needed, and a mock that always says busy shows the difference.
- 2026-12-29 (session d770a02d): two pieces built against the same written contract each passed review with a stand-in for the other, and could not work together (the driver could not find a switch the fill step presses). When a chain ends in two sides that meet, write ONE test in which the real one drives the real other, before either merges.
- 2026-12-29: a browser driver that clicks a place on the screen can press whatever lies there (another button on top, the page drawn anew, a hidden control at 0,0). Check the element and call its own click in one page script, and refuse the publishing names inside the driver, not only in its caller.
- 2026-12-29: a test's stand-in for a missing library that is put in `sys.modules` and left there changes which tests of OTHER files run. Put it in for the module's tests only and take it out again.
- 2026-12-29 (session d770a02d): a fix that sends an answer by another way (a direct message instead of the channel) skipped the leak check that sat on the old way. When a diff moves where text goes out, follow each new send back to the check, and test it with a made-up secret.
- 2026-12-29: a made-up test page is kinder than the real one: windows open at once, nothing lies behind them, nothing is disabled. Build in a late window, a busy page behind it and disabled controls before you trust a browser driver.
- 2026-12-29 (session d770a02d): a hold that waited in the parked queue can land minutes after it was made, and each project keeps its own verdict file: read the hold's time from the file of the branch's own project right before merging. Two merges were refused because the time was read from another project's file.
- 2026-12-29: a rule that allows presses only in a window must also hold when that window is gone or another one is open. Require everything written on the control (text, icon label, title) to equal the expected name; a list of forbidden words always misses one.
- 2026-12-29: a browser test that failed once and then passed is repeated under load (three at a time, six rounds) with the errors kept. It showed a test that started before its page had drawn itself.
- 2026-12-29 (session d770a02d): when a build is compared with its exact patch, leave out changed lines that are blank (a lane dropped one empty line) and compare the list of files as well; any other difference is read by hand. Run the tests again on a trial merge with today's main branch: a neighbouring fix had merged in the meantime.
- 2026-12-30 (session 6f634cc8): "null touched test(s) in 0 file(s) ran" in a merge verdict means NO test ran (Rust repos): run the whole suite on main after such merges. A test run cut off by `timeout` prints only the suites that finished: read the exit code and count the suites before saying "all pass" (a cut-off run was reported as green). Heavy Rust tests: `cargo --config "profile.test.opt-level=2" test --workspace` took 23 s where the plain run passed 80 s a test.
- 2026-12-30: an approved docs-only branch that answers RECHECK for hours: read `reason` in checker-ledger.jsonl; a repo-wide test import error blocks every branch of that repo. A `hold (chat)` that "waits for a repair" does not mean a repair was filed: look, and file it with `queue-adhoc-task.js --stacked-branch`.
