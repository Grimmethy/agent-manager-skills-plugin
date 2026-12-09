# Filing through Feature Forge (http://localhost:7466)

Owner rule: feature requests are filed through the Feature Forge page in the real browser, with its Grill. Read the skill
`chrome-ui-session` before the first browser step, and say the mode (Verify or Walkthrough) in your first line.
If the browser is not connected after one launch attempt, say so and ask. Do not write feature files or call routes instead.

## Before you file: search (owner rule 2026-11-16)

1. `python3 scripts/feature_status.py --list` and the Feature Forge search box (type words, press Enter).
2. `grep -l -i "<two or three key words>"` over `queue/adhoc`, `queue/pending`, `queue/needs-clarification`, `queue/coordinating`, `queue/blocked` of the repo that owns the fix (search with the file and function names too, not only words).
3. If the same idea exists: UPDATE it, do not file new (owner rule 2026-12-01, standard operation): add an item or piece to that entry
   (its Grill with the `change` op and `pieces`, or Add item), add your sighting to the open task, set premium if it now blocks.
   File new only when nothing covers it; name the closest entry or hub in the request text and say why yours is different.
4. In the report, per item: what was searched, what matched, and "updated X" or "new: closest was Y".

## The steps

1. **+ New** (top left). Fill Title and the big text box, then **Create**.
   - First line of the text: `repo: <repo label>` (one repo per entry; a feature that touches two repos is two entries).
   - Write the text so a model that has never seen the system can build from it. Use these four parts:
     `SAW` (dates, ids, exact messages), `WANTED` (numbered, exact file names and behaviour), `ACCEPTANCE` (tests, the test command), and what is NOT part of it.
   - Check every file name and function name against the code before you write it. A wrong name makes the lane build the wrong thing.
2. **Grill** (flame button, top right) -> **Start the interview**. The model is the local one; a round takes 1 to 5 minutes.
   Wait for the reply to finish before clicking anything (the text stops growing).
3. **Answer its questions** in the answer box, send with Ctrl+Enter.
   - Start your answer with `(Answers written by the operator session, not the owner.)`.
   - Answer facts yourself. A real design decision or a hard-stop question goes to the owner: stop and ask.
   - End with: `Reply with ONLY the checklist-diff block, nothing before or after it.`
4. **Review proposal**. If it says `no checklist-diff proposal in this conversation yet`, the reply was not stored whole:
   send `Please send the checklist proposal again as ONLY the checklist-diff block.` and click Review proposal again when it has finished.
5. **Untick anything that is not real work** (the Grill sometimes adds an item like "triggers justification"). Then **Apply selected**.
6. **Save to interview**. (This switches the middle pane to the interview. Click `checklist.md` on the left to go back.)
7. **For every piece check two things on the page:** `Premium: on` if it blocks work, and the dependency shown under the item ("after FF-1").
   Click `Premium: off` to turn it on.
8. **File** each piece you want the lanes to build. A task id appears beside the piece.
9. **Check what was really written:** `python3 scripts/feature_status.py <words>`. Look at `premium` and `depends on` for each piece.
   If premium did not reach the record, set it with the premium route (`references/facts.md`) and say that you did.

## What goes wrong on this page (all seen, all still open on 2026-11-30)

| What you see | What to do |
|---|---|
| The answer box still holds your text after sending | It was sent (it shows in the conversation). Clear the box: click it, Ctrl+A, Delete. Do not send again. |
| `Error: undefined` under a reply | Ignore it if the reply text is there. |
| `no checklist-diff proposal in this conversation yet` | Ask for ONLY the block again (step 4). |
| You clicked Review proposal while the reply was still being written | Wait for it to finish, click again. |
| A second Grill in the same page never starts | Reload the page, open the feature, start again. |
| The piece text is thin (one sentence) | Lanes fail on thin text (empty drafts, invented file names). Put the rules and file names in the request and ask the Grill to copy them into each piece, or do not file that piece to a lane. |
| `Premium` or dependencies from the Grill did not reach the piece | Set them on the page before File (step 7), and check the record after (step 9). |
| The middle pane is blank for the checklist | Reload the page. |
| A native browser dialog would open (confirm, alert) | Do not click the control. It freezes the browser tools. Use the route and file the gap as friction. |

## Do not file a piece to a lane when

- You are carrying that piece by hand (the lane would build a duplicate; the carried record is the task).
- The piece depends on a judgement only you can make (a tuning step measured against your own data).
- Its dependency is not filed yet.
Say in the report which pieces you did not file and why.

## After filing

A filed piece sits in `adhoc`, then `pending`. If no lane takes it in 15 minutes: `references/lanes-and-projects.md`.
A lane that fails twice on the same piece (blocked, needs-clarification with an invented file name) means the piece text is not good enough: fix the text, do not keep retrying.
