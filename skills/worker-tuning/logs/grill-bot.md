# Grill bot (answers design and needs-work questions as the owner)

Read from code, commits and notes on 2026-12-14; nothing was run. "Model" rows are absent: none of these was the model alone.

| Kind | Fault | Fix or technique |
|---|---|---|
| evidence | A usage check that had not run counted as "nothing unused"; a dead module passed | Unknown is not zero (grillbot e4599bd) |
| evidence | The gate used facts the model never saw | Put them in the prompt (47379df) |
| evidence | Holds whose branch was gone or moved were still asked | Check before asking (654c47f) |
| answers | Only merge and discard offered: 62 of 68 said merge, 3 of 21 matched a hand-read truth set | Add "hold" and define all three |
| question | Every needs-clarification row went to the owner; failed lanes are not questions | Own classifier with "not a question" (fe2685b) |
| checker | The model's confidence level and citations did not separate right from wrong | A gate in code on the evidence; stricter for irreversible answers |
| checker | One unknown citation flagged a grounded answer and hid 76 of 122 | Flag only if none is known (2ef5c78) |
| checker | Hard-stop words matched code | Strip code and paths first (4dfe2ce) |
| checker | 76% agreement looked good; always agreeing scored about 77% | Compare with the dumb answer |
| checker | Cases that produced the rules inflated the score | Mark them and leave them out |
| plumbing | A cold model timed out and left permanent failed rows | Warm-up, longer timeout, retry (b0fc866, bd6fb00) |
| plumbing | A wrong model key failed every call while tests passed (19a85f0) | One real call before trusting a run |
| plumbing | No context size set: the model reloaded and other lanes slowed from 9 s to 146-208 s | Set it (ce28c74) |
| plumbing | Calls cut off by higher-priority work were stored as answers | Ask again, at most twice |
| plumbing | 1,171 empty rows in a shared ledger | One file per kind, never write empty (34f39d7) |
| plumbing | A stand-in's record keys differed from real ones: 0 of 36 lookups matched | Test against real records (5f246ec) |

Tooling: `decided_replay.py run` sends the case without the rules or answer format, so it cannot be used as it is. `replay.py`, `score.py`, `outcome_score.py`, `check_score.py`, `promotion_report.py` look usable.
