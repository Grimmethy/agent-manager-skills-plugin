#!/usr/bin/env bash
# merge_ready.sh <repoRoot> <base branch> <words that pick ONE agent/ branch> <reviewed diff file | -> <test command ...>
#
# The LAST gate before a merge, and then the merge itself through the dashboard's own merge route. For ONE branch.
#   1. finds the one remote branch whose name contains the words
#   2. (unless the diff is "-") checks the branch still equals the reviewed patch: same added and removed lines
#   3. trial-merges it onto the base in a scratch worktree and runs the test command on that merge
#   4. prints READY or NOT READY with the reason. With CHECK_ONLY=1 it stops here.
#   5. records ONE merge verdict (source chat) and sends ONE merge request, then WAITS for the branch to appear in the base.
#      It never resends while waiting: a request the client gave up on still finishes inside the dashboard, and
#      resending stacks work on it (2026-11-30: three approved fixes waited hours because of retries).
# Exit 0 = merged (or READY with CHECK_ONLY=1). Exit 1 = not ready or not merged; nothing was forced.
#
# Usage: merge_ready.sh [--check-only] [--reason "text"] <repoRoot> ...  (flags preferred: the allow rule matches the plain command)
# Environment: CHECK_ONLY=1 (stop after the check) | WAIT_MIN=25 (minutes to wait for landing) | REASON="why you agree" (goes into the verdict)
# Examples:
#   CHECK_ONLY=1 merge_ready.sh <REPOS>/grillbot main the-grill-bot-question /path/reviewed.diff python3 -m unittest discover -s tests
#   merge_ready.sh <AM_REPO> master share-one-conflict-check - .venv/bin/python -m unittest discover -s python/dashboard -p "test_branch_conflict*.py"
set -u
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link;
# a machine without config gets the placeholder text back.
sc() { local c; for c in "$(dirname "$(readlink -f "$0")")/../../../scripts/skill_config.py" "$HOME/.local/bin/skill-config"; do
  [ -f "$c" ] && python3 "$c" get "$1" 2>/dev/null && return 0; done; echo "{$1}"; }
