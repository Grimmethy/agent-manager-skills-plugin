#!/usr/bin/env bash
# carry.sh <name> <repoRoot> <pipelineDir> "<task title>" <work dir>
#
# Takes ONE hand-carried change through the REAL review and, if approved, places it for the apply loop. Use it ONLY when the owner
# said to carry that change by hand (references/hand-carry.md has the whole procedure and the rules for the texts).
#
# Before running it, the work dir must hold these three files:
#   <work dir>/<name>.json        {"rawText": "...the task text...", "raisedFrom": "claude-code-session (owner instruction <date>: <words>)"}
#   <work dir>/<name>-spec.json   the spec for scripts/fill_record.py (diffFile, orient, plan, criteria, summary)
#   the patch named in the spec's diffFile
#
# What it does:
#   1. creates the task record in a scratch pipeline folder (never in the live queue, where a lane would claim it within seconds)
#   2. fills it (fill_record.py) and runs the real review: node src/review-task.js, with the target repo's settings
#   3. prints the review result. NOT approved: it stops; read <work dir>/review-<name>.log and the reason, fix the work, run again.
#   4. approved: copies the record and the reviewed patch to <work dir>/approved/, places the record in <pipelineDir>/queue/approved/
#      and sets premium through the dashboard route when the record says premium. The apply loop then pushes agent/<task id>.
#   It does NOT merge. When the branch is on origin: scripts/merge_ready.sh <repoRoot> <base> <words> <work dir>/approved/<name>.reviewed.diff <tests>
#
# The review uses the local model through the pipeline's own review code and its arbiter lease. Never call Ollama yourself.
set -u
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link;
# a machine without config gets the placeholder text back.
sc() { local c; for c in "$(dirname "$(readlink -f "$0")")/../../../scripts/skill_config.py" "$HOME/.local/bin/skill-config"; do
  [ -f "$c" ] && python3 "$c" get "$1" 2>/dev/null && return 0; done; echo "{$1}"; }
[ $# -eq 5 ] || { sed -n 2,19p "$0"; exit 1; }
n=$1; R=$2; PD=$3; title=$4; W=$5
A=$(sc AM_REPO)
HERE=$(cd "$(dirname "$0")" && pwd)
for f in "$W/$n.json" "$W/$n-spec.json" "$PD/task-domains.json"; do [ -f "$f" ] || { echo "missing file: $f"; exit 1; }; done
python3 -c "import json,sys;d=json.load(open(sys.argv[1]));assert d.get('rawText') and d.get('raisedFrom'),'the task file needs rawText and raisedFrom'" "$W/$n.json" || exit 1
mkdir -p "$W/carry-$n" "$W/pl-$n" "$W/approved"; rm -f "$W/carry-$n"/*.json; rm -rf "$W/pl-$n/queue"; cp "$PD/task-domains.json" "$W/pl-$n/"; rm -f "$W/approved/$n.reviewed.diff"
(
  cd $A && set -a && source agent-manager.env && set +a
  export AGENT_MANAGER_REPO_ROOT=$R AGENT_MANAGER_PIPELINE_DIR=$W/pl-$n AGENT_MANAGER_DOMAINS_PATH=$W/pl-$n/task-domains.json
  node src/queue-adhoc-task.js --title "$title" --prompt-context-file "$W/$n.json" --domain adhoc > "$W/queue-$n.log" 2>&1
  mv "$W/pl-$n/queue/adhoc"/*.json "$W/carry-$n/" 2>/dev/null
  F=$(ls "$W/carry-$n"/*.json 2>/dev/null | head -1); [ -n "$F" ] || { echo "the task record was not created: read $W/queue-$n.log"; exit 1; }
  python3 "$HERE/fill_record.py" "$F" "$W/$n-spec.json" || exit 1
  export AGENT_MANAGER_CORE_REPO_ROOT=$A AGENT_MANAGER_PIPELINE_DIR=$PD AGENT_MANAGER_DOMAINS_PATH=$PD/task-domains.json
  # Owner 2026-12-17: with the local model down, a carry can be reviewed by a cloud lane instead. Set
  # CARRY_REVIEW_OLLAMA_URL to an enabled cloud gateway from lanes.json (and CARRY_REVIEW_MODEL); unset = the local model as before.
  if [ -n "${CARRY_REVIEW_OLLAMA_URL:-}" ]; then export OLLAMA_URL="$CARRY_REVIEW_OLLAMA_URL"; [ -n "${CARRY_REVIEW_MODEL:-}" ] && export LOCAL_MODEL="$CARRY_REVIEW_MODEL"; echo "review through $OLLAMA_URL (${LOCAL_MODEL:-default model})"; fi
  echo "review running (a few minutes) ..."
  node src/review-task.js "$F" > "$W/review-$n.log" 2>&1
) || exit 1
F=$(ls "$W/carry-$n"/*.json | head -1)
st=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1])).get('status'))" "$F")
if [ "$st" != approved ]; then
  echo "REVIEW RESULT: $st (NOT approved). Reason:"
  python3 "$HERE/review_reason.py" "$F" "$W/review-$n.log"
  echo "Fix the work or the texts for THAT reason, then run this again. Never reword values to slip past a gate: fix what the gate found, or tell the owner."
  exit 1
fi
diff_file=$(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['diffFile'])" "$W/$n-spec.json")
cp "$diff_file" "$W/approved/$n.reviewed.diff"; cp "$F" "$W/approved/"
cp "$F" "$PD/queue/approved/" || { echo "could not place the record in $PD/queue/approved"; exit 1; }
id=$(basename "$F" .json)
echo "REVIEW RESULT: approved. Placed: $id"
if python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('premiumPriority') else 1)" "$F"; then
  curl -s -m 30 -X POST "localhost:7420/api/task-anywhere/$id/premium-priority?project=$R" -H 'Content-Type: application/json' -d '{"premium":true}' | cut -c1-80; echo
fi
echo "Next: wait for the apply loop to push agent/$id (git -C $R fetch; git -C $R branch -r | grep $id), then run merge_ready.sh with $W/approved/$n.reviewed.diff"
