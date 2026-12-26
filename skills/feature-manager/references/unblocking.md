# Unblocking managed work: what to do when a piece parks

Moved here from the retired lane-feeder reference (2026-12-04). The overseer pins the work; these are the cases it cannot handle.

## When the lanes are idle: unblock the managed features

Idle lanes mean the managed work is parked, not that more lanes are needed. List every open piece of the managed features and
what holds it (a dry run plus the records' last history events), then:
- **needs-clarification**: read the question. Facts you can check in the code: answer through
  `POST /api/task/needs-clarification/<id>/answer?project=<repoRoot>` `{"answer": "(Answer written by the operator session, not
  the owner) ..."}`. Design decisions go to the owner as ONE list with a recommendation; relay the owner's words labelled as theirs.
- **blocked**: read the reason. Wrong text or wrong file -> `POST /api/task/blocked/<id>/requeue?project=<repoRoot>`
  `{"feedback": "<the facts>"}`. An infra-error with partial work -> requeue to continue.
- **done but its branch has needs-work** (a regression, a conflict with newer main): requeue from done with the failing test named.
- **branch has a merge verdict** and the owner allowed you to merge managed branches: `scripts/merge_ready.sh` (one request; on
  a refusal from verdict lag, wait until the listing shows your merge verdict, then run it once more).
- **waits on an unmerged dependency**: look at the dependency instead.
- **Answering a hub piece (`HUB####-NN`): never tell it to create a file that is not on its `Files:` line.** The 'sub-task premise may be
  stale' gate blocks a piece that touches a file it does not exist and that the decomposition did not list. 2026-12-03: an answer asking
  HUB0161-03 for a new `src/overseer-trigger.test.js` got the piece blocked six times, and the hub worker retired the whole hub (two built
  pieces were rebuilt). Point it at an existing test file instead, or say the new file must be listed.
- **A piece archived as 'nothing to build' still looks like lost work to the hub worker** (it re-files it as 'rebuild abandoned piece' when
  the piece named a file that is not on the base). The owner's way to accept it is `POST /api/hub/<id>/waive-abandoned` with a reason; that
  is the owner's call, ask.
- **When answering, keep the file names the piece's plan and criteria already use.** 2026-12-03: an answer that named
  src/overseer-digest.js for a task whose plan said src/daily-digest.js got the next draft blocked, because review judged it
  against the plan's names. If a name must change, say so explicitly and give the new Files line (since 2026-12-03 a 'Files:' line
  in an answer replaces the piece's Files line).
- **A lane that 'decomposes' a single Feature Forge item instead of implementing it** gets an automatic requeue within ~2 minutes.
  Requeue it yourself first with the exact exports and call site (and 'Do NOT decompose'), or your facts arrive after the redraft started.
- After every merge, **check the merged code on real records** (not only its tests): 2026-12-03 three merged overseer fixes did
  nothing on real data (wrong field, empty managed set, a regex that never matched) and only a real-record run showed it.

## Lessons from filing and carrying (keep them)

- **After every hub retire, record a discard verdict on its branch at once** (`scripts/record_verdict.py <repo> <branch> <sha> discard "<retire reason>"`). Until the verifier fix lands, retiring a hub makes the branch verifier treat it as finished and record MERGE within seconds (seen 2026-12-04 on HUB0033 and HUB0174). A discard verdict only recolours the card; never the Discard button.
- **Run the ACCEPTANCE test command yourself before filing.** On 2026-12-04 a friction task named `python3 -m pytest` (pytest is not installed here) and the wrong test folder; every lane attempt ended as an infra-error and it was pinned 7 times. agent-manager dashboard tests are unittest, run from the repo root as `python3 -m unittest python.dashboard.test_<name>`; `python/tests/` holds others (`cd python && python3 -m unittest tests.<name>`).
- **agent-manager dashboard Python tests run with the dashboard venv**: `{AM_REPO}/.venv/bin/python -m unittest python.dashboard.test_<name>` from the repo root. The system python3 has no flask and no pytest (2026-12-04: a test that looked broken passed under the venv).
- **A fresh worktree of agent-manager has no projects.json / plugins.json** (untracked): readers that default to them return nothing there; check real-data behaviour from the live checkout.
- **Lanes cannot run the dashboard venv by absolute path** (2026-12-04: two tasks whose ACCEPTANCE named {AM_REPO}/.venv/bin/python failed 5-6 attempts as infra errors). For Python dashboard changes either carry them, or give the lane a command it can run in its worktree.

## Lessons from 2026-12-04 (parked pieces and the Done count)

- **Check the filed text before blaming the lane.** Failures FF-3 was filed with only the item's header lines; the WANTED and ACCEPTANCE
  stayed in checklist.md, so the lane asked what a "carry" is and could not find the table. Read the record's `rawText` (or
  `promptContext.rawText`) against the checklist block. Thin text: answer with the block, or carry it with the block as the spec.
- **"The tests fail, maybe not my edit": prove it on master, without a worktree.**
  `D={REPOS}/_work/tmp-tests/base-$$; mkdir -p $D; git -C <repo> archive origin/<base> <dirs> | tar -x -C $D; cd $D; node --test <file>`
  Then answer with the exact `not ok` lines that fail on master too. 2026-12-04: index-script-order (2), workers-grid 4px, and
  workers-render-signature wiring all fail on clean master; three dashboard tasks had parked on them.
- **needs-clarification goes back through `/answer`, never `/requeue`** (`/requeue` answers HTTP 400 "adhoc-shaped task -- use /resolve or
  /answer"). `/requeue` with `{"feedback": ..., "force": true}` is for `blocked` records.
- **`Plan pass degenerate: truncated` from an earlier week** is a planner output problem of that time, not a question: send it back through
  `/answer` saying so, with "keep the plan compact: numbered edits with exact paths, then the test command".
- **The plan-target guard refuses a file the task must CREATE** ("plan cites missing-file target"): requeue saying which file is a new
  create target and which existing file is edited.
- **Ticking:** Check off (Feature Forge page) is the only thing that ticks an item whose task was replaced by merged work, until the auto-tick
  task merges; the Feature Forge manager only ticks an item whose OWN task merged. Press it after merges.
- **"Lost work" in the Check off list is often closed work:** owner-dropped pieces, pieces superseded by a merged commit, or a replacement
  named without its 13-digit suffix (premium fix filed 2026-12-04). "The draft was empty" pieces are often built another way: grep master
  for the piece's file and function before rebuilding; 10 of 13 were built.
- **Mark done** (inline form on the piece): reason at most 120 characters, no word ending in a colon (HTTP 400 otherwise), optional task id or
  commit. Before each click confirm the page header shows the right `<slug>/checklist.md`: a stale page put one mark on node code sync 6a
  instead of merge-reviewers 4b (undone with the page's Undo). Find the piece by its label AND its title text.
- **Reordering many features** (owner: "all builds one piece from done get finished next"): the Sort view moves one per drag; the page's own
  `POST /api/features/order {order: [...]}` takes the whole list and pushes the ranks to Agent Manager. It is a workaround: say so (the
  multi-select task is open).
- 2026-12-23 (session 73162fd0): correction: an adhoc task parked in needs-clarification CAN go through POST /api/task/needs-clarification/<id>/requeue with a causeFixed body (returns 200, lands in queue/adhoc). Before requeuing a batch, confirm each record's final rejection: a text match also catches the note that says the missing line was added.
