#!/usr/bin/env bash
# startup_status.sh - READ-ONLY picture of what is up after a reboot or at the start of a session.
# Prints one line per part: dashboard, pipeline daemons, worker lanes, plugin servers, user services, IO pressure.
# Changes nothing. Run it first, then follow the session-startup skill's table for each DOWN line.
AM=$("$HOME/.local/bin/skill-config" get AM_REPO)  # machine value (agent-manager-skills-plugin, principle P-22)
LOGS=$HOME/.local/state/agent-manager/logs
echo "uptime: $(uptime -p)   io: $(head -1 /proc/pressure/io | awk '{print $2, $3}')"
code(){ curl -s -m 5 -o /dev/null -w "%{http_code}" "$1"; }
echo "dashboard :7420 -> $(code http://127.0.0.1:7420/)  (processes: $(pgrep -fc 'python/dashboard/app.py'))"
for d in "queue-watcher.sh watchdog:queue-watchdog" "apply-loop.sh:apply-task loop" "review-runner:review-runner" "local-worker:worker lanes"; do
  pat=${d%%:*}; name=${d#*:}; n=$(pgrep -fc "$pat"); echo "$name: $([ "$n" -gt 0 ] && echo "up ($n)" || echo DOWN)"; done
hb=$(python3 -c "import json,datetime as d;t=json.load(open('$AM/instances/watchdog.json'))['lastHeartbeat'];print(int((d.datetime.now(d.timezone.utc)-d.datetime.fromisoformat(t.replace('Z','+00:00'))).total_seconds()))" 2>/dev/null)
echo "watchdog heartbeat age: ${hb:-?}s (stale if > 300)"
on=""; for w in $(pgrep -af "^bash .*local-worker.sh worker-" | awk '{print $NF}' | sort -u); do l=$(tail -1 "$LOGS/$w.log" 2>/dev/null); case "$l" in *"switched off"*) ;; *"not answering"*) echo "lane $w: WAITING ($(echo "$l" | cut -c1-90))";; *) on="$on ${w#worker-}";; esac; done
echo "lanes claiming:$on   (a drafting lane logs nothing until done; cloud lanes on must be 1-2)"
for p in featureforge:7466 grillbot:7467 gpu-broker:7449 agent-manager-outreach:7447; do echo "plugin ${p%%:*} :${p#*:} -> $(code http://127.0.0.1:${p#*:}/)"; done
for u in agent-manager-tailnet-gateway session-agent outreach-sources am-node-registry; do echo "unit $u: $(systemctl --user is-active $u)"; done
echo "outreach-daily-draft.timer: $(systemctl --user is-enabled outreach-daily-draft.timer 2>/dev/null) (stays disabled until the owner approves a clean draft)"
