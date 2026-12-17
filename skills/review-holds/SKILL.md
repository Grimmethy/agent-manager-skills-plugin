---
name: review-holds
description: Work through the Hold pool of Agent Manager's Unmerged Branches using the grill-bot review screen (:7467) - pre-screen every bot-answered hold with the dossier signals and a covering-tests differential, read the clean ones, Accept only where you independently agree with the bot, leave doubts on hold, then SEND the decisions to the dashboard as branch verdicts (merge and discard) so the branches actually leave Hold. Use when the owner says "go through the hold pool", "review the holds", "check the next N grill bot verdicts", "send the merge verdicts", or "move the discards". Never merges, never deletes a branch, never presses the dashboard's Discard button.
parents: [Developer]
---

# Review the Hold pool

An **Accept on the review screen only records a decision.** The Hold pool does not change until the decision is **sent** as a branch verdict
(step 6). Say this to the owner up front; on 2026-11-24 the owner saw the pool unchanged after 20 accepts because nothing had been sent.

## Hard rules
- Accept ONLY where you independently verified the bot's verdict. Disagree or doubt -> leave it undecided (stays in Hold) and say why. Never record a
  decision you disagree with. Never answer a hard-stop or low-level item on the owner's behalf: the owner's words decide those.
- A verdict (merge or discard) only recolours the branch card. It merges nothing, deletes nothing, moves no remote ref. The merge loop merges afterwards.
- NEVER press the dashboard's Discard button (it deletes the remote ref and archives the task). The discards pool is held on purpose for the
  investigate-discard loop. "Moving the discards" means a **discard verdict** (step 6), nothing else.
- First line of a UI session states its mode (Verify or Walkthrough). Stub native dialogs (`window.confirm=()=>true`), never click them. Say any workaround.
- Run the prescreen as ONE detached process (below); two copies corrupt its results file. Do not `pkill -f` a pattern your own shell command contains.

## Steps
1. **Count first.** Note the dashboard's Hold count and the screen's summary line (`N holds · U undecided · A accepted · C changed`). Items with no bot
   verdict stay held (nothing to agree with).
2. **Pre-screen all bot-answered, undecided holds** (about 30 s each, 20-30 min for 45):
   `OUT=<scratchpad>/holds; mkdir -p $OUT; setsid nohup python3 ~/.claude/skills/review-holds/scripts/prescreen.py $OUT > $OUT/prescreen.log 2>&1 < /dev/null & disown`
   Arm a Monitor on the log. It records, per item: branch gone / head moved since the bot answered (both -> never acceptable), retired hub, unreferenced
   new files, unused symbols, behind count, and the covering-tests differential (new failures on the trial merge vs the base).
3. **Triage the table.** Disagree without further reading when: a NEW covering-test failure; a new code file nothing loads (`unreferencedNewFiles`);
   a retired/abandoned hub whose first piece is the only one built; the trial merge conflicts. These signals had zero false alarms on 16 owner-decided holds.
4. **Read every remaining branch in full:** `python3 ~/.claude/skills/review-holds/scripts/view.py $OUT 40 <idprefix>...` (title, hub pieces, stat, diff).
   Then verify what the signals cannot: run the project's own checks on a trial merge in a scratch worktree (typecheck, the new test, the CLI/call path
   against the function signature, a migration against a throwaway database), and check what calls new code on the branch AND on master.
5. **Record on the screen, through the real UI.** Per item: find its form by id and press Accept (or Change) with JS `.click()` on the button inside the
   form that contains the id; confirm with the summary line. Leave doubts undecided.
6. **Send the decisions** so branches leave Hold:
   - merge: the screen's own "Send merge verdict to the dashboard" button, one per item (loop: press the first, wait 4 s, repeat). The result is in
     `features/grill-bot-auto-grill-that-answers-as-the-owner/review-actions.jsonl` (`ok:true, status:200`). Not the "failed" text in a card: that is old record text.
   - discard: `python3 ~/.claude/skills/review-holds/scripts/send_verdicts.py --kind discard` (dry run), then `--apply`. WORKAROUND, say so in the report:
     the screen refuses to send discards ("done by hand in the dashboard"). Same guards as the screen: the branch must exist on origin and its head must equal
     the reviewed sha. `--kind merge` and `--kind both` exist too, but prefer the screen's button for merges.
7. **Verify in the dashboard.** Open Unmerged Branches (all projects) and compare Hold / Merge / Discard counts with step 1. Hold should drop by the number
   sent. If the verdict route cannot be read back by URL, say the count is unverified.
8. **Labelled cases.** For each discard the owner confirmed, append a case with `investigate-discard/scripts/append_case.py` (root cause from its closed
   list, signals that were true, the bot's verdict, one checkable evidence sentence).
9. **Report:** per hold accepted / held / why, the before/after counts, stale rows (branch gone or head moved), workarounds used, friction found.
   File friction as tasks (one per fix, dedupe first, premium if it blocks).

## Known gaps (as of 2026-11-24)
- The screen cannot send discard verdicts (step 6 workaround) and lists rows whose branch is gone or whose head moved. Friction tasks filed in grillbot.
- The bot answered merge on 9 of 10 holds in the 2026-11-24 batch and the owner agreed on 4; the hard-check engine (grillbot) is being built to catch the rest.
