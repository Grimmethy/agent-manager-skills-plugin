# agent-manager-skills-plugin: skills/session-startup/scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## load

- `skills/session-startup/scripts/load_sample.sh` -- A shell script that appends load, memory, IO pressure, and top processes to a log file every 60 seconds.
- `skills/session-startup/scripts/load_sample.test.js` -- A Node.js test file verifying the shell script handles missing arguments and writes expected log content.

## other

- `skills/session-startup/scripts/startup_status.sh` -- It prints one line per component showing dashboard, pipeline daemons, worker lanes, plugin servers, user services, and IO pressure status.
<!-- wiki-index:end -->