[ $# -ge 5 ] || { sed -n 2,18p "$0"; exit 1; }
# Flags (so a permission rule can match the command by its prefix): --check-only, --reason "text" (same as CHECK_ONLY=1 / REASON=)
while [ "${1:-}" = "--check-only" ] || [ "${1:-}" = "--reason" ]; do
  if [ "$1" = "--check-only" ]; then CHECK_ONLY=1; shift; else REASON=$2; shift 2; fi
done
R=$1; BASE=$2; KEY=$3; DIFF=$4; shift 4
HERE=$(cd "$(dirname "$0")" && pwd)
export TMPDIR=${TMPDIR:-$(sc TEST_TMP)} PYTHONDONTWRITEBYTECODE=1
mkdir -p "$TMPDIR"
q(){ grep -v -i "gc.log\|git prune\|^warning: \|Automatic cleanup\|^and remove\|^$"; }
sig(){ grep -E "^[+-]" | grep -v -E "^(\+\+\+|---)" | md5sum | cut -c1-12; }

git -C "$R" fetch -q origin 2>&1 | q
mapfile -t BRS < <(git -C "$R" branch -r | tr -d ' ' | grep "^origin/agent/" | grep -F -- "$KEY")
[ ${#BRS[@]} -eq 1 ] || { echo "NOT READY: ${#BRS[@]} remote agent branches contain '$KEY' (need exactly one)"; printf '   %s\n' "${BRS[@]:0:6}"; exit 1; }
BR=${BRS[0]}; B=${BR#origin/}; SHA=$(git -C "$R" rev-parse "$BR")
if git -C "$R" merge-base --is-ancestor "$SHA" "origin/$BASE" 2>/dev/null; then echo "ALREADY MERGED: $B is in origin/$BASE (do not merge again)"; exit 0; fi

if [ "$DIFF" != "-" ]; then
  [ -f "$DIFF" ] || { echo "NOT READY: reviewed diff file not found: $DIFF"; exit 1; }
  a=$(git -C "$R" diff "origin/$BASE...$BR" | sig); b=$(sig < "$DIFF")
  [ "$a" = "$b" ] || { echo "NOT READY: the branch ($a) differs from the reviewed patch ($b). Someone changed it after review: read it again before any merge."; exit 1; }
fi

WT="$TMPDIR/merge-ready-$$"
git -C "$R" worktree add -q --detach "$WT" "origin/$BASE" 2>&1 | q
( cd "$WT" && git merge -q --no-commit --no-ff "$BR" >/dev/null 2>&1 ); rc=$?
if [ $rc -ne 0 ] || [ -n "$(git -C "$WT" diff --name-only --diff-filter=U)" ]; then
  echo "NOT READY: the trial merge onto $BASE conflicts in: $(git -C "$WT" diff --name-only --diff-filter=U | tr '\n' ' ')"
  git -C "$R" worktree remove --force "$WT" >/dev/null 2>&1; exit 1
fi
# The tests get a scratch home folder: with the real one some write live files, or refuse to run (3 false failures on 2026-12-27).
BOXED="$HOME/.claude/skills/feature-manager/scripts/boxed.sh"; TESTHOME=$(mktemp -d "$TMPDIR/merge-ready-home-XXXXXX") || { echo "NOT READY: no scratch home for the tests"; exit 1; }
( cd "$WT" && HOME="$TESTHOME" "$BOXED" "$@" ) > "$WT.testlog" 2>&1; trc=$?
tail -c 800 "$WT.testlog" | grep -E "^# (pass|fail) |^Ran |^OK|^FAILED|^=+ .*(passed|failed)" | tr '\n' ' '; echo "(test exit $trc)"
git -C "$R" worktree remove --force "$WT" >/dev/null 2>&1
if [ $trc -ne 0 ]; then echo "NOT READY: the tests do not pass on the trial merge (log: $WT.testlog). If the same tests fail on a clean checkout of $BASE, say so and use a test command that leaves them out."; exit 1; fi
rm -f "$WT.testlog"
echo "READY: $B @ ${SHA:0:10}$([ "$DIFF" != "-" ] && echo ' equals the reviewed patch,') trial merge onto $BASE is clean, tests pass on it"
[ "${CHECK_ONLY:-}" = 1 ] && exit 0

DEFAULT_REASON="Merge-ready check: the trial merge onto the base is clean and the tests of the change pass on it."
# A scan the dashboard could not finish in its own 30 s answers {"error": ...} and goes on in the background: the list is still the old one, without the verdict
# (2026-12-23: a merge was refused with "verdict is None"). Ask again until a scan finishes, at most 4 times; the merge route still decides.
scan(){ local o i; for i in 1 2 3 4; do o=$(curl -s -m 120 -X POST "localhost:7420/api/git/unmerged-branches/scan-project?project=$R"); case "$o" in ''|*'"error"'*) sleep 15;; *) return 0;; esac; done; echo "no scan finished in 4 tries; the list may be old"; }
# A branch pushed to just before this run is still listed with its old commit, and the verdict is refused ("verdict is for an older commit"): scan, then record once more (2026-12-25).
rec(){ python3 "$HERE/record_verdict.py" "$R" "$B" "$SHA" merge "${REASON:-$DEFAULT_REASON}"; }
rec || { scan; rec; } || echo "(the verdict call did not answer; it may still be recorded)"
# 2026-12-27: for a branch pushed minutes ago the dashboard answers "pending": the verdict is PARKED until a branch scan lists the branch, and the merge is then refused
# ("verdict is merge from worker"). Look in the store itself; while it is not there: scan, record once more, look again.
saved(){ python3 - "$R" "$B" "$SHA" <<'PY'
import json,os,sys
r,b,sha=sys.argv[1:4]
sys.path.insert(0, os.path.expanduser('~/.claude/skills/build-loop/scripts'))
from merge_branch import queue_dirs
for q in queue_dirs(r.rstrip('/')):
    try: v=json.load(open(os.path.join(q,'branch-verdicts.json'))).get(b,{}).get(sha,{})
    except Exception: continue
    if v.get('verdict')=='merge' and v.get('source') in ('chat','manual'): sys.exit(0)
sys.exit(1)
PY
}
for i in 1 2 3 4 5; do saved && break; echo "the verdict is parked, not saved yet (look $i) -> scan and record again"; scan; saved && break; sleep 15; rec >/dev/null; done
# No scan here (2026-12-25): merge_branch.py --direct reads the saved verdict and git for this one branch. A scan runs only when the verdict is not saved yet.
landed(){ git -C "$R" fetch -q origin 2>/dev/null; git -C "$R" merge-base --is-ancestor "$SHA" "origin/$BASE" 2>/dev/null; }
dash_pids(){ ps -eo pid,comm,args | awk '$2 ~ /^python/ && $0 ~ /python\/dashboard\/app\.py/ {print $1}' | sort | tr '\n' ' '; }
for attempt in 1 2 3; do
  before=$(dash_pids)
  out=$(timeout 700 python3 "$HOME/.claude/skills/build-loop/scripts/merge_branch.py" "$B" "$SHA" --project "$R" --lock-wait 300 --direct --base "$BASE" 2>&1 | q | head -1 | cut -c1-200)
  if landed; then echo "MERGED into $BASE (request $attempt): $out"; exit 0; fi
  case "$out" in
    *409*|*mid-apply*|*WAITED*) echo "request $attempt: $out -> a short wait, then once more"; sleep 30; continue;;      # the apply loop or another merge held the lock: nothing was sent or done
    *"route answered 500"*"git fetch"*"failed"*|*"route answered 503"*'"network"'*) echo "request $attempt: $out -> the server's fetch failed before the merge and nothing landed; a short wait, then once more"; sleep 30; continue;;      # answered, so no request is still running (2026-12-25: a ref lock held by another fetch cost a 25-minute wait)
    *"Remote end closed connection"*) now=$(dash_pids); if [ -n "$now" ] && [ "$now" != "$before" ]; then echo "request $attempt: the dashboard restarted during the merge (its own .py files changed) and nothing landed; that request died with it -> once more"; sleep 45; if landed; then echo "MERGED into $BASE (request $attempt, seen after the restart)"; exit 0; fi; continue; fi;;      # 2026-12-25; not needed once both merge routes hold the reload (task 1797350206001)
    *"need a current chat/manual merge"*) if [ "$attempt" = 1 ]; then echo "request 1 refused before the dashboard saw the new verdict -> fresh scan, then once more (2026-12-06: every first request was refused this way)"; scan; sleep 20; continue; fi
                                echo "request $attempt REFUSED: $out"; exit 1;;
    *REFUSED*)                  echo "request $attempt REFUSED: $out"; echo "   The dashboard does not list the branch as a current, conflict-free merge. Ask for a fresh scan (it was asked once above), check the verdict is recorded, then run this again. Do not force."; exit 1;;
  esac
  echo "request $attempt gave no clear answer: $out -> waiting up to ${WAIT_MIN:-25} minutes for it to land, without resending"
  for i in $(seq 1 $(( ${WAIT_MIN:-25} * 2 ))); do landed && { echo "MERGED into $BASE (landed after the client stopped waiting)"; exit 0; }; sleep 30; done
done
echo "NOT MERGED after 3 requests. Check the dashboard is healthy (scripts/dash.sh health) before anything else."; exit 1
