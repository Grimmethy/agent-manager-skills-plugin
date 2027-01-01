#!/usr/bin/env bash
# Checks that carry.sh removes a stale approved diff before the review runs, so a
# copy from an earlier attempt can never pass as this run's approval.
# Run: bash skills/feature-manager/scripts/test-carry-stale-diff.sh
# Everything happens inside a temporary folder; no live queue or repo is touched.
set -u
HERE=$(cd "$(dirname "$0")" && pwd)
CARRY="$HERE/carry.sh"
T=$(mktemp -d)
trap 'rm -rf "$T"' EXIT
W="$T/work"; PD="$T/pd"; n=stale-test
mkdir -p "$W/approved" "$PD"
echo '{}' > "$PD/task-domains.json"
echo '{"rawText":"stale diff test","raisedFrom":"test"}' > "$W/$n.json"
echo '{"diffFile":"/dev/null"}' > "$W/$n-spec.json"
echo 'old patch from an earlier attempt' > "$W/approved/$n.reviewed.diff"
# The review cannot run in this temp folder, so the run ends with a non-approved result (exit 1).
(cd "$T" && bash "$CARRY" "$n" "$T/repo" "$PD" "stale diff test" "$W") > "$T/out.log" 2>&1
code=$?
fail=0
if [ -e "$W/approved/$n.reviewed.diff" ]; then echo 'FAIL: stale approved diff survived the run'; fail=1; fi
if [ "$code" -ne 1 ]; then echo "FAIL: exit code $code, expected 1"; fail=1; fi
if [ "$fail" -eq 0 ]; then echo 'PASS: stale approved diff removed, exit code 1'; fi
exit $fail
