# Facts: where things are

Check a fact here before using it. If something here turns out to be wrong, correct this file.

## Repos (all under `{REPOS}/`)

| Repo | Base branch | What it is | Pipeline (queue) folder |
|---|---|---|---|
| `agent-manager` | `master` | the core: pipeline, lanes, the dashboard (`python/dashboard/`) | the repo itself (`agent-manager/queue/`) |
| `agent-manager-pipeline-ops` | `main` | the workers: Needs-Work, verifier, checker, merger, stalled-task, hub, shepherd, grill trigger | `agent-manager-pipeline-ops-pipeline/` |
| `grillbot` | `main` | the grill bot (`tools/grillbot/`) | `grillbot-pipeline/` |
| `feature-forge` | `main` | Feature Forge; feature folders are in `feature-forge/features/<slug>/` | `feature-forge-pipeline/` |
| every other project | `main` or `master` | see `agent-manager/projects.json` (`repoRoot`, `pipelineDir`, `pool`) | usually `<repo>-pipeline/` |

The base branch of any repo: `git -C <repo> branch -r | grep -E "origin/(main|master)$"` (only `agent-manager` uses `master`).
Never guess a pipeline folder: read `pipelineDir` in `projects.json`.

## Web pages and ports

| What | Address |
|---|---|
| Agent Manager dashboard | http://localhost:7420 |
| Feature Forge | http://localhost:7466 |
| Grill-bot review screen | http://localhost:7467 |
| Chat plugin | http://localhost:7442 |
| GPU broker (Forge, ComfyUI, vision jobs) | 127.0.0.1:7449 |

## Queue states (folders under `<pipeline>/queue/`)

`adhoc` filed -> `pending` waiting for a lane -> `drafting` a lane builds it -> `review` -> `approved` -> applied: the record moves to `done`
and the branch `agent/<task id>` is pushed. Then the merge loop merges the branch.
Stalls: `blocked`, `needs-clarification`, `awaiting-confirm`. Hubs (a task split into pieces): `coordinating`.
Archived: `done/_archived_no_action`, `done/_superseded`.

`done` does NOT mean merged. Merged = the branch's commit is in the base branch (`feature_status.py` shows it).

## Dashboard routes you are allowed to use (all on :7420)

| Purpose | Route |
|---|---|
| pipeline state, active project | `GET /api/pipeline/status` |
| set premium on a task in any project | `POST /api/task-anywhere/<task id>/premium-priority?project=<repoRoot>` body `{"premium":true}` |
| answer a needs-clarification | `POST /api/task/needs-clarification/<task id>/answer` |
| re-queue a task | `POST /api/task/<state>/<task id>/requeue` |
| archive a task | `POST /api/task/<state>/<task id>/archive` |
| add a piece to a hub | `POST /api/hub/<hub RECORD id>/pieces` |
| retire a hub | `POST /api/hub/<hub RECORD id>/retire` (add `?project=<repoRoot>` for a non-active project) |
| lanes | `GET /api/instances`; assign: `POST /api/instances/<lane>/assign-task` body `{"taskId": "..."}` |
| ask for one project's branch scan now | `POST /api/git/unmerged-branches/scan-project?project=<repoRoot>` |
| branch verdicts | `scripts/record_verdict.py` (do not call the route by hand) |
| merge a branch | `scripts/merge_ready.sh` (do not call the route by hand) |

Prefer the page in the browser (skill `chrome-ui-session`) when it can do the step. A route used because the page cannot is a workaround:
say so in the report and file the gap as friction. Before using a route whose body you do not know, read its code in
`agent-manager/python/dashboard/routes/`. The hub id in a route is the hub RECORD id (the file name in `queue/coordinating/`), not the `HUB0123` label.

## Workers (pipeline-ops) and their files

Settings: `~/.config/pipeline-ops/<name>.env`. State and ledgers: `~/.local/state/pipeline-ops/`.
Each worker writes `<name>-ledger.jsonl` (one JSON row per decision). Read the LAST rows to see what it is doing.

