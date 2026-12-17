---
name: backlog-processor-chat-only
description: Long-running backlog processor WITHOUT file access - the operator acts strictly as a human user of the agent-manager dashboard and the chat plugin, so the run measures and tunes the chat system itself. Drains the Unmerged Branches Needs-Work pool now; blocked and needs-clarification buckets next. Use when the goal is to test the chat, or when file access is not allowed.
parents: [Developer]
---

# Backlog processor (chat only, no file access)

Read `../backlog-processor/REFERENCE.md` first (buckets, three outcomes, ground truth, recording, replay). The purpose of this variant is to find out how far the chat plugin can carry a backlog by itself, and to produce an honest friction list. Quality still matters: the operator verifies every outcome, but only through what a human user can see.

## 0. Rules of this variant
- Allowed: the browser (Claude in Chrome if its tools load, else the headless-Chromium drivers), the chat plugin, reading the dashboard pages, task logs and chat logs through the UI, waiting.
- NOT allowed: git, the test runners, reading or writing repo files, the dashboard's HTTP API, queue files. If you catch yourself wanting one, that is a FRICTION ITEM (record it: "a human operator needed X and could not get it from the UI").
- If the chat cannot give an answer you can trust, the outcome is *kept with notes* (needs-work), not a guess. Say plainly in the report which outcomes rest only on the chat's word.
- Start of run: confirm with the owner the bucket, the budget (use all of it), whether `AGENT_MANAGER_DEFECT_READMIT` is on (old branches get deleted on requeue), and where the friction log goes (memory file; no repo writes in this variant).

## 1. Procedure
1. Snapshot the bucket from the tab text into a local working list (the working notes live in the scratchpad; that is not repo file access).
2. Ground truth = the card badges (behind N, "will conflict", hub mid-flight, "no task record found") and what the chat shows from real command output. Do not accept a chat claim about conflicts: its sandbox cannot run `git merge-tree` and it guesses.
3. Per item, a FRESH stateless chat (`scripts/ask.mjs`), no-recording prompt first: stat, diff, who calls each new symbol, does each called method exist (grep), tests, premise present on base. Then PROBE: pick the one claim the verdict hinges on and ask a specific verifying question (the chat answers READY too easily).
4. Decide with the three outcomes. Record by a stateless chat prompt: do NOT call list_unverified_branches, get the sha with `git rev-parse origin/<branch>`, call record_branch_verdict, quote the tool message. Read the tab counts back after each batch; re-record failures; check for verdicts the chat recorded when told not to.
5. Replay: needs-work notes flow to the defect-readmit sweep if on; no task record -> ask the chat to `search_tasks` then `queue_reviewed_task` (say explicitly when an existing hub is the defective branch and is not a duplicate). Verify what it filed in the Adhoc tab.
6. One chat driver at a time and quiet windows for the lanes (`scripts/poll.sh 20` in the background). Verify pipeline-built redo branches the same way when they appear.

## 2. Friction log (the main product of this variant)
Record per item: what you asked, what the chat did (tools run, tokens/time), whether the answer was right, how you found out, severity. Standing categories from 2026-10-29: empty reply (footer only), false "recorded", recorded when told not to, acted beyond the question, READY for a defective branch, guessed conflicts/behind counts, wrong data (e.g. a "10 field" claim), stalls to the 600 s cap, lane preemption, missing tools (`check_branch`, merge gate), titles stay "New chat", dedupe by title. Compute rates at the end (empty replies per 100 turns, false-recorded per 100 recordings, wrong-READY per 100 verdicts) so tuning work can be compared run to run.

## 3. Report
Outcomes and rate vs goal, which outcomes rest only on the chat, the friction table with rates, the chat-system fixes this run argues for (ranked), pending pipeline work, and what the file-access variant should re-verify.
