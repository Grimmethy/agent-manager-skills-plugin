#!/usr/bin/env bash
# merge_if_tested.sh <repo folder name> <base> <task id digits> "<reason>" <node test files...>
# Merges a lane's branch only when its diff equals refs/keep/tested-<id> (the version a session wrote, tested and handed over), through merge_ready.sh
# (trial merge, tests, verdict, one merge request). A different diff is printed and nothing is merged. Run it on the primary node.
# Not for safety-check code: that also needs a second reader (references/merge-safety-check-code.md).
set -u
S=$(dirname "$(readlink -f "$0")"); REPOS=$(skill-config get REPOS 2>/dev/null || "$HOME/.local/bin/skill-config" get REPOS)
R=$REPOS/${1:?repo}; base=${2:?base}; k=${3:?id}; why=${4:?reason}; shift 4; [ $# -gt 0 ] || { echo "name at least one test file"; exit 2; }
cd "$R" || exit 2; git fetch -q origin
b=$(git for-each-ref refs/remotes/origin/agent --format='%(refname:short)' | grep -- "$k\$") || { echo "no branch for $k"; exit 1; }
git rev-parse -q --verify "refs/keep/tested-$k" >/dev/null || { echo "no refs/keep/tested-$k"; exit 1; }
lines() { grep '^[+-]' | grep -v '^+++\|^---' | md5sum; }; m=$(git merge-base "origin/$base" "$b")
if [ "$(git diff "$m" "$b" | lines)" != "$(git diff "refs/keep/tested-$k^" "refs/keep/tested-$k" | lines)" ]; then
  echo "DIFFERS from the tested version, not merged"; git diff --stat "$m" "$b"; git diff "refs/keep/tested-$k" "$b" -- $(git diff --name-only "$m" "$b") | head -80; exit 1
fi
echo "same as the tested version"; L=$(mktemp)
for _ in 1 2; do
  while pgrep -f "^bash [^ ]*merge_ready.sh" >/dev/null; do sleep 4; done
  timeout -k 5 560 bash "$S/merge_ready.sh" --reason "$why" "$R" "$base" "$k" - node --test "$@" > "$L" 2>&1; rc=$?
  tail -7 "$L" | cut -c1-400; grep -q "need a current chat/manual merge" "$L" || break
done; rm -f "$L"; exit $rc
