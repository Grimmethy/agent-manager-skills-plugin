# History: why the rules exist (dated findings)

You do not need this file to do the job. Open it when a rule seems odd and you want the reason, or before proposing to change a rule.

## 2026-11-16: the role is agreed
- Feature manager = support, not builder. Lanes build, the merge loop merges, the manager supports through the browser, files and tracks friction, and is woken only by stalls.
- Investigate what already exists before filing: twice that day a filed task duplicated an existing Feature Forge piece.
- Feature requests go through the Feature Forge page with its Grill. A workaround is a finding.

## 2026-11-17: premium at filing
- A friction task that blocks work is filed premium by the manager without being asked. The owner had to ask for premium afterwards too many times.

## 2026-11-28: lanes and projects
- Premium pieces in `grillbot` and `feature-forge` sat unclaimed for 15 hours to 3 days. Pinning became part of the job.
- The assign route only reaches the active project. A lane took premium work from another project only when home had none (home had 355). Premium share was built for that.
- "Built is not wired": a module was called nearly complete although nothing required it and its assumptions did not hold on real records. Check that a module is used outside its tests.
- The owner wants out of the loop: carry work end to end without check-ins. Merges outside the route and switch flips still need a yes each time.
- Never skip the Feature Forge Grill to save tokens. A failed Grill is a finding, then fall back.

## 2026-11-29: first real project switch
- Speed after a pin: 6 to 30 minutes to an applied branch on the 3090.
- A pin does not survive a hub split or a review rejection.
- **The merger was blind from 26 to 29 November.** Every approved branch was dropped as "not on the dashboard branch list": the merger accepted only
  a bare array and the list had become `{branches, scan}`. Lesson: when the same refusal is on every branch, count it in the ledger and find
  the last positive outcome before believing a per-branch explanation.
- A lane built a task faithfully on a false premise in its text (a network address for the arbiter that does not exist) and nested it into hubs twice. Read the premise.
- The grill bot's first re-answer batch made the model server reload the whole model on every switch (the bot asked for a different context size than the lanes):
  lane requests went from 9 seconds to 146 and 208 seconds. Fixed the same day. Lesson: one model, one context size, everything through the arbiter.

## 2026-11-30: a long night, and the reason for most of sections 1 and 4
- **Retries made the dashboard slower.** Three approved fixes waited more than three hours. Timed-out merge and verdict requests were still running inside
  the dashboard; resending stacked full list rebuilds. Rule 7 and `merge_ready.sh` come from this.
- **The hub scan cost 13.5 seconds of CPU per list build** (632 folder scans, 2.9 million name matches). Found by profiling in a separate read-only process.
- **Fixing that exposed a worse problem.** The slow scan had been keeping concurrent list builds apart. Without it, every request built its own list at once:
  679 git checkouts, load average 300, twice. A shorter checkout timeout made it worse (nothing was remembered). The kill switch
  `AGENT_MANAGER_HUB_NAME_CACHE=false` put the old behaviour back until the build gate was merged. Lesson: after any dashboard change, restart, WATCH, and have the off switch ready.
- **Two merges were done with plain git, each on the owner's explicit yes**, because the fix was the thing the merge route needed. One yes per merge.
- **Four times a process-kill one-liner killed its own shell** (the pattern matched the command's own text). Rule 5 and `dash.sh` come from this.
- **A runner sat silent for 28 minutes** on a merge that would have worked at once: its output was buffered and its wait loop hid the real answer. Scripts now print each answer as it comes.
- **22 of 94 holds were for branches that no longer existed.** All had been merged, discarded with a decision, or redrafted; nothing recorded that on the hold. A closing stage was built (dry-run until the owner turns it on).
- **The Needs-Work worker's duplicate-answer guard had been dead since a lane change the day before**: it compared field names nothing writes, and the lane's own tests used the same wrong names. Lesson: a test that builds its input by hand can agree with the code and still be wrong; test through the real reader.
- **The grill bot said merge to 62 of 68 holds.** A truth set of 21 read by hand agreed with it 3 times. 17 of the 21 were one piece of an unfinished hub.
  The question had never shown the bot the usage or hub facts, and had only allowed "merge" or "discard". After the change: 12 of 21, and every answer it stood behind was right.
- **The evidence gate passed a pack with no usage check as "nothing unused".** Missing is not zero.
- **Thin Feature Forge pieces fail in lanes**: empty drafts and invented file names within the hour. Put the rules in each piece, or carry it.

## Merge loop facts (as of 2026-11-30)
- Checker classes: docs-only, tests-only and new-files-only may be merged after deterministic checks. Anything that edits an existing code file is class `other`.
- The merger acts on a merge verdict from the checker, the Needs-Work worker or a person, and must not hold a clean class-other merge for a second reader (owner 2026-11-25).
- The redraft sweep requeues a task whose branch has a needs-work verdict and deletes the branch. A verdict that rests only on a named check is not redrafted once the check has changed.
- A merge into another project's base fast-forwards that project's checkout when it is safe.

## Future: the overseer worker loop
The plan is to turn this role into a pipeline worker (skill `am-loop-builder`): a trigger plus one drain, no timer, woken by stall events;
scripts gather every fact and a small model writes only friction text and owner messages; one feature item per tick;
closed outcomes WAIT, FILE-FIX, TRACK-FIX, RETRY (only after the fix merged), ASK-OWNER, DONE; never edits code, merges, discards or restarts;
dry-run 15 minutes, then the owner turns it on. The feature shepherd worker (pipeline-ops, in dry-run) is the first part of that.
`scripts/feature_status.py` is the fact gatherer such a loop would start from.
