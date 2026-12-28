# Merging: how a branch gets into the base branch

## The normal path (you do nothing)

1. A task is applied: its record is in `queue/done`, its branch `agent/<task id>` is on origin.
2. The **verifier** re-checks the branch and records a verdict: `merge`, `needs-work`, `hold` or `discard`.
3. The **checker** and then the **merger** (pipeline-ops workers) merge branches that carry a merge verdict, through the dashboard's merge route.
4. The dashboard updates the project's checkout and stamps the task record.

Give this 30 minutes after "applied" before you look closer. Successful steps need no action from you.

## A branch is applied but not merged after 30 minutes

Work down this list and stop at the first line that is true.

| Check | How | If true |
|---|---|---|
| The dashboard is not healthy | `scripts/dash.sh health` | `references/dashboard-health.md` first. Nothing merges through a sick dashboard. |
| The branch has no verdict yet | Unmerged Branches tab, or `<pipeline>/queue/branch-verdicts.json` | The verifier has not reached it. Read the last rows of `verifier-ledger.jsonl`. Wait if it is working through others. |
| The verdict is `needs-work` | same | The redraft sweep will requeue the task and delete the branch. Nothing to merge. Read the reason: if it is wrong, tell the owner. |
| The verdict is `hold` | same | A person decides. It is in the hold pool (skill `review-holds`). Not yours to merge. |
| The verdict is `merge` and the merger has no row for it | last rows of `merger-ledger.jsonl` | The merge loop is slow or stuck. Use `scripts/merge_ready.sh` (below). |
| The SAME refusal text is on every branch | `grep -c "<text>" merger-ledger.jsonl`; find the last `"outcome":"MERGE"` row | The merger is broken, not the branches (it was blind for 3 days in November). File friction, premium; tell the owner. |

## Merging a ready branch yourself (allowed since 2026-11-30)

The limits are in SKILL.md, Merging: safety-check code follows `merge-safety-check-code.md`; permission code and hard stops need the owner's yes for that branch.

The owner said: "Anything that is ready to merge now and is simply just waiting on a slow loop. Go ahead and merge it."
Ready means: it has a merge verdict from the verifier, the Needs-Work worker or a person, AND it passes the check below.
For a branch you carried by hand, the verdict is the one `merge_ready.sh` records after its own check; give the reviewed diff so it can prove the branch was not changed after review.

```
cd ~/.claude/skills/feature-manager/scripts
CHECK_ONLY=1 ./merge_ready.sh <repoRoot> <base> <words in the branch name> <reviewed diff or -> <test command>
./merge_ready.sh <repoRoot> <base> <words in the branch name> <reviewed diff or -> <test command>
```
- `<words>` must match exactly ONE remote `agent/` branch. The script lists them when it does not.
- `<test command>` runs in a scratch checkout of the trial merge. Use the tests that cover the change:
  `python3 -m unittest discover -s tests` (grillbot), `node --test src/<name>.test.js` (node repos),
  `{AM_REPO}/.venv/bin/python -m unittest discover -s python/dashboard -p "test_<name>*.py"` (dashboard).
- If tests fail that ALSO fail on a clean checkout of the base, they are not caused by this branch. Say so, name them, and use a test command that leaves them out. Never call a branch ready with a failure you have not compared to the base.

What its answers mean:

| It prints | Meaning | Do |
|---|---|---|
| `ALREADY MERGED` | the commit is in the base | nothing |
| `NOT READY: ... differs from the reviewed patch` | someone changed the branch after review | read the branch again; do not merge |
| `NOT READY: the trial merge ... conflicts` | the base moved | the task needs a redraft on the new base; record `needs-work` with the conflicting files |
| `NOT READY: the tests do not pass` | see the log path it prints | fix or compare with the base, as above |
| `REFUSED` | the dashboard does not list the branch as a current, conflict-free merge | wait 2 minutes, run it once more (it asks for a fresh scan each time). Twice refused: `dash.sh health`, then tell the owner. Never force. |
| `409 ... mid-apply` | the apply loop held the lock | it retries by itself after 30 s |
| `no clear answer ... waiting` | the request timed out on your side | it waits up to 25 minutes for the merge to land. Do NOT run a second copy. |
| `MERGED` | done | bring the project's checkout up to date if the report needs it: `git -C <repo> merge --ff-only origin/<base>` (only when `git status --short --untracked-files=no` is empty) |

