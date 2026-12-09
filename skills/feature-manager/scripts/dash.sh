#!/usr/bin/env bash
# dash.sh health | stop | start [NAME=value ...] | restart [NAME=value ...] | watch [rounds]
#
# The Agent Manager dashboard (:7420), by its documented recipe. The owner said on 2026-11-30: restart the dashboard yourself when merged
# code needs it; say so in the report. Nothing else is a child of the dashboard: lanes, reviewers, the apply loop and plugins keep running.
#
#   health   read-only: load, git processes, dashboard processes, how fast the status page and the branch lists answer. START HERE.
#   stop     stops the launcher's two python processes by pid.
#   start    starts it detached, with agent-manager.env, plus any NAME=value settings given (they last for that process only).
#   restart  stop, then start.
#   watch    prints one line every 28 s for [rounds] rounds (default 14, about 7 minutes) and STOPS THE DASHBOARD if the 1-minute load average
#            passes 90. Run it after EVERY start or restart. Normal: load under 30, checkouts 0 to 3, core list under 1 s once built.
#
# Switches that can be given to start (each is an off switch for one mechanism; with none given, everything is on, which is the normal state):
#   AGENT_MANAGER_BRANCH_BUILD_GATE=false   builds of one project's branch list may run at the same time again (the 2026-11-30 overload)
#   AGENT_MANAGER_HUB_NAME_CACHE=false      the hub folder scan is repeated for every lookup (slow list, 13 s of CPU per refresh)
#
# Processes are matched on the program name (python) AND the script path. NEVER stop things with pkill -f or "ps | grep | kill" on a text
# pattern: the shell running that command matches its own text and is killed with them (this happened four times on 2026-11-29/30).
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link;
# a machine without config gets the placeholder text back.
sc() { local c; for c in "$(dirname "$(readlink -f "$0")")/../../../scripts/skill_config.py" "$HOME/.local/bin/skill-config"; do
  [ -f "$c" ] && python3 "$c" get "$1" 2>/dev/null && return 0; done; echo "{$1}"; }
A=$(sc AM_REPO)
pids(){ ps -eo pid,comm,args | awk '$2 ~ /^python/ && $0 ~ /python\/dashboard\/app\.py/ {print $1}'; }
gitcount(){ ps -eo comm | awk '$1=="git"' | wc -l; }
checkouts(){ ps -eo comm,args | awk '$1=="git" && $3=="worktree"' | wc -l; }
ask(){ curl -s -m "$2" -o /dev/null -w '%{http_code} in %{time_total}s' "localhost:7420/$1"; }
stop(){ p=$(pids | tr '\n' ' '); [ -n "$p" ] && kill $p 2>/dev/null; sleep 4; echo "stopped dashboard pids: ${p:-none were running}"; }
start(){
  if [ -n "$(pids)" ]; then echo "the dashboard is already running (pids $(pids | tr '\n' ' ')): use restart"; return 1; fi
  ( cd $A && set -a && source agent-manager.env && set +a
    unset AGENT_MANAGER_WORKTREE_ADD_TIMEOUT
    for kv in "$@"; do export "$kv"; done
    setsid nohup .venv/bin/python python/dashboard/app.py >> ~/.local/state/agent-manager/dashboard.log 2>&1 < /dev/null & )
  for i in $(seq 1 40); do curl -s -m 3 -o /dev/null -w "%{http_code}" localhost:7420/api/pipeline/status 2>/dev/null | grep -q 200 && { echo "dashboard answering after ${i}s (settings given: ${*:-none})"; return 0; }; sleep 1; done
  echo "the dashboard did not answer within 40 s: read the end of ~/.local/state/agent-manager/dashboard.log"; return 1
}
case "${1:-}" in
  health)
    echo "load (1, 5, 15 min): $(cut -d' ' -f1-3 /proc/loadavg) | git processes: $(gitcount) | conflict checkouts: $(checkouts) | dashboard processes: $(pids | wc -l) (2 is normal)"
    echo "status page:        $(ask api/pipeline/status 8)"
    echo "core branch list:   $(ask api/git/unmerged-branches 15)"
    echo "all-projects list:  $(ask 'api/git/unmerged-branches?projects=all' 20)"
    echo "Healthy = 200 answers, lists well under 5 s, load under 30. '000' = no answer in time. A list that does not answer right after a start is building: watch, do not restart again.";;
  stop) stop;;
  start) shift; start "$@";;
  restart) shift; stop; start "$@";;
  watch)
    for i in $(seq 1 ${2:-14}); do
      l=$(cut -d' ' -f1 /proc/loadavg)
      echo "$(date +%H:%M:%S) load $l | conflict checkouts $(checkouts) | git processes $(gitcount) | core list $(curl -s -m 6 -o /dev/null -w '%{time_total}' localhost:7420/api/git/unmerged-branches)s"
      if awk -v l="$l" 'BEGIN{exit !(l>90)}'; then stop; echo "LOAD OVER 90: the dashboard was stopped to protect the machine. Do NOT just start it again: read references/dashboard-health.md."; exit 2; fi
      sleep 28
    done;;
  *) sed -n 2,20p "$0";;
esac
