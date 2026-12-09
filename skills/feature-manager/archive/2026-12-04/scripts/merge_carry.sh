#!/bin/bash
# merge_carry.sh <repoRoot> <base> <task-id-number> <reviewed.diff> "<words of the title for the base log>" <test command...>
# The whole merge sequence for a hand carry: wait for apply, scan, wait for the branch on the list, check, record the verdict, scan, wait for the list to show it, ONE merge request.
# Prints a final line starting RESULT: . Never forces, never retries the merge request.
R="$1"; BASE="$2"; K="$3"; DIFF="$4"; WORDS="$5"; shift 5
D=~/.claude/skills/feature-manager/scripts
# REASON (optional, environment): the first reason line of the verdict. The default names the 2026-11-30 owner rule; set your own when that is not why you merge.
REASON_TXT="${REASON:-Hand-carried change, approved by the pipeline review with real votes; re-checked from scratch by the feature-manager session (owner 2026-11-30: carry stalled pieces; merge what is ready).}"
merged(){ git -C "$R" fetch -q origin 2>/dev/null; git -C "$R" log "origin/$BASE" --oneline -15 | grep -q -F "$WORDS"; }
n=0; until git -C "$R" fetch -q origin 2>/dev/null; git -C "$R" branch -r | grep -q "$K" || merged; do n=$((n+1)); [ $n -gt 80 ] && { echo "RESULT: not applied after 40 minutes"; exit 0; }; sleep 30; done
if merged; then echo "RESULT: merged (by the merge loop)"; exit 0; fi
B=$(git -C "$R" branch -r | tr -d ' ' | grep "$K" | head -1 | sed 's|^origin/||'); H=$(git -C "$R" rev-parse "origin/$B")
lst(){ curl -s -m 60 "localhost:7420/api/git/unmerged-branches?projects=all" | python3 -c "
import sys,json
d=json.load(sys.stdin); d=d if isinstance(d,list) else d.get('branches',[])
h=[b for b in d if '$K' in b.get('branch','')]
print(('listed '+str(h[0].get('verdict'))+' '+str(h[0].get('source'))) if h else 'absent')"; }
scan(){ curl -s -m 90 -X POST -G "localhost:7420/api/git/unmerged-branches/scan-project" --data-urlencode "project=$R" -o /dev/null; }
scan; n=0; until lst | grep -q "^listed"; do n=$((n+1)); [ $n -gt 24 ] && break; sleep 30; done
C=$(CHECK_ONLY=1 "$D/merge_ready.sh" "$R" "$BASE" "$K" "$DIFF" "$@" 2>&1 | grep -E "^READY|NOT READY" | head -1)
echo "check: ${C:0:200}"
case "$C" in READY*) ;; *) echo "RESULT: not ready, nothing recorded or merged"; exit 0;; esac
python3 "$D/record_verdict.py" "$R" "$B" "$H" merge "$REASON_TXT" "Branch equals the reviewed patch; trial merge onto $BASE is clean; its tests pass on the trial merge." | cut -c1-60
scan; n=0; until lst | grep -q "merge chat"; do n=$((n+1)); [ $n -gt 20 ] && break; sleep 30; merged && { echo "RESULT: merged (by the merge loop)"; exit 0; }; done
echo "list: $(lst)"
if merged; then echo "RESULT: merged (by the merge loop)"; exit 0; fi
OUT=$(REASON="$REASON_TXT" "$D/merge_ready.sh" "$R" "$BASE" "$K" "$DIFF" "$@" 2>&1 | grep -v -i "gc\|prune\|cleanup\|^$" | tail -2)
echo "${OUT:0:400}"
if merged; then echo "RESULT: merged"; else echo "RESULT: NOT merged (see the lines above; do not send another request this wake)"; fi
[ -z "$(git -C "$R" status --short --untracked-files=no)" ] && git -C "$R" merge -q --ff-only "origin/$BASE" 2>/dev/null
echo "checkout behind: $(git -C "$R" rev-list --count HEAD..origin/$BASE)"
