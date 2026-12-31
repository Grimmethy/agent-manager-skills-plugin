---
name: verify-unmerged-branches
description: Verify every branch in agent-manager's Unmerged Branches tab for value and validity -- find each branch's hub, check the diff is behavior-preserving or correct, run the affected tests in a scratch worktree, catch duplicates and inert halves, and give a merge / hold / discard verdict per branch. Use when the user says "verify the unmerged branches", "check the unmerged branches", "another round of unmerged branch verification", "/verify-unmerged-branches", or asks whether an agent/* branch is worth merging. It records each verdict on the branch's card (border color + badge) through the verdict endpoint, and does NOT merge or discard unless the user then asks. Covers agent-manager specifically (paths, endpoints and field names below are that project's).
parents: [Developer]
---

# Verify unmerged branches

Produces a verdict for each pushed-but-unmerged branch: **merge**, **hold** (inert or waiting on siblings),
**fix first**, or **discard** (redundant). Verification never merges or discards, but it DOES record each verdict on the branch card (step 5) so the tab's
border color and badge reflect it. Merging and discarding are separate steps the user has to ask for, and in this environment they may be blocked (see "Acting on the verdicts").

The written rules this follows are in `docs/agents/unmerged-branch-review.md` (agent-manager repo) and the
"Recurring work processes" table in `docs/agents/codebase-map.md`. Read both first if the session has not.

## 0. Where things are

- Core checkout (interactive, also the running pipeline's source): `{AM_REPO}`.
  **Never edit or run mutating git ops in it.** Read-only `git fetch`, `git log`, `git diff`, `git show`, `git worktree add` are fine.
- The default branch differs per repo: agent-manager and the chat plugin use `master`; inventory, tokenfold, sceneforge, TaxHarvest, hygiene-style
  plugins etc. may use `main`. Never hard-code it: `scripts/todo.py` prints each repo's `base=` (origin/HEAD, else origin/main, else origin/master); use that for `base...branch` diffs.
- Helper scripts live in `~/.claude/skills/verify-unmerged-branches/scripts/` (todo.py, post_verdicts.py, candcheck.py, discard_stats.py); call them by absolute path.
- Live pipeline queue: `{AM_REPO}/queue` (the same folder: the second path is a symlink to the repos folder).
- Test runners differ per repo (verified 2026-10-24); run from a worktree of the branch:
  | Repo | Python | Node |
  |---|---|---|
  | agent-manager (core) | `<core>/.venv/bin/python -m unittest ...` | `node --test <file>` (worktree needs `ln -s <core>/node_modules node_modules`) |
  | agent-manager-chat-plugin-am | `<core>/.venv/bin/python -m unittest discover -p 'test_*.py'` (flat `test_*.py`; ~25 s, run the whole suite) | `node --test test/<file>.test.mjs` |
  | inventory-plugin | `PYTHONPATH=src python3 -m unittest discover -s tests` (no venv, no pytest; ~45 s) | |
  | tokenfold | `cd core && PYTHONPATH=. python tests/test_core.py` (script-style asserts, silent exit 0 = pass; neither pytest nor unittest finds tests) | |
  | cloud-providers, TaxHarvest-Cowork (`TaxHarvest/backend`), sceneforge `web/` | | `node --test <file>` (TaxHarvest has no `node_modules` in a worktree; pure-function tests still run) |
  Unknown repo: look for `tests/`, `package.json` scripts, README; never assume pytest. No harness for a file = say "not run" in the report.
- Hub/pipeline state for a PLUGIN repo is not in the core queue: the chat plugin's hubs are in `{REPOS}/agent-manager-chat-plugin-pipeline/queue/coordinating/`
  (pattern `<repo>-pipeline/queue/`). Search there, not `{AM_REPO}/queue`, for a plugin branch's hub.
- Scratch worktrees go under the session scratchpad, never under the repos disk. Remove them when done (`git worktree remove --force`, then `git worktree prune`).
- Do not use `pkill -f` / `pkill` with a pattern that also matches your own shell command; it kills the tool call (exit 144).

## 1. List what is actually unmerged

```bash
SK=~/.claude/skills/verify-unmerged-branches/scripts   # shell state does not persist: set it in every Bash call
python3 $SK/todo.py <scratchpad>/todo.json   # ALL projects, only branches with no verdict or a stale one; prints repoRoot, base, sha, ahead/behind, conflict flag
```

The bare `/api/git/unmerged-branches` lists only the ACTIVE project (which may not be agent-manager); `todo.py` uses `?projects=all` and
fetches each repo first. For the core repo you can also compare with `git branch -r --no-merged origin/master` (includes non-`agent/*` branches).

Note `agent/*` only appears in the tab. A `feat/*` or `fix/*` branch is unmerged but invisible there; mention it, and
review it only if asked. `ahead`/`behind`/`willConflict` come from the API; do not recompute them by hand.

Also check the previous round's memory file (`project-agent-manager-unmerged-branches-*.md`) so you can say which earlier branches are gone.

## 2. Per branch: hub context first, diff second

For each branch (this ordering is the whole point of `unmerged-branch-review.md`):

1. **Find the hub and siblings.** The subject often reads `HUBnnnn · k/n · title`. Then (in the repo's own pipeline queue, see step 0):
   ```bash
   grep -rl "<task-id or timestamp fragment>" queue/ | head
   ```
   A big stacked branch (many commits, `HUB0009-04` style ids) is the WHOLE hub's branch: check how many pieces are built vs open before saying merge;
   an incomplete hub is "hold" (a hold verdict, not needs-work) even when its suite is green. A small `Prerequisite modules absent` style branch may duplicate files the stack already holds: `git merge-tree` them.
   Hub files live in `queue/coordinating/`; a hub's `subTasks` array lists every sibling with `status`/`phase`. Some hubs
   are already in `queue/done/` (e.g. `function-length-fix-ac-N.json`, matched by `hubLabel`); search `queue/done/` too.
2. Read `promptContext.rawText` (the original ask), `subTaskProposals`, and `localVerdict`/`localVotes` (a hub can carry a
   verdict that its decomposition is incomplete or rejected).
3. **Then read the branch diff**: `git log --format='%h %s' master..origin/<b>` and `git diff master...origin/<b>` (three dots).
4. Classify: a sub-task may be the missing half of a sibling (looks like dead code alone), an **inert addition** (a helper nothing calls until a later sibling wires it), or a **duplicate** of another branch.

## 3. Verify by running things, not by reading

Use a scratch worktree per branch so nothing touches the live checkouts:

```bash
S=<scratchpad>; git worktree add -q --detach $S/w1 origin/<branch>; ln -s $PWD/node_modules $S/w1/node_modules
```

- **Run only the tests for the files the branch touches**, from the worktree (JS: `node --test <file>`; Python dashboard: unittest as above).
  Do not run all of `src/local-draft.test.js` on every branch; it takes minutes and can look hung. Run branches' suites in parallel with `&` + `wait`
  when they do not share files, and use a `timeout`.
- **Behavior-preserving refactors** (function-length decompositions): render the same fixed input on `master` and on the branch and `diff` the
  outputs. Set `AGENT_MANAGER_REPO_ROOT`/`AGENT_MANAGER_PIPELINE_DIR` to a temp dir first if the module reads config, and require
  `src/task-sources.js` before rendering. Identical output plus passing tests is real evidence; a passing suite alone is not.
- **Mutation check, routine for EVERY merge candidate that adds logic or tests** (not just test-only branches): in the worktree `sed` out one guard / lock /
  filter / new call, rerun that file's tests, expect a failure, then `git checkout -q <file>`. One mutation per distinct guard. A test that passes with the
  behavior removed is worthless, and a surviving mutation is a concrete needs-work reason (2026-10-24: a lock around get+add survived removal; an empty-date branch survived).
  Pure logging/docstring changes: instead run the code on a bad input (corrupt file) and show the log line.
- **Premise check, for any "fix X" / brain-dump branch**: first prove X is broken on master. Run the branch's NEW test file against an unmodified master worktree
  (copy just the test file in). If it passes there, the bug never existed: discard (2026-10-24: a `use.type` undefined guard; a `checkReady` throw-vs-return change).
  Likewise read the code the branch calls against the real dependency: grep the vendored library / installed module for each method used
  (2026-10-24: a dockview adapter called `addPane`/`onClose`, which the vendored API lacks, so merging it would have blanked the panes). Passing tests built on mocks do not cover this.
- **Two branches on the same file**: `git merge --no-commit --no-ff` one into a worktree of the other (then `git merge --abort`). A conflict
  means they are alternatives, not a pair. Compare them (e.g. resulting function length) and recommend one.
- **Candidate-doc branches** (`agent/triage-queue`, `Docs/*_CANDIDATES.md`): run `python3 $SK/candcheck.py <repoRoot> <base> <headSha> <doc path>`: it lists only the sections the branch adds and flags DUP-OF-BASE, DUP-IN-BRANCH,
  FILE-MISSING and SNIPPET-NOT-IN-FILE (OK still needs a read of the Problem text; a snippet can contradict it, and repeated titles can be one site). The dedupe key is file plus first identifier, so a candidate
  filed under a moved file path slips past it. Recommend cherry-picking only the genuinely new candidates.
- **Redundancy -> RED (discard).** A branch that is not worth merging must be recorded as a `discard` verdict (red border), not left yellow. Check
  each branch against these, and say which rule applied in the reason:
  1. **Superseded by an open rival.** Two branches from DIFFERENT hubs that conflict with each other
     (`git merge-tree --write-tree --name-only origin/<a> origin/<b>` exits 1 with `CONFLICT`) cannot both merge. If one rewires real code (removes
     non-comment, non-`module.exports` lines) and the other only adds unused helpers, the add-only one is redundant: red. Two add-only rivals, or two
     rewiring ones, are yellow "alternative to X: keep one" -- name the rival and recommend which. Never compare two branches of the SAME hub.
  2. **Superseded by a rival that already merged.** The change was already done another way on master (e.g. an inert `shouldPreliminaryDecompose`
     helper set when master already has `runPreliminaryDecomposeGate` for the same extraction; its hub sibling is done). The deterministic check
     cannot see this, so it is your call: red, with the merged rival and the evidence (function names, hub label, merge commit) in the reason.
  3. **Recurring triage-queue candidates.** For `agent/triage-queue` (or any branch adding to `Docs/*_CANDIDATES.md`) compare each added
     `### AC-N` heading's function name with the headings on master, IGNORING the file path (the dedupe key is file + identifier, so a moved file
     slips through). All added candidates duplicates: red. A mix: yellow, naming the new ones so they can be cherry-picked.
  The automatic checks (`python/dashboard/branch_redundancy.py`, once merged) already apply rules 1 and 3 and record them as deterministic red/yellow
  verdicts; your chat verdict for the same head SHA replaces theirs, so if you disagree, record your own with the reason. Rule 2 is yours alone.
- **Known-bad shapes to flag** (from earlier rounds): a fallback that sets a `claude:*` model override but only calls the local Ollama client
  (does nothing useful); merging a snapshot branch that resurrects entries master already removed.

## 4. Report

One table, one row per branch, then short findings. Each row: branch, hub and position (`k/n`), verdict, the specific evidence
(tests run and counts, equivalence result, conflict result). State plainly what you did **not** test (e.g. suites skipped because the branch
does not touch them). Order recommended merges (dependency order) and name anything to close as redundant.

Close the report with the trend line: `python3 $SK/discard_stats.py --causes` (add `--since <last round's date>` for just this round). It prints discard/merge/needs-work rates per task family
from the chat/manual verdicts of every pipeline, brain-dump adhoc split by executed-verification status, and the discard causes. Goal from the 2026-10-24 analysis:
brain-dump adhoc discard rate <= 10% (it was 24%, n=277, against 4% for other adhoc); say whether it moved and which cause bucket drove any discards this round.

Record the verdicts (step 5) before writing the report, and say in the report which cards were updated. Save durable results as a project memory (`project-agent-manager-unmerged-branches-<date>.md`) only if the user is likely to come back to them;
update the previous round's file rather than duplicating.

## 5. Record each verdict on its card (always, after verifying)

Every verified branch gets a verdict recorded so its border color changes in the tab: green = merge, yellow = needs-work, blue = hold, red = discard,
grey = unverified or stale. Mapping from step 4: **merge -> "merge"**, **hold (sound, waiting on its hub or a sibling) -> "hold"**, **fix first (a defect) -> "needs-work"**, **discard (redundant, superseded, recurring, already on master) -> "discard"**.

Write the verdicts to a JSON file keyed by head-sha prefix, then post them all at once:

```bash
# <scratchpad>/verdicts.json: {"<sha prefix>": {"verdict": "merge|needs-work|hold|discard", "reasons": ["specific evidence: tests run, equivalence result, hub state"]}, ...}
python3 $SK/post_verdicts.py <scratchpad>/todo.json <scratchpad>/verdicts.json
```

It resolves project (`?project=<repoRoot>`, url-encoded, needed for any non-active project), sha (a moved head is a 409, not a wrong verdict) and
`source: "chat"`, refuses to run if a todo branch has no verdict or an entry matches none, and finishes by re-listing so you see any branch that appeared mid-round
(loop: todo.py again, verify, post again until it reports 0; a new branch appearing mid-round is normal, e.g. 2026-10-24). Single manual POST, if ever needed: `POST localhost:7420/api/git/branches/<branch>/verdict?project=<repoRoot>` with
`{"verdict","reasons","source":"chat","sha"}`.

- **A branch of ANOTHER registered project** (its repo is not the active one): list with `curl -s 'localhost:7420/api/git/unmerged-branches?projects=all'` (each row has `project.repoRoot`; the bare list is the active project only, and `?all=1` is not a parameter), then POST to `/api/git/branches/<branch>/verdict?project=<that repoRoot>`. Without `project` the route answers 404 "not a currently-listed ... branch". Verified 2026-10-22 on an agent-manager branch while the chat plugin was active.
- `source` is `"chat"` for a verdict from this skill (`"manual"` if the user made the call). A chat/manual verdict is final for that head SHA;
  the automatic deterministic checks never overwrite it. The deterministic checks only set discard (already on master, redundant snapshot)
  or needs-work (conflicts, stale, sibling conflicts) and never green, so **green comes only from a verdict recorded here**.
- `reasons` is what the card shows (first reason under the title, all of them in the detail view) and what gets appended to the owning task and
  hub history. Write specific evidence, not "looks fine". Do not claim tests you did not run.
- A verdict is tied to the head SHA. If the branch gets a new commit, the old verdict reads back stale (grey, "verdict is for an older commit")
  and the branch needs re-verifying. Re-verify rather than re-posting the old verdict.
- Recording only records; it never merges or discards. `404` = not currently listed; `400` = bad body; `409` = head moved (re-fetch, re-verify).
- If the POST is blocked by the classifier or the dashboard is down, say so and list the verdicts in the report. Do not claim the cards were updated.
- After posting, read the API back (`verdict`, `stale`) and confirm each branch shows the verdict you recorded. The colors only appear in the tab
  once the card UI is on the running dashboard; if the tab looks unchanged, check the served `branch-verdicts.js` before assuming the record failed.

## 6. Acting on the verdicts (only when asked)

- Preferred: the user clicks **Merge** / **Discard** in the Unmerged Branches tab (the dashboard endpoints take the apply lock, sync the live
  checkout and update the hub). Discard deletes the remote branch permanently; get an explicit yes for each.
- The auto-mode classifier has blocked both `curl -X POST .../api/git/branches/<b>/merge` and `gh pr create` + `gh pr merge` here
  ("Modify Shared Resources" / "Merge Without Review"), even after the user said to use `gh pr merge`. Do not retry variants, and do not
  route around it. Report what was blocked and offer: (a) the user clicks in the tab, (b) the user adds a Bash permission rule, (c) the user
  runs `! gh pr merge ...` themselves.
- Merge in dependency order. After hub sub-tasks merge, the hub's auto-complete sweep closes the hub; a redundant duplicate branch may also need
  its hub sub-task marked done or superseded.

## Pitfalls

- Judging a branch standalone before checking its hub is the documented way this goes wrong.
- `git diff master...branch` (three dots) not two; two dots includes unrelated master movement.
- Stale local refs: always `git fetch --prune` first, and use `origin/<branch>` not the local branch.
- Do not claim a check you did not run. If the classifier or a timeout stopped something, say so.

- 2026-12-13 (session 7a7eb23d) SAFETY, overrides any step above: run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>` (its own PID namespace; it refuses to run if it cannot box). A mutant removed a `pid <= 1` guard, a test called the kill helper with 1, and `kill(-1)` ended the owner's whole login session twice. Never mutate or test a kill/signal path with a real kill, even boxed: inject a fake. In a brief to a subagent, write this rule in.
- 2026-12-31 (chat manager terminal): counting the tab over all projects: `/api/git/unmerged-branches?project=<repoRoot>` per project, status by the rule of branchVerdictKey (static/js/branch-verdicts.js). Several repos are registered twice or as extra clones, so count each branch once by remote name + branch: 510 waiting rows were 318 branches. To see whether checking is the bottleneck, compare pushed -> first verdict with the other stages from the task history (that day the median went from 0.1 h to 5.4 h), then look in `pipeline-ops/verifier-ledger.jsonl` for which waiting branches were ever looked at.
