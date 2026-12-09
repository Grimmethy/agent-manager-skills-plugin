#!/usr/bin/env bash
# Is the branch the apply loop pushed the SAME code I built and reviewed? Compares every changed file with the local build worktree.
# usage: verify-branch.sh <repo> <base-ref e.g. origin/main> <branch-name-fragment> <local-build-worktree>
# prints: the pushed branch, the changed-file list, and for each file "same" or "DIFF". Exit 1 on any DIFF or no branch.
# Then YOU run: the whole suite on a clean worktree of the pushed head, and the new tests against a clean base (they must fail there).
set -u
REPO="${1:?repo}"; BASE="${2:?base ref}"; FRAG="${3:?branch fragment}"; LOCAL="${4:?local worktree}"
cd "$REPO" || exit 1
git fetch -q --prune
B="$(git branch -r | tr -d ' ' | grep -F "$FRAG" | head -1 | sed 's|^origin/||')"
[ -n "$B" ] || { echo "no pushed branch matching '$FRAG' yet (its name comes from the record's ORIGINAL id slug, not its edited title)"; exit 1; }
echo "branch: $B"; bad=0
for f in $(git diff --name-only "$BASE"..."origin/$B"); do
  if cmp -s <(git show "origin/$B:$f") "$LOCAL/$f"; then echo "same  $f"; else echo "DIFF  $f"; bad=1; fi
done
exit $bad
