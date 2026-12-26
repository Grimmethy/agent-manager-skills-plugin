# Lanes and projects: getting a piece claimed

A lane is one worker process on one GPU: `worker-3090` (the main one), `worker-p40`, `worker-rx580`. Cloud lanes exist only when the
owner switched one on; cloud is extra throughput, never the default and never a fallback.

A filed piece that no lane claims is the commonest silent stall (pieces sat 15 hours to 3 days in November). Do not wait for the queue.

## Part 1. Is the piece claimable at all?

1. `python3 scripts/feature_status.py <words>`: look at the piece's `state`, `depends on` and `repo`.
2. It depends on another piece that is not merged: it must wait. Work on that piece instead. **Never pin a piece whose dependency has not merged.**
3. Which project is active? `curl -s localhost:7420/api/pipeline/status` -> `activeRepoRoot`.
   - The piece is in the ACTIVE project: go to Part 2 (pin it).
   - The piece is in ANOTHER project: go to Part 3.

## Part 2. Pin a piece in the active project

1. Which lane: `curl -s localhost:7420/api/instances`. Each entry has an id and a `status` (`working`, `idle`, `queued`, `disabled`).
   Pick `worker-3090` when its status is not `disabled`; otherwise a lane whose status is `working` or `idle`.
   **Never pin to a lane whose status is `disabled`**: a pinned task is invisible to every other lane, so it would wait for good.
2. Pin: the Workers tab lane card has an assign-task control. It opens a native confirm dialog, which the browser tools must not click
   (known friction). So use the route and say in the report that you did:
   `curl -s -X POST localhost:7420/api/instances/<lane>/assign-task -H 'Content-Type: application/json' -d '{"taskId":"<task id>"}'`
3. Set premium AFTER the pin (the pin moves the record and has lost the flag before), then check with `feature_status.py`: `lane` shows the lane.
4. Within 15 minutes the piece should be in `drafting`. Write the lane beside the piece in the manager ledger.

Know this about pins:
- A pin interrupts what the lane was drafting (that task is requeued). Pin ONE piece at a time, in dependency order.
- A pin does not survive a hub split or a review rejection. If the lane splits the task into a hub, pin the hub's first piece. If review rejects it, pin again.
- If the lane is switched off, paused or lent to a GPU session while pieces are pinned to it: move the pins to a lane that is running, and say so.

## Part 3. The piece is in a project that is not active

Lanes do visit other projects, but rarely: a lane gives other projects every third PREMIUM turn (`src/premium-share.js`, merged 2026-11-29).
With many projects sharing those turns, one project may get about one premium task per fifteen home tasks.

1. Is the piece premium? If it blocks work and is not premium, set premium first (`references/facts.md`).
2. Would a lane take it? Read-only, from the core checkout with that project's settings:
   `node src/next-claimable-task.js <project pipeline>/queue/pending worker-3090 --with-premium` lists what the lane would take, in order.
3. Few pieces and no hurry: leave them to the premium share and note it in the status.
4. Several pieces, or the feature is waiting on them: switch the active project (Part 4).

The assign-task route only reaches the ACTIVE project's queue. Do not edit a record by hand to pin it.

## Part 4. Switching the active project

Owner, 2026-11-29: "project switching should happen to whatever completes the feature fastest" and "do the switch back yourself".
A switch stops the pipeline and starts it on another repo. It costs 5 to 20 minutes each way, so do ONE switch per batch of pieces, not per piece.

**Before**
- Say in chat: which project you leave, which you enter, why.
- `curl -s localhost:7420/api/pipeline/status`: note `activeRepoRoot` and which drains are listed.
- The home project should have nothing in `queue/approved` or `queue/review` (or it is about to be empty).
- Note which plugins are running, to check them after.

**Switch**
1. `POST /api/pipeline/stop`.
2. Wait until no `local-worker`, `review-runner`, `queue-watcher` or `apply-loop` process is left (60 to 110 seconds), AND the pipeline-ops
   drains have finished the item in hand (they can take 15 minutes; a drain that exits after the start stays down until the next watchdog pass).
