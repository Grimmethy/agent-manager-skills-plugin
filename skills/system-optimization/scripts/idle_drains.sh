#!/usr/bin/env bash
# Put background drain processes (any command line with --drain) in the idle IO class and nice 10.
# Reversible: ionice -c2 -n4 -p <pid>; renice 0 -p <pid>. Lasts until the process exits (a restart
# brings back whatever the launcher sets). Only takes effect on disks whose scheduler is bfq
# (io_snap.py says so in VERDICT); nice works everywhere.
# Usage: bash idle_drains.sh        (prints what it changed)
#        bash idle_drains.sh --dry  (prints only)
dry=0; [ "$1" = "--dry" ] && dry=1
n=0
for p in $(pgrep -f -- "--drain"); do
  name=$(tr '\0' ' ' </proc/$p/cmdline 2>/dev/null | grep -o '[A-Za-z0-9_-]*\(-tick\.js\|notifier\.js\|manager\)' | head -1)
  cls=$(ionice -p "$p" 2>/dev/null)
  case "$cls" in idle*) continue;; esac
  # the merge checker and the merger stay as they are: an idle job on a disk that is never free gets nothing, and merges stop (2026-12-28)
  case "$(tr '\0' ' ' < "/proc/$p/cmdline" 2>/dev/null)" in *checker-tick.js*|*merger-tick.js*) continue;; esac
  if [ $dry = 0 ]; then ionice -c3 -p "$p" 2>/dev/null; renice -n 10 -p "$p" >/dev/null 2>&1; fi
  echo "$p ${name:-?} (was: $cls)"; n=$((n+1))
done
echo "drains changed: $n$([ $dry = 1 ] && echo ' (dry run)')"
