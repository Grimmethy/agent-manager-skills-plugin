#!/usr/bin/env bash
# owner-carry.sh <name> <repoRoot> <pipelineDir> "<task title>" <work dir>
# Runs carry.sh (not piped) for one hand-carried change, then pushes refs/heads/owner-merge/<name> ONLY when carry.sh exited 0
# and the record for this run has status approved. Otherwise it prints the review reason and pushes nothing.
# Exit 1: not approved, ambiguous record count, or a failed push.
set -u
[ $# -eq 5 ] || { sed -n 2,6p "$0"; exit 1; }
n=$1; R=$2; PD=$3; title=$4; W=$5
HERE=$(cd "$(dirname "$0")" && pwd)

# a stale approval from an earlier run must not be reused
rm -f "$W/approved/$n.reviewed.diff"

bash "$HERE/carry.sh" "$n" "$R" "$PD" "$title" "$W"
rc=$?

# carry.sh clears old records at its start, so this run leaves exactly its own record
cnt=$(ls "$W/carry-$n"/*.json 2>/dev/null | wc -l | tr -d ' ')
if [ "$cnt" -ne 1 ]; then
  echo "ambiguous record count: $cnt record(s) in $W/carry-$n (need exactly 1). Not pushed."
  exit 1
fi
F=$(ls "$W/carry-$n"/*.json)
st=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('status'))" "$F" 2>/dev/null)

if [ "$rc" -ne 0 ] || [ "$st" != approved ]; then
  echo "NOT APPROVED (carry exit code $rc, record status ${st:-none}). Reason:"
  python3 "$HERE/review_reason.py" "$F" "$W/review-$n.log"
  echo "Not pushed."
  exit 1
fi

if git -C "$R" push origin "HEAD:refs/heads/owner-merge/$n"; then
  echo "pushed owner-merge/$n"
else
  echo "push of owner-merge/$n failed. Fix the cause and run again."
  exit 1
fi
