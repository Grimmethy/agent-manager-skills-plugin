# Merging without asking the owner

Owner, 2026-12-22: "We need a process that allows you to decide to merge things without asking me. We already have the merge loop. You can go ahead and use it as inspiration." Asked whether to put the steps below in force, safety-check code included, the owner answered the same evening: "Go ahead with the merge changes".
It covers the operator terminal that looks after the critical slots. The dev manager role takes it over only when the owner says so. It ends when the owner withdraws it, or when the steps are checker code.

## Every branch
1. The version merged is the version tested (compare the head right before the merge).
2. The whole diff is read. It does what the task asks and nothing else; no secret, no risky line.
3. The trial merge is clean. Its own tests pass and finish; any other failure also fails on the clean base.
4. The new tests fail on the old code (put the old source files back in a scratch copy and run them), or the merge checker's mutation test passed.
5. Read who put any hold on it and why. A hold for a defect is not lifted until the defect is shown fixed.
6. The merge record says what allowed it: `merge_ready.sh --reason "..."`, never the default wording.

## Also, when the code is itself a safety check
7. Replay old and new code on recent real cases. One case the old check rightly caught and the new one lets through = no merge; send it back with that case. No real cases to replay = this step is not met.
8. A second reader who neither wrote nor repaired it agrees (the merge checker's own decision, or another role or session). A disagreement goes to the CEO role.
9. After the merge: restart what loads it, read its first real decisions, and revert it if it lets through what the old one caught or stops good work.

## Still the owner's yes
Money; anything public; permanent deletes; product choices; access to secrets or accounts; switching a lane, worker or mode on; what a session, chat or role may run or approve (this page included).

## Record
One line per decision in the dev manager case record (evidence per step, merged or not, result later), and a daily list to the owner of what was merged and why.

## Learned
- 2026-12-23 (session d770a02d): replay with the environment of the RUNNING process (`tr '\0' '\n' < /proc/<pid>/environ`), not your shell's. A replay on 522 real branches matched the old list, but every new field was empty: the running checker lacked a setting that another drain has. "Same as before" can also mean "does nothing", so check that the new behaviour appears at least once on real records. The unit tests passed because they injected the data.
- 2026-12-23: additive code whose setting is missing may merge (nothing reads it yet); file the missing setting as a fix that blocks the step that will read it.
- 2026-12-23: when a prerequisite merges, compare what it really built (route shape, file it writes) with what the waiting piece expects before sending that piece back. One route stored tags in request.md while the reader looked only in checklist.md.

## Learned
- 2026-12-23 (session d770a02d): read the newest branch-verdict line in the task record right before recording merge. An owner yes from an earlier list does not cover a defect found after it: a needs-work was replaced this way, the branch merged, and the owner had it undone.
- 2026-12-23: for a check that reads wording, have the second reader try text AFTER the subject as well as before it, and every negation with every accepting rule. A list of banned wordings failed twice; accept only the clear forms and flag the rest.
- 2026-12-23: undoing a merge: the repair built on the merged version then conflicts with master. Hold it, combine original and repair in one commit, test and read the pair, and send that back as the base.
- 2026-12-23 (session d770a02d): step 3 means every test file that uses a changed file (`git grep -l`), Python tests of a page template included, each compared with clean main. The files in the diff are not enough.
- 2026-12-23: "REFUSED: verdict is None from None" right after the verdict was recorded: check queue/branch-verdicts.json; if it is there, the dashboard's branch list is old. Scan the project, wait until the list shows the verdict, then ask once more.
- 2026-12-23 (session d770a02d): for a check that stops loops, passing on past false stops is not enough: have the second reader simulate each automatic requeue path with the real code. The repeated-claim change fixed all 14 real trips and still opened an endless loop (premature budget tags).
- 2026-12-23 (session d770a02d): a history note that says "manually requeued" or "resolved" does not prove a person acted: the overseer and the hub worker use the same routes. Before a safety check trusts a record's words, list every caller that writes them. Also try the owner's own path: a new refusal of merges would have refused the owner's Merge button.
- 2026-12-23 (session d770a02d): repair of a loop guard: count something as a new try only when its words are new on that task (whole history, not the window), then replay the real loop AND the real false stops with the old and new code; both must come out right.
- 2026-12-23 (session d770a02d): a check can pass all its tests and never run on real work: the second reader must find the call site for the REAL path (adhoc splits leave through another function) and count recorded refusals since it was wired. None at all is a warning.
- 2026-12-23: a new refusal needs every caller read first: who retries, who stalls silently, who parks the request and applies it later. Reuse the reader's surviving mutants as the proof of the repair.
- 2026-12-23: a branch that already has a worker's merge verdict merges by itself. Put a chat HOLD on it before the second reader starts and KEEP it a hold when the reader says no: a needs-work is picked up by the Needs-Work worker, which re-tests it, records merge signed as chat, and it merges (split check 1797147840147, seven minutes; fix filed in pipeline-ops).
- 2026-12-23 (session d770a02d): replaying a loosened check means printing, for each newly passed case, the exact LINE that let it pass. Counting names and seeing "none was wrong" missed that 35 of 40 passed for the wrong reason (made-up value check). Test the near misses too: the same text as a use, an argument, a comment, a string.

**2026-12-23, owner:** "You don't have to ask me if you can merge so long as you run the tests." A merge no longer waits for the owner; every step above still has to pass. A real product or money choice inside a branch is still brought to the owner as that choice, not as "may I merge".
- 2026-12-24 (session d770a02d): the second reader found three ways a check I had designed myself lost real criteria (a filter running after the tag, a drop branch, a retry whose plan has no steps) after my replay over 360 records looked clean. A replay shows how often a rule fires, not what it does to text further on: ask the reader for every caller, the filters that run AFTER the change, and the retry path.
- 2026-12-24 (session d770a02d): a text that a check rewrites must be rewritten LAST. Twice a filter further on read the rewritten text and dropped a real requirement; list every filter in every caller, not only in the changed file, and test through the outermost exported function.
- 2026-12-24 (owner, to the node session, asked whether the fact-check gate may accept names that stand only on unchanged or removed lines of a draft's diff): "Yes, that's fine". Covers branch ...1797987942407 only; a second reader's agreement was still asked for in the channel, and the chat hold stays until it is there.
- 2026-12-24 (node session): replay of the made-up value gate, 4 seconds for all queues: take every record that contains 'ungrounded-field: ', rebuild each draft as implementResponse + '=== DIFF ===' + rawDiff (also draftAttempts and setAside), run checkGroundedValues(draft, title + rawText) from an old and a new worktree WITHOUT repoRoot (stricter, shows more), and print for each freed name the line that freed it and whether git knows it. Result: 433 flagged drafts, 415 still flagged, no invented name freed. A probe draft must hold '=== DIFF ===', or the new code sees no diff and nothing seems to change.
- 2026-12-24 (node session): the second reader earns its place. My replay (433 drafts), 12 near misses and 4 mutants all came out right, and the other session still got an invented name through in five ways (object destructuring, any fs.constants member, a string in a later bracket or a comment, a context line plus a new added use, a quoted DIFF marker). A replay holds only drafts that were stopped, never new inventions: ask the reader to ATTACK the change, not to read it. When the owner's yes says "only", test the word "only".
- 2026-12-25: before writing an exception into a checker task, count how many real parked branches it would cover. "Nothing here can be mutated" (noTokens) covered 53 of 71, because the check knows only eight fixed JS strings; the second reader found it, and the exception was withdrawn before the build.
- 2026-12-26 (session 25fb4dcf): I asked the owner to allow ...1797987942407 although this page already said it was attacked in five ways, and master 5dd3f9a18 had replaced it two days earlier. BEFORE asking about a held branch: search this page for its id, and `git log origin/<base> --oneline -- <its files>` since its base for a commit that does the same work. The merge was refused: master flags all the invented names, the branch accepts five. Replay without the repo lookup shows many real names as flagged; the live gate looks them up.
- 2026-12-27: a replay with ZERO differences on 3,041 real records proved nothing (the new behaviour never appeared, because the known case had been reworded). Then try the ways an honest text writes the same thing: a path in Markdown bold, in backticks, at the end of a question, each with a file that does not exist, in the form the check's own tests use, and with one plain case that MUST be caught by both. Bold let an invented file through; sent back.
