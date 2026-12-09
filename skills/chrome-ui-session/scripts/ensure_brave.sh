#!/usr/bin/env bash
# Make sure Brave is running on the desktop session so the Claude-in-Chrome extension has a browser to connect to.
# Usage: ensure_brave.sh [URL]      prints "running <n> processes" or starts Brave and prints "started".
# The owner is often away from the machine: starting Brave here is expected. Never kill Brave from this skill.
set -euo pipefail
URL="${1:-about:blank}"
count() { ps -eo pid,args | awk '/opt\/brave.com\/brave\/brave/ && !/awk/ && !/ensure_brave/ {n++} END {print n+0}'; }
if [ "$(count)" -gt 0 ]; then echo "running $(count) processes"; exit 0; fi
export DISPLAY="${DISPLAY:-:0}"
nohup brave-browser "$URL" >/tmp/brave-launch.log 2>&1 &
for _ in $(seq 1 20); do sleep 1; [ "$(count)" -gt 0 ] && break; done
echo "started ($(count) processes); wait about 10-20 s, then call list_connected_browsers: the extension connects after Brave is up"
