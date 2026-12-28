#!/bin/sh
# one line set every 60s: load, memory, io pressure, top processes. For finding the cause of a performance crash.
# usage: load_sample.sh <folder>   (the folder must exist; the log holds process command lines, so it is written private)
[ "$#" -eq 1 ] || { echo "usage: load_sample.sh <folder>" >&2; exit 2; }
[ -d "$1" ] || { echo "load_sample.sh: not a directory: $1" >&2; exit 2; }
umask 077
while :; do
  { date '+== %F %T'; cut -d' ' -f1-3 /proc/loadavg; free -m | grep -E '^(Mem|Swap):' | tr -s ' ' | cut -d' ' -f1,3,7; head -1 /proc/pressure/io; head -1 /proc/pressure/memory; ps -eo pcpu,rss,etime,args --sort=-pcpu | head -9 | cut -c1-180; } >> "$1/load-$(date +%F).log"
  sleep 60
done
