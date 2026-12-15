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

## Run 1 and 2 on the first five cases (2026-12-14, first tier ornith:35b, escalation claude-sonnet-5-5)
| Date | Kind | Seen | Fix | Result on the same cases |
|---|---|---|---|---|
| 2026-12-14 | answers | No answer for a split that was right | 'the split was right', files no fix (owner agreed) | used once, wrongly, with a non-proof: refused |
| 2026-12-14 | plumbing | Replies copy 'name: meaning'; all 8 real replies were rejected while tests passed | name is read before the colon | run 1: 0 read; after: read |
| 2026-12-14 | checker | A quote of several shown lines was rejected | each line must be shown | case 3 escalation now read |
| 2026-12-14 | checker | Most requests name no file, so 'none named' as proof carried 2 wrong answers | counts only when the plan or pieces turned up files | cases 2 and 5 now escalate |
| 2026-12-14 | model | First tier answers 'files not named' on 3 of 5 (4 of 5 name no file) | open | first tier agrees on 1 of 5; accepted: 1 wrong (case 1), 1 right (case 4) |

## Cases (first five; answers agreed by the owner 2026-12-14; they shaped the fixes, so passing them proves little)
| Record (id ends) | Right answer |
|---|---|
| 1795856538326 | the split was not needed |
| 1797109958050#chain1 | several behaviours in one request |
| 1795869129463 | the split was not needed |
| arch-import-anomalyco-opencode-161 | files not named in the request |
| 1797102892680#chain1 | several behaviours in one request |
