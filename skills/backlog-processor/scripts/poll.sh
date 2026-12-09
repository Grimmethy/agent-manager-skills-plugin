#!/bin/bash
# usage: poll.sh <minutes>  - sleep, then print Unmerged Branches counts, the Unverified list and lane heartbeats. Run it with run_in_background.
cd "${BP_DIR:-$PWD}"; D="$(dirname "$0")"
sleep $(( ${1:-20} * 60 ))
date -u +%H:%M
node "$D/ui.mjs" "click|Unmerged Branches" "wait|4000" "text|#main|110"
node "$D/ui.mjs" "click|Unmerged Branches" "wait|3500" "click|Unverified (" "wait|1500" "text|#main|6000" | grep -E "^agent/"
node "$D/ui.mjs" "click|Workers" "wait|4000" "text|#main|7000" | grep -E "^pid" | cut -c1-200
