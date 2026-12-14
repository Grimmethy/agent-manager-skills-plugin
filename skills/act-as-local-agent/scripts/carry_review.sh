#!/bin/sh
# Real review of <carry dir>/task.json. Usage: carry_review.sh <carry dir> <pipeline dir of the target repo>
# The carry dir also holds base/, a clean worktree of the target repo's default branch.
set -e
D=$1; P=$2; AM=$(skill-config get REPOS)/agent-manager
cd "$AM"; set -a; . ./agent-manager.env; set +a
export AGENT_MANAGER_REPO_ROOT="$D/base" AGENT_MANAGER_PIPELINE_DIR="$P" AGENT_MANAGER_DOMAINS_PATH="$P/task-domains.json" AGENT_MANAGER_CORE_REPO_ROOT="$AM"
node src/review-task.js "$D/task.json" > "$D/review.log" 2>&1
python3 -c "
import json,sys;t=json.load(open(sys.argv[1]))
print(t.get('status'),t.get('reviewCaveat'),[str(v.get('verdict') if isinstance(v,dict) else v)[:12] for v in t.get('localVotes') or []]); print(str(t.get('blockedReason'))[:900]); print(t['history'][-1]['stage'],t['history'][-1]['detail'][:200])" "$D/task.json"
