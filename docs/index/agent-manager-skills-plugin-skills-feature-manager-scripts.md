# agent-manager-skills-plugin: skills/feature-manager/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## file

- `skills/feature-manager/scripts/file_exact_patch.py` -- A Python script that reads a spec JSON, runs a plan guard, and submits an adhoc task to the agent manager.
- `skills/feature-manager/scripts/file_friction.py` -- It imports runpy and executes a file_friction.py script from the friction-report skill directory.

## merge

- `skills/feature-manager/scripts/merge_backlog.py` -- A Python script that lists unmerged git branches across several repositories and their merge verdicts.
- `skills/feature-manager/scripts/merge_if_tested.sh` -- A bash script merging a git branch only when its diff matches a previously tested reference version.
- `skills/feature-manager/scripts/merge_ready.sh` -- A bash script that checks if a branch is ready to merge by verifying its diff, testing a trial merge, and recording the verdict.

## refile

- `skills/feature-manager/scripts/refile_no_caller.py` -- A Python script that refiles a waiting chain step by updating its text and moving its waits.
- `skills/feature-manager/scripts/refile_with_text.py` -- A Python script that refiles a waiting task with new text, moves followers, and archives the old entry.

## restart

- `skills/feature-manager/scripts/restart_drain.sh` -- A Bash script that safely restarts a specific pipeline-ops drain process by sending SIGTERM and waiting for a new PID.
- `skills/feature-manager/scripts/restart_watchdog.py` -- A Python script that restarts a queue watchdog process by PID, validating its command line and environment.

## test

- `skills/feature-manager/scripts/test_record_verdict.py` -- A Python unittest file testing record_verdict.py by replacing urllib with a fake response and checking the sent payload.
- `skills/feature-manager/scripts/test_restart_watchdog.py` -- It contains Python unittest test cases for the restart_watchdog module's cmdline, alive, in_settings_file and main functions.

## other

- `skills/feature-manager/scripts/amend_when_free.py` -- A Python script that polls a queue directory and amends tasks via HTTP when they become free.
- `skills/feature-manager/scripts/boxed.sh` -- It defines a shell script that runs commands inside a PID namespace using unshare and setsid.
- `skills/feature-manager/scripts/carry.sh` -- It is a bash script that runs a single hand-carried change through the real review pipeline and places it in the approved queue if approved.
- `skills/feature-manager/scripts/checkin.sh` -- A bash script that prints system pressure, health, port status, watchdog status, checker ledger, friction IDs, and top processes.
- `skills/feature-manager/scripts/checkoff_candidates.py` -- Reads Feature Forge checklist items and categorizes them by task archive status into tick, lost work, or cannot tell piles.
- `skills/feature-manager/scripts/critical_status.py` -- A Python script that reports the status of critical items and identifies the first step blocking each one.
- `skills/feature-manager/scripts/dash.sh` -- A bash script managing an Agent Manager dashboard with health, stop, start, restart, and watch commands.
- `skills/feature-manager/scripts/event_watch.py` -- It tails queue-event journals and an overseer log, filtering by watched IDs and emitting matching events every five seconds.
- `skills/feature-manager/scripts/feature_status.py` -- Prints one line per feature showing its queue state, dependencies, branch status, and items needing attention.
- `skills/feature-manager/scripts/fill_record.py` -- A Python script that validates a spec and writes a task record with orient, plan, criteria, diff, and summary.
- `skills/feature-manager/scripts/held_blockers.py` -- Lists unmerged agent branches with queued work behind them, sorted by count.
- `skills/feature-manager/scripts/kill_orphan.sh` -- A bash script that stops one orphaned test child process owned by the current user.
- `skills/feature-manager/scripts/node_watch.py` -- A Python script that monitors SSH events, journal logs, and idle worker states, emitting notifications when thresholds are exceeded.
- `skills/feature-manager/scripts/overview.py` -- It prints a table of Feature Forge features showing merged counts, repositories, and stalled or unclaimed items.
- `skills/feature-manager/scripts/plan_guard_check.js` -- Node script that runs a plan guard check on a task file and reports blocked items or refused P-4 lines.
- `skills/feature-manager/scripts/record_verdict.py` -- Sends a branch verdict to a local dashboard API endpoint with reasons.
- `skills/feature-manager/scripts/repair_watch.py` -- A Python script that waits for a repair task, confirms it stuck, holds the next push and compares files.
- `skills/feature-manager/scripts/review_reason.py` -- Prints why a review did not approve using a record and review log.
- `skills/feature-manager/scripts/rival_holds.py` -- A Python script checking held branches for conflicts with rival branches across repos.
- `skills/feature-manager/scripts/send_back.py` -- A Python script that sends a refused build back with its finished code and exact changes via an API.
- `skills/feature-manager/scripts/shard_node_test.sh` -- A Bash script that runs a Node.js test file in four parallel name shards and verifies all tests pass.
<!-- wiki-index:end -->
