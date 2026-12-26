#!/bin/sh
# one line set every 60s: load, memory, io pressure, top processes. For finding the cause of a performance crash.
while :; do
  { date '+== %F %T'; cut -d' ' -f1-3 /proc/loadavg; free -m | awk '/Mem|Swap/{print $1,$3,$7}'; head -1 /proc/pressure/io; head -1 /proc/pressure/memory; ps -eo pcpu,rss,etime,args --sort=-pcpu | head -9 | cut -c1-180; } >> "${1:-.}/load-$(date +%F).log"
  sleep 60
done
