#!/usr/bin/env bash
# restart_drain.sh <pid> -- restart ONE agent-manager-pipeline-ops trigger drain so merged code goes live (owner standing yes 2026-11-10/12-08).
# Refuses anything that is not a pipeline-ops drain: the pid's command line must be `node <pipeline-ops>/bin/<name>-drain.js` or
# `node <pipeline-ops>/bin/<name>-tick.js --drain`. Sends SIGTERM only (no -9), to that exact pid. The watchdog's trigger for that drain
# starts a fresh one on its next pass; this script waits up to WAIT_MIN (default 10) minutes and prints the new pid, or says it did not appear.
set -u
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link;
# a machine without config gets the placeholder text back.
sc() { local c; for c in "$(dirname "$(readlink -f "$0")")/../../../scripts/skill_config.py" "$HOME/.local/bin/skill-config"; do
  [ -f "$c" ] && python3 "$c" get "$1" 2>/dev/null && return 0; done; echo "{$1}"; }
PID=${1:?usage: restart_drain.sh <pid>}
case "$PID" in *[!0-9]*) echo "refused: pid must be a number"; exit 2;; esac
CMD=$(tr '\0' ' ' < /proc/$PID/cmdline 2>/dev/null) || { echo "refused: no process $PID"; exit 2; }
OPS=$(sc REPOS)/agent-manager-pipeline-ops
if [[ "$CMD" =~ ^(/usr/bin/)?node\ $OPS/bin/([a-z0-9-]+)-drain\.js( |$) ]]; then NAME=${BASH_REMATCH[2]}; PAT="$OPS/bin/$NAME-drain.js"
elif [[ "$CMD" =~ ^(/usr/bin/)?node\ $OPS/bin/([a-z0-9-]+)-tick\.js\ --drain( |$) ]]; then NAME=${BASH_REMATCH[2]}; PAT="$OPS/bin/$NAME-tick.js --drain"
else echo "refused: $PID is not a pipeline-ops drain: $CMD"; exit 2; fi
# The checker starts every check as its own fresh process (--entry), which loads today's code: a merge into the check code needs no restart. Only its list and pool code
# (src/checker-tick.js openEntries/runDrainOnce, src/checker-pool.js, src/trigger.js, src/worker-kit.js) run in the drain. A stopping drain takes no new branch until its last check ends.
if [ "$NAME" = checker ] && [ "${WITH_CHECKS_RUNNING:-}" != yes ]; then
  RUN=$(ps -o pid=,etimes=,args= --ppid "$PID" | grep -- '--entry' | cut -c1-160)
  [ -n "$RUN" ] && { echo "refused: checks are running (pid, age in seconds):"; echo "$RUN"; echo "No restart is needed unless the drain's own list or pool code changed; then run again with WITH_CHECKS_RUNNING=yes."; exit 3; }
fi
echo "stopping $NAME drain pid $PID (SIGTERM)"; kill -TERM "$PID" || exit 1
for i in $(seq 1 $(( ${WAIT_MIN:-10} * 12 ))); do
  sleep 5
  NEW=$(pgrep -f "^(/usr/bin/)?node $PAT" | grep -v "^$PID$" | head -1)
  [ -n "$NEW" ] && { echo "restarted: $NAME drain new pid $NEW"; exit 0; }
done
echo "no new $NAME drain after ${WAIT_MIN:-10} min (its trigger starts one when there is work; check the watchdog)"; exit 1