After a merge into a repo whose code runs as a service (dashboard, a worker, a plugin): the checkout must be current AND the service restarted
before the change is live. The dashboard reloads by itself when its checkout changes. Workers and plugins: see the owner's notes
(restart plugins and workers without asking after merging their code; the pipeline itself needs a yes).

## Verdicts

- A verdict labels a branch. It merges and deletes nothing.
- Record one only for a branch you read: `scripts/record_verdict.py <repo> <branch> <full sha> <merge|discard|needs-work|hold> "<reason>" ...`
- Reasons must say what you read, what you ran and what you did NOT run.
- **Discard = a verdict. Never the dashboard's Discard button, never `git branch -D`, never `git push --delete`.** Discarded branches are kept
  under `refs/discarded/<branch>/<time>` in the project's checkout on purpose.
- Do not record `merge` on work you cannot judge. Leave it on hold and tell the owner why. Examples from 2026-11-30:
  a new module nothing uses (piece 1 of an unfinished hub) is NOT a merge; a change to when a real email address gets suppressed, with no test, is the owner's call.

## Merging with plain git, outside the dashboard route

**Only with the owner's yes for that one merge.** It was needed twice on 2026-11-30, both times for the fix that the merge route itself needed.
If the owner says yes, do exactly this and nothing more:
1. `CHECK_ONLY=1 merge_ready.sh ...` must print READY.
2. Take the apply lock: `flock -w 300 ~/.local/state/agent-manager/locks/apply-task.lock` around steps 3 to 5.
3. In a scratch worktree at `origin/<base>`: `git merge --no-ff origin/<branch>` with a message that says it was merged by hand, outside the route, on the owner's approval, and names the task id.
4. Check the merge commit's parents are exactly the base and the branch. Run the change's tests on the merge commit.
5. `git push origin HEAD:<base>`, fetch, confirm the branch commit is in `origin/<base>`.
6. Fast-forward the live checkout (`git merge --ff-only`) only when it is clean and on the base branch.
7. Tell the owner what the route would have done that you did not: the task record has no merge date, the branch is still on origin.
Then `scripts/dash.sh watch` if the repo was agent-manager.
- 2026-12-23 (session 73162fd0): merging over a standing needs-work on the owner's yes: REPLACES_TIME=<verifiedAt> SUPERSEDE_REASON=... merge_ready.sh. A repo registered twice (clone projects) has two stores with different times; use the one for the repo path you merge, read from <repo>/queue/branch-verdicts.json. After a merge the branch ref may be gone: check the head sha is on the base, not the ref.
- 2026-12-24 (session d770a02d): a hold that waits on the owner must say so in its reason ("the owner saw this and did not approve it"). One that said only "needs the owner's yes" was replaced by another terminal under the general merge-after-tests rule and merged. Before replacing a chat hold, ask the terminal that set it whether the owner has already answered. Stored verdicts are nested branch > commit > verdict: read both levels before saying a branch has none.
- 2026-12-24 (session d770a02d): merge_ready.sh stops on a failure that clean master has too. Prove it on master by running that one test alone (`--test-name-pattern`), then resend with `--test-skip-pattern="<its name>"` and say so in the reason. Search the queue before filing a lesson as a new request: two terminals saw the same hold incident and one had already filed it.
- 2026-12-24 (node session): a needs-work verdict does not mean somebody repairs the branch. needswork-ledger.jsonl showed 227 visits to 30 branches while 367 waited: each merge reopened every settled row (the base commit is part of factsKey). Fix 1798116421864. Until it is live look for the branch in that ledger; no row = nobody looks at it, so amend or requeue its task instead of waiting.
- 2026-12-24 (node session): a gate change that waits for the owner's yes gets a chat HOLD as soon as its review passes; an approved branch can merge by itself.
- 2026-12-24 (node session): a merge refused by ONE test that passed minutes before: read the log it names, find the race, and make it happen on purpose before retrying (here: a stand-in for git that writes without pause; a gentle one proved nothing). Run it several times on three copies: clean base, base + branch, base + branch + repaired test. If clean base fails the same way, the branch is not at fault: leave that one test out with --test-skip-pattern, say so in the merge reason, and file the test repair (premium when it stopped a merge).
- 2026-12-25 (measured, 12 h): when the ready pool grows, read the LAST checker answer per branch before blaming speed. 82 branches were approved and 86 parked as LEAVE-FOR-OWNER, all 86 for 'mutant check insufficient' (320 of 351 such parks tried no mutant at all). The block came in with pipeline-ops 5cb5caed (2026-12-24) and reverses the owner's 2026-12-06 route (merge plus a follow-up test task) in codeRoute, src/checker-decide.js. Undoing it is the owner's decision. The checker itself was idle between results (`result: idle` in checker-drain.log; median check 5 s, p90 200 s), so more checker slots do not help while this holds.
- 2026-12-25: the verifier judged 243 branches 617 times in 12 h (170 repeats on the same base, 204 because the base moved); one trial-pool branch 108 times because its verdict POST timed out after 60 s each time.
- 2026-12-25: owner yes in chat to put the 6 December route back (under 3 mutants tried: merge plus a follow-up test task). Task ...-1798205753336. The block had come from a session's fault report, not the owner: a task text that says 'per the human decision' is not proof; find the answer itself. A change to the checker's rules needs RULES_VERSION in src/checker-evidence.js raised, or parked branches are never judged again. Follow-ups for tests-only branches would repeat without end, so there is none when nothing can be mutated.
- 2026-12-25: a merge_ready.sh run that ends with exit 137 was killed by the pipeline's orphan cleanup (src/dead-process-check.js): it SIGKILLs any process whose command line mentions `local-draft.js` and has no live worker above it. Never put that file name in --reason, a test command or any long-running command line, until the fix is live. A mutant run with no '# pass' line is no result, only a run that was cut off: narrow it with --test-name-pattern and repeat.
- 2026-12-25 (measured): of 706 branches marked needs-work, 371 were there ONLY for age ("stale vs master: N commits behind"), all listed without a conflict. Such a verdict (source `deterministic`) says nothing about the code: read, test and merge as usual. Fix: chain ...-1798162521567.
- 2026-12-25: 735 records waited in queue/review (20 premium, median 9 h). A lane that builds and reviews reviews nothing during a long build; when cloud lanes are out of usage, reviews fell from about 55 an hour to 13 to 32. Count queue/review before blaming the merge loop; the chain that lets a node review is ...-1798109070505-5 then ...-1798108447724 and ...-1798108454453.
- 2026-12-25: a task whose history repeats 'stamped for node X' / 'unstamped' is in a carry loop: the overseer reserves it, the node's named pull is refused, the reservation is taken back (863 times in one record). The registry log says 'claimNamed is not available'.
- 2026-12-25: one agent-manager merge takes 6 to 8 minutes, nearly all of it in merge_ready.sh's scan loop: the dashboard scan of 918 remote agent branches passes its 30 s limit at load 35 to 40. Task ...-1797382422578 owns that. The merge checker's own decision or another session counts as the second reader for checker code.
- 2026-12-25: merge_ready.sh no longer waits for a branch scan. The merge route stopped reading the whole list the night before (merge_gate_rows), so merge_branch.py --direct checks the one branch: saved chat/manual merge verdict for the full sha, remote head equal to it, clean git merge-tree (1.6 s). A scan runs only when the verdict is not saved yet. Before fixing a slow step, check which caller still needs it.
- 2026-12-27: "REFUSED: verdict is merge from worker, need a current chat/manual merge" does NOT mean the checker overwrote the chat verdict (the store never lets a worker verdict replace a person's). The branch was too new for the dashboard's list, so the chat verdict was parked in queue/pending_verdicts until a scan. merge_ready.sh now looks in the store and records again. Check the store and the verdict_recorded lines in queue-events/journal.jsonl before naming a cause.
- 2026-12-27 (Student skills session): merge_ready.sh that waits long after READY may have been refused, not be slow. Piped through `tail` it shows nothing until it ends: write its output to a file instead. While it waits, search the queue for a task about the merge route itself; that evening the route refused every chat verdict and the fix was already in another terminal's hands.
