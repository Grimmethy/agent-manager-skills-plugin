# agent-manager-skills-plugin: skills/feature-manager/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## restart

- `skills/feature-manager/scripts/restart_drain.sh` -- A bash script that SIGTERMs a pipeline-ops drain process and waits for its replacement.
- `skills/feature-manager/scripts/restart_watchdog.py` -- A Python script that restarts a queue watchdog process by PID, replacing environment variables and logging output.

## other

- `skills/feature-manager/scripts/boxed.sh` -- It defines a shell script that runs commands inside a PID namespace using unshare and setsid.
- `skills/feature-manager/scripts/carry.sh` -- It is a bash script that runs a single hand-carried change through the real review pipeline and places it in the approved queue if approved.
- `skills/feature-manager/scripts/checkin.sh` -- A bash script that prints system pressure, health, port status, watchdog status, checker ledger, friction IDs, and top processes.
- `skills/feature-manager/scripts/checkoff_candidates.py` -- Reads Feature Forge checklist items and categorizes them by task archive status into tick, lost work, or cannot tell piles.
- `skills/feature-manager/scripts/dash.sh` -- A bash script managing an Agent Manager dashboard with health, stop, start, restart, and watch commands.
- `skills/feature-manager/scripts/event_watch.py` -- It tails queue-event journals and an overseer log, filtering by watched IDs and emitting matching events every five seconds.
- `skills/feature-manager/scripts/feature_status.py` -- Prints one line per feature showing its queue state, dependencies, branch status, and items needing attention.
- `skills/feature-manager/scripts/file_friction.py` -- It imports runpy and executes a file_friction.py script from the friction-report skill directory.
- `skills/feature-manager/scripts/fill_record.py` -- A Python script that validates a spec and writes a task record with orient, plan, criteria, diff, and summary.
- `skills/feature-manager/scripts/held_blockers.py` -- Lists unmerged agent branches with queued work behind them, sorted by count.
- `skills/feature-manager/scripts/kill_orphan.sh` -- A bash script that stops one orphaned test child process owned by the current user.
- `skills/feature-manager/scripts/merge_ready.sh` -- A bash script that validates a branch against a reviewed diff, trial-merges it, runs tests, and submits a merge request.
- `skills/feature-manager/scripts/node_watch.py` -- A Python script that monitors SSH events, journal logs, and idle worker states, emitting notifications when thresholds are exceeded.
- `skills/feature-manager/scripts/overview.py` -- It prints a table of Feature Forge features showing merged counts, repositories, and stalled or unclaimed items.
- `skills/feature-manager/scripts/record_verdict.py` -- Sends a branch verdict to a local dashboard API endpoint with reasons.
- `skills/feature-manager/scripts/review_reason.py` -- Prints why a review did not approve using a record and review log.
<!-- wiki-index:end -->