3. `POST /api/pipeline/start` with body `{"path": "<repo root>", "includeApply": true, "skipPush": false}`.
   `includeApply` must be true: the default is false and leaves approved tasks piling up.
4. The model warms up for about 100 seconds before lanes appear. Then check: `activeRepoRoot` is the new project, the lanes are back,
   `GET /api/pipeline/status` lists the drains again within one watchdog pass, and every plugin that ran before still runs
   (`POST /api/plugins/<name>/ensure-started` for one that does not).
5. Pin the feature's pieces (Part 2).

The Project tab's switch button uses a native confirm dialog and starts with apply off, so use the routes and say that you did.
If the session's permission layer refuses the stop or start route, it is the owner's click: give the exact project path and "apply on".

**Switch back** to the project that was active (normally `agent-manager`) as soon as the batch is merged or parked. Say so.
Work in the project you left waits while you are away, including fixes you filed there. Keep the stay short and name what is waiting.

## What a lane does with a piece (so you can read the status)

- 6 to 30 minutes from a pin to an applied branch on the 3090, when the piece text is good.
- A lane builds exactly what the text says. Thin text (one sentence, no file names) gives empty drafts and invented file names:
  the piece ends in `blocked` or `needs-clarification`. Fix the text; do not keep re-queuing.
- A lane may split a task into a hub (`HUB0123`): the pieces are separate records chained on one branch. `feature_status.py` shows the original record as `coordinating`.
- To retire a hub built on a false premise: innermost hub first, `POST /api/hub/<hub record id>/retire`. The route refuses while a piece
  is in `drafting`, `review` or `approved`. Before retiring, list what the hub was meant to achieve and re-file each goal that is still valid.
