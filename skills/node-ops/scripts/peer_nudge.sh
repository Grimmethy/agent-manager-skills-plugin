#!/bin/bash
# peer_nudge.sh <ssh-alias> <session-json-on-peer> <reply-file-on-peer> <message-file-here> [quiet-seconds]
# Nudges a peer Claude terminal through the Haiku relay (node-ops step: relay) when it has been quiet:
# its status is idle, or both its session file and its reply file are older than the quiet time.
# Prints NUDGED / OK-ACTIVE / ERROR. The quiet time is the caller's choice; it is an argument, not a built-in limit.
NODE="$1"; SESS="$2"; REPLY="$3"; MSG="$4"; QUIET="${5:-300}"
[ -n "$NODE" ] && [ -n "$SESS" ] && [ -n "$REPLY" ] && [ -f "$MSG" ] || { echo "ERROR usage"; exit 2; }
R=$(timeout 40 ssh -o ConnectTimeout=8 "$NODE" "python3 -c \"
import json,time,os,sys
d=json.load(open(os.path.expanduser('$SESS')))
now=time.time()
print(d.get('status'), int(now-d['updatedAt']/1000), int(now-os.path.getmtime(os.path.expanduser('$REPLY'))))\"" 2>/dev/null)
[ -n "$R" ] || { echo "ERROR no status from $NODE"; exit 1; }
set -- $R; STATUS=$1; SAGE=$2; RAGE=$3
if [ "$STATUS" = "idle" ] || { [ "$SAGE" -ge "$QUIET" ] && [ "$RAGE" -ge "$QUIET" ]; }; then
  scp -q "$MSG" "$NODE:/tmp/peer-nudge-msg.txt" && timeout 170 ssh -o ConnectTimeout=8 "$NODE" '$HOME/.local/bin/claude -p --model claude-haiku-5-5 --allowedTools "ListAgents SendMessage" < /tmp/peer-nudge-msg.txt; rm -f /tmp/peer-nudge-msg.txt' >/dev/null 2>&1
  echo "NUDGED status=$STATUS session_age=$SAGE reply_age=$RAGE"
else
  echo "OK-ACTIVE status=$STATUS session_age=$SAGE reply_age=$RAGE"
fi