| Worker | Ledger | What it does |
|---|---|---|
| Needs-Work | `needswork-ledger.jsonl` | decides branches the verifier marked needs-work; `HOLD-FOR-OWNER` rows are the hold pool |
| verifier | `verifier-ledger.jsonl` | re-checks branches, records verdicts |
| checker | `checker-ledger.jsonl` | first half of the merge loop |
| merger | `merger-ledger.jsonl` | second half: merges branches with a merge verdict |
| stalled-task | `stalled-ledger.jsonl` | blocked and needs-clarification tasks |
| hub | `hub-ledger.jsonl` | hubs and their pieces |
| shepherd | `shepherd-ledger.jsonl` | feature shepherd; in dry-run since 2026-11-29 |
| grill bot | answers file in `feature-forge/features/grill-bot-auto-grill-that-answers-as-the-owner/shadow-review.jsonl` | answers holds as the owner would; acting is in shadow mode |

A worker's mode is a line in its settings file (`..._MODE=dry-run|on|off`, or a named switch). **Turning one to `on` is the owner's step.**
Known switches waiting for the owner (2026-11-30): `SHEPHERD_MODE` (dry-run), `GRILL_ACT_MERGE` and `GRILL_ACT_DISCARD` (shadow),
`NEEDSWORK_CLOSE_HOLDS` (dry-run when unset; closes holds whose branch is gone).

## The local model

One model server, one request at a time. Access is managed by the arbiter (`agent-manager/src/gpu-arbiter.js`).
A caller that asks with a different context size makes the server reload the whole model (minutes lost for every lane).
**You never call it.** Lanes, reviewers and the grill bot take an arbiter lease themselves.

## Logs

| What | Where |
|---|---|
| dashboard | `~/.local/state/agent-manager/dashboard.log` |
| apply lock | `~/.local/state/agent-manager/locks/apply-task.lock` |
| merges sent by `merge_branch.py` | `~/.local/state/build-loop/merges.jsonl` |
| worker drains | `~/.local/state/pipeline-ops/<name>-drain.log` |

## Disk rules

`{MODEL_CACHE}` itself is a folder on the SSD; the HDD is mounted at `{REPOS}` (repos, and work folders under `github/_work/`: carry-work, hf, bif-course are symlinks there since 2026-12-05). Temporary test files: `TMPDIR={REPOS}/_work/tmp-tests`. Never write new work directly under `{MODEL_CACHE}/` (SSD).
Work folder for hand carries: `{WORK}/`.

## Restarting a drain or worker by exact pid (measured 2026-12-02)
The watchdog runs every ~8-9 minutes (trigger beats of the pipeline-ops drains moved 13:12:13 -> 13:20:57 local). A drain killed by exact pid is NOT respawned until the next pass: the checker was down ~6 minutes, a lane worker earlier ~8. A SIGTERM during a tick is read as a pipeline stop (the drain logs 'pipeline stopped: exiting' and leaves `backlog: true`). To bring a pipeline-ops drain back at once, run its own trigger once, the same call the watchdog makes: `cd {REPOS}/agent-manager-pipeline-ops && node bin/<name>-trigger.js` (prints one line, e.g. 'checker: started a drain (backlog left by the last drain)'). Say you did. A setting in ~/.config/pipeline-ops/<name>.env is read ONCE when the drain starts (bin/checker-tick.js line 13), so editing the file changes nothing until the drain restarts. Check `pgrep -P <pid>` first: restart only an idle drain. Accepted values differ per setting (CHECKER_POLL_GATE is shadow|enforce, not on: 'on' is silently ignored).

## Merging through the dashboard: the verdict lag (measured 2026-12-02)
`merge_ready.sh` records a chat merge verdict, asks for a scan, and sends the merge request in one breath. The dashboard's branch LISTING (`GET /api/git/unmerged-branches?projects=all`) lags the verdict store (`queue/branch-verdicts.json`) by about a minute, and the scan call answers in 0.1 s without refreshing it. So the FIRST run after a NEW verdict is REFUSED ('verdict is merge from worker, need a current chat/manual merge'); nothing ran, so a rerun is safe (a REFUSAL is not a timeout). Better: record the verdict first with `scripts/record_verdict.py`, re-read the listing until the branch's row shows `source: chat`, THEN run merge_ready.sh (it passed on the first request for the second branch that way). A request that TIMES OUT is different: never resend it. A refusal by the main-write gate (HTTP 409 MAIN_PUSH_NOT_READY) is counted by the merger: after MAX_FAILED = 2 refusals for the same head it gives up and leaves the branch for the owner. Pass the test command to merge_ready.sh as SEPARATE arguments (`bash -c "..."`, not one quoted string: exit 127).
