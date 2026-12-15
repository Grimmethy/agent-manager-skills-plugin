# Hub split cause step (agent-manager-pipeline-ops src/yield-hubs.js, inside the yield worker)

Question: what would have let this request be written or cut as tasks that each fit one pass? Asked only about hubs the script left unexplained (about 500). Never run on real records (the worker is dry-run; this step runs only when on).

Read on 2026-12-14 before any model call (step 2 of the skill), the five newest unexplained rows. One line per fault; nothing fixed yet.

| Kind | Seen | Fix proposed |
|---|---|---|
| evidence | The pieces are not shown, so "several behaviours" and "split not needed" cannot be judged | Show the piece titles and the plan steps |
| evidence | The request shown can be one step of a chain ("Step 5 of 5"), not the request that was split | Take the whole request from the chain text, as the row script does |
| evidence | The text is read as it stands today, with later decision blocks appended | Show it as filed |
| evidence | Plan steps and criteria that were not recorded show as 0 (124 and 154 of 502 rows) | Say unknown |
| evidence | A request cut at 6000 characters is not marked as cut | Mark it |
| plumbing | A record with no request text (an import task) would be stored as "its record cannot be read" and never asked again | Read the text from where that task type keeps it, or count it apart |
| answers | No answer for a split that was right (the work cannot be smaller), and "several behaviours" overlaps "not needed" without the pieces | Owner to agree the list |

Cases: none yet (needs the fixes above first, then five agreed answers).

2026-12-14: the evidence and plumbing rows above are fixed (pipeline-ops merge 0f095c2c; chain step titles read from the cut event, an imported item's source-project file no longer listed as named). Same five records rebuilt and read; no model called. The answers row is open: proposed a sixth answer "the split was right" to the owner with five cases.
