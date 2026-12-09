#!/bin/bash
# Read-only status for the 30-minute check-in (feature-manager skill, "Check-in routine"). Prints pressure, health, ports, watchdog, lanes, checker, open friction ids, hot processes.
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link;
# a machine without config gets the placeholder text back.
sc() { local c; for c in "$(dirname "$(readlink -f "$0")")/../../../scripts/skill_config.py" "$HOME/.local/bin/skill-config"; do
  [ -f "$c" ] && python3 "$c" get "$1" 2>/dev/null && return 0; done; echo "{$1}"; }
REPOS=$(sc REPOS)
head -1 /proc/pressure/io; head -1 /proc/pressure/cpu; date +%H:%M
D=$(dirname "$0"); timeout 40 bash "$D/dash.sh" health 2>&1 | head -1
for p in 7466 7467 7447 7449; do echo -n "$p:$(timeout 8 curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:$p/) "; done; echo
timeout 90 bash ~/.claude/skills/session-startup/scripts/startup_status.sh 2>&1 | grep -E "heartbeat|claiming|DOWN"
tail -2 ~/.local/state/pipeline-ops/checker-ledger.jsonl | python3 -c "
import sys,json
for l in sys.stdin: d=json.loads(l);print('checker',d.get('at','')[11:16],d.get('outcome'),str(d.get('key'))[:90])"
# open friction ids: one per line in ~/.config/feature-manager/friction-ids.txt (id suffix), shows the queue folder each sits in
[ -f ~/.config/feature-manager/friction-ids.txt ] && while read id; do [ -n "$id" ] && echo -n "$id:$(ls "$REPOS"/*/queue/*/*$id* 2>/dev/null | sed 's|.*/queue/||;s|/.*||' | head -1) "; done < ~/.config/feature-manager/friction-ids.txt; echo
ps -eo pid,pcpu,etime,args --sort=-pcpu | sed -n 2,6p | cut -c1-140
