---
name: backlog-processor
description: Long-running backlog processor WITH file access - drains an agent-manager backlog bucket (unmerged-branch Needs-Work pool now; blocked and needs-clarification tasks next) by combining the chat plugin's work with the operator's own git/test verification. Use for overnight or multi-hour runs when file access is allowed. For tuning the chat itself use backlog-processor-chat-only.
parents: [Developer]
---

# Backlog processor (file access)

Read `REFERENCE.md` in this directory first: it defines the buckets, the three-outcome rule, ground truth, recording and replay for each bucket. This file is the operating procedure for the hands-on variant.

## 0. Start of run (ask, then write down)
- Bucket to drain and the time budget (a long run uses the whole budget: when the bucket is empty, verify pipeline outputs and re-check the outcomes you chose).
- File access: yes (this variant). Is pushing resolved merge commits to a branch allowed? (Never to main/master. Ask once, per list of branches.)
- Is `AGENT_MANAGER_DEFECT_READMIT` on? Confirm the owner accepts the old-branch deletion before recording many needs-work flags.
- Save the start time and the plan in the project memory file; keep updating it.

## 1. Division of labour
- The **chat plugin** does the reading, the bulk recording and the task filing (that is the system under test and the cheap labour).
- The **operator (you)** is the verifier: for every item decide from evidence you gathered yourself (git diff/merge-tree, test runs in a scratch worktree, grep), not from the chat's recommendation. Use the chat's analysis as a lead, and its recording as the hand.
- Scratch worktrees under the session scratchpad only; remove them (`git worktree remove --force`, `git worktree prune`) when done. Never edit a live checkout.

## 2. Loop per bucket
1. Snapshot the bucket (parse the tab into `cards.json`: repo, branch, behind, conflict, reason, task-record?).
2. Triage with cheap evidence first: merge-tree + diff stat for ALL items in one script; this splits the pool into clean-small, clean-large, conflicting-single-file, conflicting-many.
3. Verify the clean ones for real: merge origin/base into a scratch worktree, run the covering tests (`node --test <file>`, venv python unittest, `tsc --noEmit`, script-style `python tests/test_core.py` for tokenfold). A passing branch is ready; record it.
4. For conflicting-single-file items: resolve in a scratch worktree, run tests, and (if the owner allowed pushing) push the resolution to the branch only, then record against the NEW head. Re-list first: a push changes the sha and the dashboard may need a minute to refresh.
5. For defective items choose per REFERENCE.md: needs-work with notes (default) vs discard (redundant/wrong/superseded). Write the reason so a redraft can use it.
6. Record through the chat (stateless asks, one driver at a time) or the verdict API when you are sure; read counts back.
7. Replay: requeue-with-notes path where a task record exists; file a task (via the chat, deduped by `search_tasks`) only where it does not. Verify what lands.
8. Quiet windows: `scripts/poll.sh 20` in the background while the pipeline works; verify new branches when they appear.

## 3. What the file access adds (use it)
- Prove or refute the chat's claims in minutes: grep the vendored library for the method an adapter calls; run the validator on the repo's own fixtures; run the suite on the merged tree; compare a real token count.
- Find wrong discards: in the 2026-10-29 run two comment-only branches had been discarded only for staleness; a merge-tree + diff pass over all discards found them.
- Resolve trivial conflicts instead of retiring sound work (a notes string, a README section).

## 4. Drivers
`scripts/ui.mjs` (one-action-per-call dashboard driver, steps like `click|Unmerged Branches`, `text|#main|6000`), `scripts/ask.mjs` (stateless asks to a fresh chat; `PROFILE=<unique> ITEMS=<json> BP_DIR=<dir> node ask.mjs`), `scripts/poll.sh`. Playwright comes from `{REPOS}/uxforge/node_modules/playwright-core` with the installed headless shell (see the executable path in the scripts).

## 5. Report at the end
Counts per outcome and the rate vs goal; what changed from the first decision and why; what is pending in the pipeline; friction found; what the next bucket needs.
