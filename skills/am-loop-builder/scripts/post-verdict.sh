#!/usr/bin/env bash
# Post a branch verdict to the dashboard and WAIT until it is recorded (the response stops saying pending:true). Exit 0 = recorded, 1 = still pending.
# usage: post-verdict.sh <repoRoot> <branch> <verdict.json> [max_wait_seconds=900]
# verdict.json: {"verdict":"merge|needs-work|hold|discard","source":"chat","sha":"<git rev-parse origin/<branch>>","reasons":["specific evidence", ...]}
# Why a script: the dashboard's cache lags 1-8 minutes after a push; a fixed eight retries once ran out and the branch was merged with NO verdict on its card.
set -u
ROOT="${1:?repoRoot}"; BRANCH="${2:?branch}"; FILE="${3:?verdict.json}"; MAX="${4:-900}"
ENC_ROOT="$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "$ROOT")"
ENC_BR="$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1],safe=""))' "$BRANCH")"
URL="${AGENT_MANAGER_URL:-http://localhost:7420}/api/git/branches/$ENC_BR/verdict?project=$ENC_ROOT"
start=$(date +%s)
while :; do
  out="$(curl -s -m 60 -X POST -H 'content-type: application/json' --data @"$FILE" "$URL")"
  if ! printf '%s' "$out" | grep -q '"pending":true'; then
    if printf '%s' "$out" | python3 -c 'import json,sys; d=json.load(sys.stdin); sys.exit(0 if d.get("reasons") else 1)' 2>/dev/null; then echo "RECORDED"; exit 0; fi
    echo "not recorded: $(printf '%s' "$out" | cut -c1-200)"; exit 1
  fi
  [ $(( $(date +%s) - start )) -ge "$MAX" ] && { echo "STILL PENDING after ${MAX}s: do not merge; tell the owner"; exit 1; }
  sleep 30
done
