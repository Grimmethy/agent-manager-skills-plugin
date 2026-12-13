#!/bin/bash
# Stop ONE orphaned test child left behind by a checker trial (owner standing yes, see SKILL.md).
# Usage: bash kill_orphan.sh <pid>
# Refuses unless ALL hold: pid is numeric, owned by this user, its parent is init (pid 1), and its command line or working
# directory is inside a /tmp/checker-trial-* folder or a /tmp/feature-*-trial scratch folder. Sends SIGTERM, waits, reports. Never SIGKILL.
set -u
pid="${1:-}"
[[ "$pid" =~ ^[0-9]+$ ]] || { echo "usage: kill_orphan.sh <pid>"; exit 2; }
[ -d "/proc/$pid" ] || { echo "pid $pid is not running"; exit 0; }
[ "$(stat -c %U /proc/$pid)" = "$(id -un)" ] || { echo "REFUSED: pid $pid is not ours"; exit 1; }
ppid=$(awk '{print $4}' "/proc/$pid/stat")
[ "$ppid" = "1" ] || { echo "REFUSED: pid $pid has a live parent ($ppid): not an orphan"; exit 1; }
cmd=$(tr '\0' ' ' < "/proc/$pid/cmdline"); cwd=$(readlink "/proc/$pid/cwd" 2>/dev/null)
case "$cmd $cwd" in
  */tmp/checker-trial-*) ;;
  *) echo "REFUSED: pid $pid is not inside a checker-trial scratch folder: $cmd"; exit 1;;
esac
echo "stopping orphan $pid (cpu/etime: $(ps -o pcpu=,etime= -p $pid)): $cmd"
kill -TERM "$pid"; sleep 3
[ -d "/proc/$pid" ] && { echo "still running after SIGTERM: left alone (no SIGKILL); tell the owner"; exit 1; }
echo "gone"
