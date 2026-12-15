# Ask Cletus (assistant in the property app)

Read from code, commits and notes on 2026-12-14; nothing was run. No client text is recorded here.

| Kind | Fault | Fix or technique |
|---|---|---|
| evidence | Fixtures used made-up field names, so the model computed its own figure | Use the real field list, with a test that enforces it |
| evidence | It said "no record" although the data was there, unlabelled and cut off | Say what the list is, add totals (d88fe22) |
| question | It denied having history that was in the prompt | Name the block, say it has been read, repeat at the end (5bd2d91) |
| question | An instruction-style sentence was echoed back to the user | Give a quoted example reply |
| checker | Figures could be invented | Code checks them, asks once more, then builds the answer from data; test and live code share the check (df3e951) |
| checker | Internal ids and codes leaked despite prompt bans | Output filters, including across streamed chunks (368687b, 0d4bada, 7ab0172) |
| checker | Text planted in a data field was repeated despite fencing | Filter it before the model sees it (05e469f) |
| checker | Right refusals failed a pattern; one requirement was stale | Negation-aware checks; fix the check |
| model | Good at copying quotes, bad at long links | Code adds links |
| model | One pass can be luck, and history changes behaviour | Include a history turn; run hard cases three times |
| plumbing | A sleeping model showed up as failed cases | Count unavailable apart from wrong |
| plumbing | It agreed to change behaviour it could not change | The prompt states its limits; code performs actions |
| question | A walk through with realistic questions found faults the rule checks had not | Walk through as a user as well as running cases |

Harness: `cletus_adversarial/` in the chat plugin (scenarios with required and forbidden patterns, no reference answers, no judge model); live runs through the `pf-client-feedback` skill.