- 2026-12-24 (node session): switching a spare cloud lane on on a node takes five things: `"enabled": true` in the node's feeder-lanes.json, its gateway unit running (am-cloud-gateway<N>, curl answers 404 on /v1/models = up), a worker unit copied from a running lane with its drop-ins, its marker moved out of disabled-workers/, and `node src/cloud-dial.js set <n>` (with AGENT_MANAGER_LANES_PATH set). Without the last one the lane says 'turned off by the cloud-agent dial'.
- 2026-12-24 (node session): the node that hosts the live site has a guard (am-site-traffic-monitor): 1-minute load above 3.0 or free RAM under 3 GB pauses ALL lanes and the pull until both are back under. Never raise the limit yourself. Check load before adding lanes: 4 lanes gave about 0.6 to 2, 7 lanes went to 3.6 within three minutes.
- 2026-12-24 (node session): nodes do not review because local-worker.sh sends each node draft to queue/node-outbox/; cloud_take_review would work if queue/review/ on the node had items. Tasks 1798108447724 (intake) then 1798108454453 (node). A ticked item can be a helper nobody calls: read the 'Not done' line of its answer and grep for callers.
- 2026-12-24 (node session): node lanes all 'working' for 15 to 30 minutes with load under 2 = they wait for ONE test lock. Look at each lane's children: `flock 3` in locks_lock_inode_wait means waiting; the lane whose child is command-supervise.js + bwrap holds it. Seen: one lane ran the whole `npm test` (25 to 50 minutes) in a baseline copy while six lanes waited; the stuck builds also filled AGENT_MANAGER_NODE_MAX_TASKS (8), so the node stopped asking for work. A lane-count comparison during such a wait is worthless: check builds STARTED first. Not a hung test, do not stop it without the hung proof.
- 2026-12-24 (node session): cause of the one-lock wait above: the node had no projects.json in its agent-manager checkout, so writeRootIsWorktree (src/local-tool-fs-tools.js) always answered 'take the lock'. Stopgap on a node: a projects.json with only `{"repoRoot": <path>}` per checkout (no pipelineDir, label or pool, so nothing else changes); it works at once for new commands, not for those already waiting. Lasting fix: task 1798109361223 (provision-node.sh writes it). Check this first on any new node.
- 2026-12-24 (node session): a test child with 0:00 processor time after 9 minutes was NOT hung: read /proc/<pid>/io twice 30 s apart and the size of the run's log before calling it hung.
- 2026-12-24 (node session): measured on the node that hosts the live site (4 cores): 4 lanes started 29 and 31 builds in ten minutes; 7 lanes started 20, with the site guard pausing them in 48 of 120 samples. More lanes gave less work. Measure started builds, not lanes working.
- 2026-12-24 (node session): merged on the primary is not live on a node. A node takes a code bundle the primary publishes; check with `git log -1` in the node's agent-manager checkout and `grep publish live-checkout-sync.audit.jsonl` on the primary ('publish-error ... ETIMEDOUT' = the primary was too busy, next try about an hour later; fix task 1798095299795-1). The node's own code-sync.log says 'current' in that case, because it compares with the published version, not with master. By hand, on the primary with its env loaded: publishFromSweep of src/live-checkout-sync.js; the node then drains and restarts by itself.
- 2026-12-24 (node session): sixth place for a lane switched on on a node: its unit must be in AGENT_MANAGER_CODE_RESTART_UNITS (am-node-heartbeat.service.d/restart-units.conf, then daemon-reload), or it keeps old code after an update. An update pauses the WHOLE node until its last build ends (up to 30 minutes), so publish when no lane runs the whole test suite, and not during a measurement.
- 2026-12-24 (node session): claims measured on the second node: 5 timeouts in 13 minutes with the registry at low priority; 0 in 18 minutes at normal priority; 0 in 18 minutes with the clean-up fix as well. A burst of 13 claims in a minute is the node filling its slots, not a fault.
- 2026-12-24 (node session): a node update can loop: applied, rolled back 10 minutes later, applied again (code-rollback.log 'restored'), while a build of more than 10 minutes holds the drain. The update is not bad; it ends when the builds end. Fix task 1798112733153. Do not raise the rollback time yourself (a safety setting, the owner's yes).
- 2026-12-24 (owner, to the node session): "We definitely need you to start taking over the manager role on Grimm to make sure that it's token usage is getting used up. If something's blocking like this, we need you to be more proactive about fixing". Measure builds started per 10 minutes on the node (28 to 30 = healthy with 4 lanes); near zero = act at once. Other yes rules stay.
- 2026-12-24 (node session): a whole-suite run that holds a node update was stopped on the owner's yes: SIGTERM by exact pid to the child of command-supervise.js under that lane's local-draft.js; the build goes on. Look first, print pids, then stop.
- 2026-12-24 (node session): why a node update loops: `code-bad-sha.json` is written by node-code-rollback.js and read by nothing, and the 10-minute judge runs while the drain (up to 30) still waits. Fix 1798114593352 (rollback part), 1798112733153 (one lane at a time). After the two whole-suite runs were stopped the node restarted within 5 minutes and started 28 builds in the next 7.
- 2026-12-24 (node session): a new rule about commands is replayed on the real ones: queue/worklogs/*.json, tiers[].calls[] with tool run_bash, args.command (1397 commands in 342 logs). It showed missed forms and a wrong refusal that 57 passing tests did not.
- 2026-12-24 (node session): registry at Nice=10 after both clean-up fixes: 49 claims in 18 minutes, 0 timeouts. The priority boost is not needed any more.
- 2026-12-24 (node session): after a split the parent keeps its id and waits on the steps, which have NEW ids (parent dependsOn -> `...-<other time>-1`). Follow dependsOn to pin the first unfinished step; a search for `<parent id>-1` finds nothing.
- 2026-12-24 (node session): tasks a node's lanes file ("Fix pre-existing failure ...") stay in the node's own pending/ with leasedTo empty; nothing builds them and each new build that meets the same red test adds one more (10 copies of 2 tests). Repair the red test on master through one task on the primary node.
