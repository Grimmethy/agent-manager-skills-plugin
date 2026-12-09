# The lane feeder: keep every cloud lane busy on the managed features

Built 2026-12-02/03 with the owner. `scripts/lane_feeder.py`. This is the main tool of a feature manager session: it turns
"pin the next piece by hand" into a loop that keeps up to nine cloud lanes working, without letting any lane pick its own work.

## The rules it enforces (owner's words)

- "We can't just turn the cloud lanes on and let them pick their own work. They will burn the entire budget in about 50 minutes.
  This is why we need managers." Every lane works on a task that was **pinned** for it.
- "You can use all 10 lanes, but they need to have the work pinned for them or be limited to the priority features."
- "Take those three as your managed features right now. Keep Lanes busy on all of them simultaneously." Only the
  **managed features** (a list the owner chooses) are fed, all at once, sharing the lanes.
- Spreading tokens across many features is the thing to avoid. Do not widen the list without the owner.

## Set it up (once per machine)

1. Copy `config/feeder.env.example` to `~/.config/feature-manager/feeder.env` and set the paths for this machine:
   `FEEDER_GH_ROOT` (folder with the repos and pipelines), `FEEDER_AM_ROOT` (agent-manager checkout: `projects.json`,
   `instances/`), `FEEDER_FF_DIR` (Feature Forge `features/`), `FEEDER_DASH` (dashboard URL), `FEEDER_SKIP_LANES` (lanes with
   no gateway; `worker-cloud` here). Every setting has a default; see the header of `scripts/lane_feeder.py`.
2. Write the managed list `~/.config/feature-manager/managed-features.txt`: one Feature Forge feature **folder name** per line
   (the folder under `features/`, not the title). Only the owner chooses these.
3. Optional: `~/.config/feature-manager/extra-tasks.txt`, one task id per line, for fixes that serve a managed feature but are
   not filed from its checklist (their hub pieces are followed too). Prefix a line with `#` to pause it.
4. Check the cloud dial includes the lanes you want: lanes ranked above the dial count stay off even when pinned
   (`disabled` with pass `dial` in their heartbeat). The dial is changed in the dashboard (Workers tab) or
   `POST /api/cloud-dial {"count": N}`, only with the owner's yes.

## Run it

```
FEEDER_ENV=~/.config/feature-manager/feeder.env python3 scripts/lane_feeder.py --dry-run   # candidates + lane states, pins nothing
```
Then run it under a **Monitor** (one notification per event), and re-arm the Monitor each time it expires (30 minutes):
```
Monitor: FEEDER_ENV=~/.config/feature-manager/feeder.env python3 -u ~/.claude/skills/feature-manager/scripts/lane_feeder.py 2>&1 | grep --line-buffered -v " SKIP task"
```
Restart it (stop the Monitor, start it again) after editing the managed list or the script. Feed counts reset on a restart.

## What the events mean and what you do

| Line | Meaning | You |
|---|---|---|
| `FED <lane> <- <task> (<feature>) pin ...` / `assign ...` | the lane got that task | nothing |
| `REPIN <lane> <- <task>: 200 waiting` | the lane switched itself off with the pin still waiting; the pin switched it back on | nothing |
| `REPIN ... 409 ... already on` | the lane is on and will claim the pin by itself | nothing |
| `NEEDS TEXT FIX (fed 3 times this run): <task>` | the task keeps bouncing | read its history; fix the text (requeue with `feedback`) or answer its question; do not just feed it again |
| `candidates=0 lanes ... idle-no-work` | nothing claimable in the managed features | **this is your work list**: see below |
| `managed feature folder not found` | a name in the managed list is wrong | fix the list |
| `feeder error: ...` | an exception in one check; it carries on | read it; fix if it repeats |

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

## Lessons built into the script (do not undo them)

- **Never assign to a lane that might be running something.** `assign-task` PREEMPTS the lane's current task. A lane is idle only
  when no queue of ANY project has a drafting file for it AND its heartbeat is not `working` (agent-manager's own queue lives
  inside the repo, and a repair pass runs outside drafting/). 2026-12-02: an assign cancelled a running task.
- **Pin a switched-off lane, assign to an on-and-idle lane.** `pin-task` refuses a lane that is on ("use assign-task"); assign
  does not keep a lane on, so a lane can switch itself off with its pin still waiting: re-pin once.
- **A pin refusal is about the task** (its dependency is not merged, it is already pinned): skip the task for 10 minutes, keep the lane.
- **Follow hubs.** Most managed work is hub pieces (`HUB####-NN`) after a task is split; they are found through
  `promptContext.decomposedFrom`. Without this the pool looked empty while 16 pieces waited.
- **Archived and superseded records count as done** (`done/_archived_no_action`, `done/_superseded`, `done/_archived/*`), as in the
  pipeline's own dependency gate: a dependency archived as replaced must release its dependents.
- **Read the task id inside the item's comment only**, and only from unticked items (a ticked item is done or dropped).
- **Cap feeds per task** (3 per run): a bouncing task burns a paid pass each time.
- **One index and one grep per check** (0.2-0.5 s): never stat every queue folder per task on a loaded host.

## Known gaps (2026-12-03)

- The feeder runs inside the operator session: it stops when the session stops. Since 2026-12-03 14:25 the OVERSEER pins lanes
  itself (agent-manager-pipeline-ops, FF-14; `~/.config/pipeline-ops/overseer.env`: `OVERSEER_MODE=on`,
  `OVERSEER_MANAGED_FEATURES=<the same managed-features.txt>`). Where the overseer is on, do NOT also run this feeder (two
  pinners on one lane). Use `lane_feeder.py --dry-run` only to cross-check it. Its log: `~/.local/state/pipeline-ops/overseer-drain.log`.
- Cloud lanes cannot be pinned to a review item yet (Feature Forge `merge-reviewers-into-workers...` FF-6).
- Other sessions may pin their own work to lanes; the feeder leaves those lanes alone (pin-waiting).

- **After every hub retire, record a discard verdict on its branch at once** (`scripts/record_verdict.py <repo> <branch> <sha> discard "<retire reason>"`). Until the verifier fix lands, retiring a hub makes the branch verifier treat it as finished and record MERGE within seconds (seen 2026-12-04 on HUB0033 and HUB0174). A discard verdict only recolours the card; never the Discard button.

- **Run the ACCEPTANCE test command yourself before filing.** On 2026-12-04 a friction task named `python3 -m pytest` (pytest is not installed here) and the wrong test folder; every lane attempt ended as an infra-error and it was pinned 7 times. agent-manager dashboard tests are unittest, run from the repo root as `python3 -m unittest python.dashboard.test_<name>`; `python/tests/` holds others (`cd python && python3 -m unittest tests.<name>`).

- **agent-manager dashboard Python tests run with the dashboard venv**: `{AM_REPO}/.venv/bin/python -m unittest python.dashboard.test_<name>` from the repo root. The system python3 has no flask and no pytest (2026-12-04: a test that looked broken passed under the venv).
- **A fresh worktree of agent-manager has no projects.json / plugins.json** (untracked): readers that default to them return nothing there; check real-data behaviour from the live checkout.

- **Lanes cannot run the dashboard venv by absolute path** (2026-12-04: two tasks whose ACCEPTANCE named {AM_REPO}/.venv/bin/python failed 5-6 attempts as infra errors). For Python dashboard changes either carry them, or give the lane a command it can run in its worktree.
