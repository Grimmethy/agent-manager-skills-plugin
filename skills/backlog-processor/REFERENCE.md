# Backlog processor: shared reference (both variants)

Built from the 2026-10-29 run (8 h budget, 78 Needs-Work branches, memory: project-nw-clearing-via-chat-2026-10-29). The processor drains one BUCKET of the agent-manager backlog at a time. Buckets so far: unmerged branches (done), blocked tasks, needs-clarification tasks (stubs below). Add a bucket by filling in the same eight fields.

## The eight fields every bucket must define
1. **Source** - where the items are listed (tab, API) and how to read one item.
2. **Item card** - the facts to gather before deciding (for a branch: behind count, "will conflict" badge, diff stat, hub state, task record present?).
3. **Outcomes** - NEVER force a binary. Each bucket has at least: *resolved*, *kept with notes* (still valuable, needs work), *retired* (genuinely redundant/wrong). Retired is rare; target rate stated per bucket.
4. **Ground truth** - what to trust over the chat's word (the dashboard's own badges, a real test run, a real command output).
5. **Recording** - the one mechanism that writes the outcome, and how to read it back.
6. **Replay path** - how "kept with notes" items re-enter the pipeline (requeue with notes beats filing a duplicate; file a task only when no record exists).
7. **Verification of the chat's work** - the probes that expose its known failure modes.
8. **Exit criteria** - when the bucket is "done" (count + rate + nothing unverified).

## Bucket: unmerged branches (Needs work / Unverified)
1. Source: Unmerged Branches tab (filters All / Unverified / Ready to merge / Needs work / Discard); `GET /api/git/unmerged-branches?projects=all`.
2. Card: behind N, "will conflict", "hub mid-flight", diff stat, `no task record found`, deterministic reason.
3. Outcomes: **ready** (`merge`), **needs-work with notes** (`needs-work`, reason = defect + wanted fix + "ask still valid"), **discard** (redundant, superseded by master/rival, false-positive finding, wrong repo/junk, or a replacement task already filed). Discard target <= 10-15%; a first pass that discards "has a defect" is the failure mode (it hit 76%).
4. Ground truth: a REAL scratch-worktree merge (`git worktree add --detach <tmp> origin/<base>; git merge --no-ff --no-commit origin/<branch>`). The dashboard's "will conflict" badge and `git merge-tree` read through `| head` can both be wrong: on 2026-10-29 the badge said no conflict for a triage branch that conflicted on a real merge (add/add at the tail of a candidate doc). Also check that a branch can actually be acted on: the Discard button deletes the remote branch, which fails with a 403 on a repo where this account only has read access (e.g. makecindy/cindy: `gh api repos/<o>/<r> --jq .permissions`); real test counts on the merged tree; for candidate-doc batches `candcheck.py` (verify-unmerged-branches/scripts).
5. Recording: `record_branch_verdict` (chat) or `POST /api/git/branches/<b>/verdict?project=<repoRoot>` with `{verdict, reasons, source:'chat', sha}` (409 = head moved: re-list). Read the tab counts back after EVERY batch.
6. Replay: `AGENT_MANAGER_DEFECT_READMIT=on` stamps a chat/manual needs-work verdict on the owning task (`promptContext.priorVerdict`) and requeues ONE redraft (not hub children / stacked / human-prioritised; same head seen on two runs). IT DELETES THE OLD BRANCH - put the facts worth keeping in the note, and confirm with the owner before enabling it for a whole pool. No task record (about half the cards) -> file a task via `queue_reviewed_task` after `search_tasks`; if an existing hub IS the defective branch, say so explicitly or the chat will call it a duplicate.
7. Probes: grep every library method a branch calls; count real tokens of real data (/proc/locks); ask "does anything call this" for every new symbol; challenge a READY with one specific question.
8. Exit: Needs-work 0 only after the 3-outcome split; report discard rate vs goal; list pending pipeline redo branches and verify them as they land (they repeat defects too).

## Bucket: blocked tasks (STUB - fill in as learned)
1. Source: Job Status > Blocked tab (160 at the time); `queue/blocked/`; each has `blockedReason`, `blockedStage`.
2. Card: blockedReason class, stage, attempts, whether a known-fixed entry matches (`src/known-fixed-failures.js`), hub/stacked, age.
3. Outcomes: *requeued* (cause fixed), *kept blocked with notes* (needs owner/infra), *retired* (abandoned/withdrawn).
4. Ground truth: re-run the real check (`applies()` in the known-fixed registry must re-run the real check so it never requeues something the new code still rejects).
5. Recording: chat tools `requeue_blocked_task`, `withdraw_task`; dashboard routes (`/api/task/<state>/<id>/...`); never hand-move queue files.
6. Replay: requeue only after the failure CLASS is fixed. Standing owner rules: fix the failure class, never hand-fix one stuck task (feedback-build-the-mechanism); drain one bucket at a time (feedback-drain-one-bucket-at-a-time); cluster by failure class first.
7. Probes: does the "fix" actually change the reason when the task is re-run; check lane/avoidLanes/pinnedWorker so a requeued task is claimable.
8. Exit: blocked count by class trending to 0, each class has a mechanism or an owner decision.
OPEN: define discard-equivalent target rate; which classes are safe for the chat to requeue unattended.

## Bucket: needs-clarification tasks (STUB - fill in as learned)
1. Source: Job Status > Needs Clarification tab (53 at the time); NC triage sweep output.
2. Card: the question/ncReason, design-decision vs file-path vs stale premise, retry-exhausted flag, age.
3. Outcomes: *answered* (design decision given), *resolved* (path chosen, back to adhoc), *marked done* (already handled), *withdrawn* (retire), *kept with a sharper question*.
4. Ground truth: the code on the base today (is the premise still true?) - an NC task about a thing already fixed should be marked done, not answered.
5. Recording: chat tools `answer_task_clarification`, `resolve_task_clarification`, `mark_task_clarification_done`, `withdraw_task`; routes `/api/task/needs-clarification/<id>/resolve|answer` (plain `/requeue` refuses adhoc-shaped tasks).
6. Replay: `/answer` appends a HUMAN DESIGN DECISION block and requeues; `/resolve` wipes the failed attempt and lands in adhoc/.
7. Probes: owner-gated questions (approval, design decision) must go to the owner, never answered by the chat on its own.
8. Exit: no NC item older than N days without an owner question attached.
OPEN: which NC classes the chat may answer unattended.

## Operating rules that held for every bucket
- Verify what the chat says it did: read the state back from the UI. Observed: "recorded" without calling the tool (3x), recording when told not to (2x), acting beyond the question (filed a task, spawned background processes), advising `git push --force`.
- One chat driver at a time; a chat turn preempts lane drafts (starved lanes for 13-22 min with 3 drivers). Fresh chat per item; long chats go empty.
- The chat sandbox is read-only: it cannot run `git merge-tree` or tests and will guess. Use the card's badges (or your own git) as the truth.
- Pace in bursts: verify, then a 20-25 min quiet window (`scripts/poll.sh <min>` with run_in_background); re-list before posting (heads move, triage-queue regenerates, the owner merges).
- Save state to the memory file at every checkpoint; keep a live friction list.
- Never click the destructive Merge/Discard buttons; flags only, unless the owner says otherwise.
