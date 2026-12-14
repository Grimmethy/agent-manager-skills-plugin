---
name: feature-manager
description: Manage the owner's Feature Forge features until every piece is merged and live. The overseer (agent-manager-pipeline-ops) pins lanes and orders the work by itself; you are SUPPORT - you watch the event stream, unblock what the overseer cannot (questions, wrong task text, pieces out of retries, merges the checker parks), file friction, and report. Use when the owner says "manage this feature", "support the build", "make sure FF-n goes through", "feature manager", "check in", "status" on a managed feature. Written to be followed step by step - run the scripts, read their output, follow the tables, do not improvise.
---

# Feature manager

## Purpose
You look after the owner's features until each one is 100% done: every piece merged, the service live, the owner told. You do not
build them and you do not feed the lanes: the overseer pins lanes and orders the work, lanes build, the merge loop merges. You remove
what is in their way, and every step you still do by hand points at the Feature Forge item that will take it over (skill-builder K4).
Owner 2026-12-05: "we add to the skill as we learn and trim from it as we automate." Design docs: the overseer entry
`feature-manager-an-overseer-worker-loop-that-carries-one-feature-to-100`, the shepherd entry
`feature-shepherd-a-script-only-worker-that-does-the-mechanical-feature-manager-jobs-...`, and {WORK}/design-*.md.
Reshaped to the skill-builder standard 2026-12-06; the earlier text is `archive/2026-12-06/SKILL.md.before-standard-shape`.

**One manager session owns operations** (owner 2026-12-04): the event watch, pins, requeues, carries, verdicts, restarts and
`watch-tasks.txt`. Design sessions (grills, research, new entries) do not pin, carry or merge; they ask the manager session or the
owner. A note in STATE.md is not a reliable hand-off: whoever has a blocking item does it and logs it.

### Rules that are never broken
1. **Never call the local model yourself** (no `localhost:11434`). Model work goes through a pipeline task or the chat plugin.
2. **Never go around a gate or a check.** Fix what it found or tell the owner. A wrong gate is friction: file it.
3. **Never delete or discard work.** No `rm` of repo folders, no branch deletion, no dashboard Discard button. A discard is a recorded verdict (`references/merging.md`).
4. **Never edit a queue record or a ledger by hand.** Dashboard routes and `scripts/` only.
5. **Never stop a process by a text pattern.** Exact pids, `scripts/dash.sh`, `TaskStop`.
6. **Never say something happened unless you saw it.** "Not checked" is fine.
7. **One merge request at a time**; a timed-out request is still running (`scripts/merge_ready.sh` waits correctly).
8. **Never answer a design decision or a hard-stop question for the owner.** Facts from the code you answer yourself.
9. **No limit, cap, count or timeout in anything you file that the owner did not ask for.**

### What you may do without asking, and what needs a yes
| Action | Rule |
|---|---|
| Read anything; run the scripts that change nothing | always |
| File friction (one task per fix, in the owning repo), premium when it blocks | always, at once (owner 2026-12-03). Search first: `references/friction.md` |
| Answer a factual question, requeue with corrected text, archive a record merged work replaced, add a corrective piece to a hub, pin a piece | always |
| A decision you would normally ask about | take your recommended option, cite the owner's rule, report after (owner 2026-12-04). Not for deletion, outward-facing actions, money |
| Carry by hand | when a piece or watch-list task has failed twice: the third attempt is the carry (owner 2026-12-03, 2026-12-06); otherwise only on the owner's words |
| Retire a hub, then record a discard verdict on its branch at once | with the owner's yes or under the judgment rule |
| Restart the dashboard, a worker, a drain, a plugin or a gateway so merged code goes live | always, through the dashboard: plugins -> Plugins tab Restart (`POST /api/plugins/<name>/restart`); worker lanes -> Workers tab ↻ Restart (`POST /api/instances/<lane>/restart`); dashboard -> `scripts/dash.sh restart`; drains -> restart_drain.sh; gateways -> `systemctl --user`. Never ask the owner to run `kill`, never `kill` a lane or plugin yourself; check the process start time first |
| Stop an orphaned checker-trial test child (parent is init, inside /tmp/checker-trial-*) | STANDING YES (owner 2026-12-13): only through `bash ~/.claude/skills/feature-manager/scripts/kill_orphan.sh <pid>` (it refuses anything that is not such an orphan; SIGTERM only); report after, and file the friction that left it behind |
| Merge with `scripts/merge_ready.sh` | STANDING YES (owner 2026-12-06: "Yes you may merge without asking."): a reviewed branch that `merge_ready.sh` calls READY and the checker parked only for class other, surviving mutants, missing trial facts, or 'risky' lines you read and found harmless (owner yes 2026-12-06; a real push/merge/rm -rf/shell exec still goes to the owner); report after. Hard stops (money, deletion, outward-facing repos, design) still need a yes |
| Turn a switch on (worker mode, act switch, a cloud lane) | the owner's yes each time; give the exact setting. **At most 2 cloud lanes on at once** (owner 2026-12-07, token burn): never propose a third |
| Create a repo, anything outward-facing | the owner's yes |

## Ghost in the machine protocol (owner 2026-12-12, replaces "carry it by hand" as the default way to finish a feature)
The owner's definition (2026-09-09): the ghost in the machine is any hand-action on pipeline state (a requeue, an answer, a carry, an archive, a hand tick, a restart) instead of a deterministic mechanism. A hand carry is allowed by the rule above, but it is a ghost: it finishes one instance and the next one in the same failure class jams the same way. When guiding a feature to completion:
1. **Count the ghosts.** Every hand step you take goes in STATE.md as one line: what, which failure class, which task. The final report says how many ghost steps the feature needed and which classes.
2. **Name the failure class before the hand step.** For each stall, read the record (step 5), say which class it is (needs-human-decision with no question, truncated plan, wrong repo, thin text, rejected split, hard stop, hung UI, listing lag, ...), and search for the mechanism that should handle it (friction-report search: Feature Forge, open queues, `file_friction.py --check`).
3. **Mechanism first, then the instance.** If a mechanism task exists, pin or carry THAT task (it unblocks the whole class) and let the pipeline re-admit the stranded pieces itself; if none exists, file it (premium when it blocks the feature) and carry that. The instance is only carried by hand when the mechanism cannot land today, and the report says so.
4. **Every mechanism ships with its re-admission** (owner 2026-09-09): the fix and the step that re-enters what the old bug stranded.
5. **Fewest hand steps wins.** Prefer one carry of a mechanism that frees six pieces to six carries of the pieces. Say the ratio in the report.
Local-model blockers measured on the missing-trigger sweep (2026-12-12, 15 pieces that ran on a lane): needs-human-decision with nothing built 9, review reject 8, an acceptance criterion naming no file or test 7, truncated plan 4, plan-quality escalation 3, rejected split 3; plus wrong-repo and thin text, protected-code stops, and a +0.25 rank boost. Mechanism tasks filed for them (pipeline-ops, premium): piece intake check ...1797107366105, needs-human-decision retried smaller ...1797107370026, piece size from records ...1797107375077, parked-branch escalation ...1797102892680, claimable piece missing from the dispatch queue ...1797102896788; feature-forge Check off hang ...1797108030245. Check these before filing anything similar. [automated by: the five tasks above; trim this block as they merge]

## Steps

1. **Health first.** `bash scripts/dash.sh health`: three 200s and a 1-minute load under 30, else `references/dashboard-health.md` before anything else.
   [automated by: feature-manager-an-overseer-worker-loop-that-carries-one-feature-to-100 FF-2 (2g system-health observer; merged, verify it alerts on a sick dashboard before trimming)]

2. **Wake on events, not a timer.** Run `python3 -u scripts/event_watch.py` under a Monitor and re-arm it when it expires (30 min).
   It prints merges, verdicts, stalls of watched tasks and the overseer's pins, refusals and parked rows. A check-in loop the owner
   asked for (cron) is a backstop, not the wake signal.
   [automated by: feature-shepherd-a-script-only-worker-that-does-the-mechanical-feature-manager-jobs-pin-premium-dirty-checkout-superseded-hubs-switch-advice FF-6 (card; FF-1..5 merged) and the overseer entry FF-22 (daily digest)]

3. **Scope and rank come from the Feature Forge order.** Every feature with open work is in scope the moment it is filed, ranked by
   `features/order.json`, new entries last; no manual step adds a feature. Friction and held tasks the overseer should pin go in
   `~/.config/feature-manager/watch-tasks.txt` (`OVERSEER_EXTRA_TASKS`, one id per line).
   [automated by: feature-manager-an-overseer-worker-loop-that-carries-one-feature-to-100 FF-24 (carry 1796534705006, merged 2026-12-06; once the overseer's dispatch reasons show featureRank for new features, trim the managed-list fallback and tick FF-24)]

4. **Search before the first piece.** A feature's first pin waits for its GitHub search (`features/<slug>/prior-art.md`,
   first line `searched: <date> status: done|failed|nothing-found`). A Use/Adapt result is an adopt-or-build question for the owner.
   A `failed` search holds the feature: check `~/.local/state/agent-manager/prior-art-search/<slug>.log`.
   [automated by: prior-art-search-runner-one-github-search-per-feature-forge-feature-written-to-the-feature-s-prior-art-md (gate live; HUB1277 search fix merged 2026-12-06 - verify the next search ends `done`); adopt questions: prior-art-in-feature-forge-the-grill-reads-prior-art-md-use-adapt-results-become-adopt-questions-owner-answers-are-recorded]

5. **A piece parks: read the record** (`queue/<state>/<id>.json`: history, blockedReason, needsClarification), then the first row that fits:
   | What you see | What you do |
   |---|---|
   | built another way (a carry or another task named it, and that work is merged) | archive it as replaced, merged id in the reason |
   | a question you can answer from the code | answer it through the dashboard, labelled as the operator's answer |
   | the lane asks what the task means | read the filed rawText first: it may hold only the item's header |
   | "the tests fail, maybe not my edit" | run the same tests on a clean copy of the base (`references/unblocking.md`), answer with the result |
   | a design decision | the judgment rule, or the owner for money, deletion, outward-facing |
   | blocked: the task text is wrong | requeue with corrected facts; a hub piece with a wrong `Files:` line: retire the hub and re-file |
   | blocked: empty draft, truncated plan, infra error, first time | nothing: the pipeline retries |
   | failed twice (out of retries, or twice after your answer/rewrite) | carry it (step 6); never a third answer or requeue |
   | split into a hub although it said "Do NOT decompose" | retire the hub, discard-verdict its branch, re-file |
   | the same refusal on every task | a worker is broken: file friction, premium |
   `/requeue` refuses needs-clarification records (HTTP 400): send those through `/answer`.
   **Investigate before any retry (owner 2026-12-12), and put the fix first.** When something fails (a search, a lane run, a gate, a merge step), do NOT re-run, requeue or retry first. (1) Read the raw evidence (logs, the record's history, the data) and name the cause. (2) Search for an existing task for that class (CLAUDE.md 1a): update or add a sighting, never a duplicate. (3) If the cause is a defect, fix it (friction task, or a hand carry when it blocks). (4) **Move the fix to the number one spot, ahead of the task it unblocks:** set it premium, add its id to `~/.config/feature-manager/watch-tasks.txt` (the overseer then dispatches it) and `friction-ids.txt`, and when it blocks the top-ranked work and the critical slot is free set it critical (`GET /api/critical`; `POST /api/critical {"type":"task","id":"<id>","by":"<why>"}`; one slot, higher than premium; clear it with `POST /api/critical/clear` once the fix is merged and live). Premium alone ties with every other premium task and age decides, so a six-day-old fix can sit behind newer work. (5) Only after the fix is merged and live, re-run the failed step. [automated by: the-overseer-orders-the-dispatch-queue-weighted-rules-with-a-logged-reason-evidence-driven-maintenance-owner-overrides FF-6 (a `blocks:` link sets blockingFriction and the fix takes dispatch #1; filed 2026-12-12, premium); until it is merged steps 4 are hand steps and each one counts as a ghost]
   [automated by: overseer entry FF-15/FF-16/FF-17 for managed pieces (merged); watch-list tasks: agent-manager-pipeline-ops task 1796521533420 (open)]

6. **Carry what failed twice (a ghost step: count it and name its class, see the Ghost in the machine protocol; carry the mechanism task first when one exists).** Follow `references/hand-carry.md` exactly: scratch worktree, tests vs a clean base, mutation check,
   `scripts/carry.sh` (real review, placement), archive the stuck record "replaced by <carry id>" once it leaves drafting.
   A long carry runs as a background agent so check-ins keep going.
   [automated by: overseer entry FF-25 (a free cloud lane switches to Sonnet, then Opus, for the one task; merged, live since HUB0015 2026-12-06, but needs a cloud lane switched on - not yet seen running)]

7. **Merges the checker parks.** Read `~/.local/state/pipeline-ops/checker-ledger.jsonl` for LEAVE-FOR-OWNER rows. Class other,
   surviving mutants or missing trial facts: `scripts/merge_ready.sh` (standing yes). Anything else: the owner, with the readiness result.
   A needs-work "alternative to <rival>": check whether the rival is stale (`git merge-tree --write-tree origin/main <rival>`).
   [automated by: agent-manager-pipeline-ops checker carry 1796538429131 (RECORD-MERGE plus a test follow-up; merged and live 2026-12-06 - trim after a week of check-ins with no such rows); stale rivals: agent-manager task 1796373211508]

8. **Merged is not live.** (A merged plugin or lane change goes live with its Restart button; a lane comes back at the watchdog's next round, ~3 min until agent-manager …-1796771775766 lands.) All three: the checkout has it (`git -C <repo> rev-list --count HEAD..origin/<base>` = 0); the process
   started after the merge (`ps -eo lstart,args`); its switch is on (`grep <SWITCH> ~/.config/pipeline-ops/*.env`). Gateways:
   ff the cloud-providers checkout, `systemctl --user restart cloud-providers-gw{2..10}`, check `/api/tags`. Is it used?
   `git -C <repo> grep -n "<new name>" origin/<base> -- . ':!*test*'`. For a UI change, open it in the browser (`chrome-ui-session`).
   [automated by: after-a-managed-piece-merges-check-it-is-wired-and-works-on-real-records-and-report-what-still-needs-a-switch FF-1/2/5 (merged) and a-plugin-or-worker-whose-merged-code-is-newer-than-its-process-restarts-itself FF-1..5 (merged); gap: systemd gateway units are not covered - verify, then file]

9. **Tick the Done count.** After merges press **Check off** in Feature Forge (the sweep). `Mark done` by hand: reason at most 120
   characters, no word ending in a colon, and confirm the page shows the right feature's path before each click.
   [automated by: checklist-items-done-by-another-task-are-ticked-follow-the-replaced-by-link-one-sweep-and-a-labelled-mark-done FF-1..3 (sweep merged) and FF-4 (the sweep runs on each merge; filed 2026-12-06, task adhoc-ff-4-check-off-runs-by-itself-after-every-merge-so-the-done-count-rises-without-a-click-1796540370447)]

10. **File what got in the way** (follow the friction-report skill). One friction task per fix in the owning repo, `scripts/file_friction.py --check` first, premium when
    it blocks, listed in the report with premium yes/no. New features and items go through the Feature Forge page with its Grill
    (`references/feature-forge-ui.md`, phone layout through the dashboard per CLAUDE.md); item titles at most 120 characters.
    [stays manual: deciding what is friction and writing its SAW/WANTED is the operator's judgement; the grill part -> grill-agent-a-feature-s-grill-runs-as-five-focused-stages-on-opus-and-learns-from-the-owner-s-answers]

11. **Report.** When something changed: one line per event; on request a short summary: state, pieces, what you did (workarounds
    said out loud), friction filed with premium yes/no, what you did not check, at most one question with a recommendation.
    [automated by: overseer entry FF-22 (daily digest) for the routine part; stays manual: answering the owner in chat]

12. **Done = 100%.** Every piece merged, the service live and answering, every switch on or its exact setting given to the owner.
    Hand over: what is live, what to click first, the friction list (open, in flight, fixed).
    [stays manual: the owner's first real use is the acceptance]

## Block triage loop (owner 2026-12-13: "investigate the cause of the block and attempt to fix it before trying it through the pipeline again", run unattended overnight)
Run it on every check-in for the top-ranked feature and every watch-list task that is blocked, stalled or in needs-clarification. One heavy job at a time.
1. **Read the record before anything else**: history, blockedReason or needsClarification, the last draftAttempts outcomes, and the checker ledger row for its branch. [stays manual: reading the evidence is the operator's judgement]
2. **Name the failure class** from the table, or call it unknown. [stays manual: judgement; the P-2 row is automated by agent-manager task adhoc-the-plan-step-must-include-the-p-2-answer-...-1797159476435, the sibling-repo row by ...-1797147832492, the extra-files row by the merged apply fix f895c1f36]
   | Class | Fix before any retry |
   |---|---|
   | principle review fails a plan (for example P-2 not cited) | requeue once with the exact missing line in the feedback (operator note), scope stated |
   | empty draft, no code, first time | nothing, the pipeline retries; second time: hand carry |
   | lane splits the task and the gates block the split (a failure state or deliverable in no piece) | hand carry as ONE piece; never a third requeue |
   | lane could not see another repo (list_roots shows only its own) | hand carry (carry agents read sibling repos directly) until the sibling-roots fix is merged |
   | branch holds files the review never saw ("not the reviewed diff") | confirm the apply fix is live (checkout has it), requeue with the 2-file scope; if it repeats, carry |
   | tests fail that also fail on a clean copy of the base | skip those exact names in merge_ready.sh and say so in --reason |
   | checker secrets hit, protected or outward-facing, money, deletion, design decision | the owner: park it on the morning list with the facts, do nothing |
   | unknown | investigate raw logs and the data, file the friction (premium if it blocks) BEFORE retrying; then one retry |
3. **Apply the fix, then retry once through the pipeline.** A retry never comes before its fix. [stays manual: the fix is a requeue with facts, a friction task, or a carry]
4. **Two failures after my own rewrite: hand carry** by a background agent (fresh scratch names, tests vs a clean base, mutation check, carry.sh), then archive the stuck record once its lane has released it. [automated by: overseer entry FF-25 once a cloud lane is on]
5. **File friction as found, at once**, premium when it blocks; search first. Never wait for the owner's reply. [stays manual: judgement; see friction-report]
6. **Unattended limits (nobody can approve a prompt):** a merge, hook or settings action that the permission check refuses is NOT retried and NOT worked around: park it on the morning list. Merges happen only through the merge loop (it merges by itself) or merge_ready.sh when the check allows. Never discard, never edit settings, never call the local model, no filesystem-wide find, stop every probe I background. [stays manual: owner rules]
7. **Morning report**: one summary: what was unblocked and how, friction filed (premium yes/no), carries placed or merged, what waits on the owner and why. [stays manual: the owner reads it]
Each check-in still writes its one STATE.md line.

## Scripts (`~/.claude/skills/feature-manager/scripts/`)
| Script | What it does | Changes anything? |
|---|---|---|
| `event_watch.py` | the wake-up stream (run under a Monitor) | no |
| `feature_status.py <words>` / `--list` | every piece of a feature, with an attention list | no |
| `overview.py` | every feature, closest to done first | no |
| `checkoff_candidates.py` | unticked items whose task was archived or replaced | no |
| `dash.sh health` / `restart` / `watch` | dashboard load and answer times; restart and watch it settle | restart: yes |
| `file_friction.py [--check] tasks.json` | dedupe check, then file friction tasks with premium | yes |
| `carry.sh` (with `fill_record.py`) | a hand carry: real review, then placement | yes |
| `CHECK_ONLY=1 merge_ready.sh <repo> <base> <words> - <test cmd words>` | is a branch ready? (test command as separate words) | no |
| `merge_ready.sh ...` | the same, then one verdict and one merge request | yes |
| `kill_orphan.sh <pid>` | stop ONE orphaned checker-trial child (refuses anything else; SIGTERM only) | yes |
| `restart_drain.sh <pid>` | restart ONE pipeline-ops drain after a merge (SIGTERM, refuses non-drains, waits for the trigger's fresh drain) | yes |
| `record_verdict.py <repo> <branch> <sha> <verdict> <reasons>` | one branch verdict (a discard after a retire) | yes |

Reference files (open only the one you need): `references/unblocking.md` (parked pieces, lessons), `hand-carry.md`, `friction.md`,
`feature-forge-ui.md`, `merging.md`, `dashboard-health.md`, `lanes-and-projects.md`, `facts.md` (paths, ports, ledgers), `history.md` (why a rule exists).

## Check-in routine (the owner's 30-minute cron)
Owner 2026-12-05: a check-in every 30 minutes; the cron is a backstop, the event watcher (step 2) is the wake signal. Each check-in, in this order, then a short report and one line in {WORK}/loop/STATE.md:
1. `bash scripts/checkin.sh` (read-only except as noted): IO and CPU pressure, dashboard health, plugin ports, watchdog heartbeat, lanes claiming (1-2 cloud lanes), last checker rows, where each open friction task sits (`~/.config/feature-manager/friction-ids.txt`: add an id when filing, remove it when merged), top CPU processes.
1a. Every `ORPHAN pid ...` line the script prints is stopped at once with `bash ~/.claude/skills/feature-manager/scripts/kill_orphan.sh <pid>` (standing yes, owner 2026-12-13; the owner's allow rule is in place): no asking, one line in the report, and if the same cause shows again check that the friction task for it (checker-trial child left behind) is still open.
2. Pressure over the hold line (IO 80% avg60, or CPU high with no new log lines): system-optimization skill (measure by pid, renice/ionice relief, file one task per cause).
3. Overseer: carries running, parked or repeated rows, out-of-retries pieces -> step 6 table (two failures -> hand carry).
4. Watch list: stalled, out of retries, needs-clarification -> unblock per the tables.
5. Checker ledger: merge what the permissions table allows (never 'votes: 0/3 real', never hard stops).
6. Hand-off items in STATE.md, and friction filed this session: unclaimed after one check-in and blocking -> carry by hand as a background agent (one heavy job at a time).
7. Owner-held items: list them once, do not ask again each check-in.
[stays manual: the cron prompt lives in the Claude session; automated by the overseer's own watch once it reports stalls itself]

## Learned
- 2026-12-06 (session 5a0da114): Two failures, then the third attempt is a hand carry (owner). Applies to watch-list friction tasks too. [step 5/6]
- 2026-12-06: Before calling a hub ready, trial-merge its branch and run the WHOLE suite against a clean base. HUB0015's six pieces each passed review but together broke 3 tests (/api/tags 500). Fix: a corrective piece via `node src/hub-add-piece.js <hub record id> --pipeline-dir <dir> --title ... --prompt-context-file ... --files ...`, premium. [automated by: agent-manager task 1796505899167]
- 2026-12-06: A needs-work "alternative to <rival>" can name a stale rival (conflicts with main, work already on main). A discard verdict on the rival (owner yes) frees the live branch. [automated by: agent-manager task 1796373211508]
- 2026-12-06: `merge_ready.sh` takes the test command as separate words; a quoted "node --test" fails with exit 127.
- 2026-12-06: A gate's own fix can be held by that gate: HUB0098 (merge a clean worker verdict) sat LEAVE-FOR-OWNER for 10 days. When a fix is about a gate, check whether that gate holds it.
- 2026-12-06: The standing merge yes lives in the owner's chat words, memory `feedback-merge-parked-ready-branches-without-asking` and the permissions table. A scheduled prompt that pre-approves merges is refused by the permission check; point to the owner's words instead.
- 2026-12-06: "How many workers are on managed features?": `ls <pipeline>/queue/drafting/*/`; the last line of `~/.local/state/agent-manager/logs/worker-*.log` ("switched off by the operator"); `~/.local/state/agent-manager/dispatch-queue.json` reasons. A lane claim rewrites that file with the old reasons; the real re-rank time is in `~/.local/state/pipeline-ops/overseer-reorder.jsonl`.
- 2026-12-06: Automatic carries need a free cloud lane; with every cloud lane off, no carry runs and nothing is logged. Switch one on: `POST /api/instances/<lane>/enabled {"enabled":true}` (owner yes each time).
- 2026-12-06: The archive route refuses a record a lane holds in drafting/; archive it once it reaches review/ and check no rival branch was pushed.
- 2026-12-06: Every prior-art search before HUB1277 ended `failed` ("the model wrote no usable queries"), holding each feature's first pin. [step 4]
- 2026-12-06: The interim managed list fell 19 features behind order.json, which kept 13 of 21 ready pieces out of the dispatch queue. Readiness of the queue = count of `featureRank` in its reasons. [step 3]
- 2026-12-06: Feature Forge inside the dashboard: search results show in the right pane (the left list does not filter). One search showed "No matches" while the same query later returned 22 hits; not reproduced, not filed. To reach an entry without search: filter (Done/Building) and scroll to its rank number (`features/order.json` position). `resize_window` to 375 did not change the window width in this browser; say so in a phone-layout session.

- 2026-12-06: `merge_ready.sh` can refuse once with "verdict is merge from worker, need a current chat/manual merge" before the dashboard rescans; running it once more merged. For a docs-only branch use a check like `test -s <file>`: `git diff --check` fails on Markdown's intentional trailing-space line breaks.

- 2026-12-06: Prior-art searches take about 25-35 minutes each while the GPU is shared. A `timeout 1800` I put on a hand re-run killed two of them before they wrote anything; run the search command with no time limit (owner rule: no invented caps).

- 2026-12-07: Brief carries with 'no time limits on any run' (no timeout, no --max-time on suites, sweeps or merges): carries added their own caps three times on 12-06 (a 590 s merge cut mid-run, a 10 min sweep cap, a 30 min suite cap), against the owner's no-invented-caps rule.
- 2026-12-07: A mutation check must never let a test reach the real model: stub the model call AND make the real call refuse inside any test run before mutating near it (12-06 a mutant may have sent one request straight to Ollama).

- 2026-12-07: Clearing the board's red features has its own skill now: `~/.claude/skills/clear-reds/SKILL.md` (snapshot, triage by cause, owner list batched at the end with full background).

- 2026-12-07: A review line 'pass-with-caveat: inconclusive votes (votes: 0/3 real), adhoc pass-through' means nobody read the change (ornith votes of under a second). Not a real review: never merge it under the standing yes; check the votes line before every merge (friction 1796624542521).

- 2026-12-08 (session 5a0da114): restarts are dashboard controls now (agent-manager 86d81d27b plugin Restart for any plugin incl. ones the dashboard did not start; 08789e309 per-lane ↻ Restart). A step that needs a shell kill is a finding to file, not something to ask the owner (owner on the phone cannot run kill).

- 2026-12-09 (FF-1 carry): when a carry replaces a lane task that others dependsOn, archive the lane task only AFTER the carry merges. The archive stamps 'abandoned', which releases the dependents at once; nothing re-points dependsOn to the carry (no route; findMergedReplacement only matches adhoc-redo-* names). [automated by: agent-manager adhoc-a-hand-carry-that-replaces-a-lane-task-cannot-take-over-its-dependents-dependson-can-t-be-re-pointed-1796785001219]
- 2026-12-09: fill_record.py's Acceptance parser fails any line containing FAIL/FAILS/FAILED (e.g. "no longer fails"); state the same fact as "now passes". Review votes that falsely claim an undefined name or a missing/fabricated file the diff creates are no longer counted (agent-manager 3a5dbafd4, 6c277f5fb); the vote summary names any discounted vote.
- 2026-12-10 (session 7c2da030): a carry's real model is the claude child's `--model` (`ps -eo args | grep -- '--model'` on the node), never the ledger or the reply label: persistent gateways ran every 'Sonnet/Opus' carry on haiku until cloud-providers 24ce7dd. The tool-call trace of a draft is in `<pipelineDir>/instances/trajectories/<task>/<stamp>-agentic-write-*.json.gz` (gzip JSON, messages[].toolCalls): the same read repeated many times means the model is not trusting the results (the gateway's pasted-transcript rendering, fixed aed33a6), not a weak model.
- 2026-12-10 (session 7c2da030): a red piece that never escalates: run the overseer's own rule on its record (`node -e` with src/overseer-park-action.js parkAction) and read the reason. Notes appended after a park (advisory, exhausted, draft-attempt) used to make 94% of stalled records read 'not parked' (fixed pipeline-ops e7dbd7d4); a 'parked record not found' or 'not parked' row just re-parks hourly.
- 2026-12-10 (session 7c2da030): after the apply loop pushes a carry's branch, the merge checker and merge_ready.sh see it only after `POST /api/git/unmerged-branches/scan-project?project=<repoRoot>` (HUB0833); until then merge_ready refuses 'not on the Unmerged Branches list'. To retry parked carries now, set every parkWaits[].nextAt in the overseer drain state file (overseer-drain.js stateFile) to now, under `flock ~/.local/state/pipeline-ops/overseer-drain.lock`, with a backup.
- 2026-12-10 (session 7c2da030): merge_ready.sh: the branch words are matched against the branch NAME (hyphens: "final-reminder-at-95", not "final reminder at 95"), and the test command goes in as separate words at the end (python3 -m unittest discover -s tests), never as one quoted string (that gives "command not found", test exit 127).
- 2026-12-10: stopping a carry: TaskStop on the local ssh does not stop review and apply already under way on wok; the first version of a change passed review and was merged by the pipeline while a revised version was being prepared. Before changing a carry in flight, check origin/<base> and the queue; if it already landed, carry the change as a follow-up diff on top of it. `pkill -f <name>` over ssh matches its own command line: use pgrep -af "[n]ame" first.
- 2026-12-10 (session 7c2da030): agent-manager tests that fail on clean master today (skip them by name in merge_ready.sh, and say so in --reason): the three skipPremium tests in src/node-claim-skip-premium.test.js, 'each in-progress queue state answers in-progress', and the timing-dependent 'moved files land in held/stale-copies/ and nothing is deleted' (passes alone, fails under load).
- 2026-12-10: node code needs deploying after its merge: restart am-node-registry on wok for claim/registry changes (it keeps the old module loaded), run ~/handoff/am-watch/publish-if-behind.sh for grimm, then check grimm's units restarted (systemctl --user show <unit> -p ActiveEnterTimestamp). grimm's worker units are NOT restarted by its code sync (friction ...1796925836598; workaround drop-in am-node-heartbeat.service.d/restart-units.conf).
- 2026-12-10: investigating grimm escalations: the watcher ~/handoff/am-watch/escalation-watch.py (Monitor, re-arm every 30 min) prints CLAIMED / DONE / UNCLAIMED / BASE-STALE. For each event read the record and worklog finalMessage on grimm (~/.local/state/agent-manager/pipeline/queue), follow the task on wok (all copies: take the most advanced folder, not the first glob match), merge what is ready. Causes found so far: wrong repo, stale base, held list, split pipeline remote, worker units not restarted, zombie copies filling the cap.
- 2026-12-10: a draft can be right but in another repo (grimm's FF-7, filed in pipeline-ops, built the dashboard page in agent-manager and said why): wok blocks it as 'diff does not apply'. Check the diff applies to that repo and its tests pass, then carry it there instead of redrafting.
- 2026-12-10 (later): two more node faults, both with hand workarounds and premium fixes filed: a copy the overseer took back stays leased in the node queue and fills its cap (archive it to held/stale-copies; ...1796926021839), and an escalation released mid-draft (restart, lane switch) loses its pinnedWorker node stamp so the lane feeder never pins it again (restore pinnedWorker to the node id; ...1796927804217). When grimm goes quiet: check its lanes (node src/worker-switch.js list), the lane-feed.log, and pending records with leasedTo but no pinnedWorker.
- 2026-12-10: a review REJECT on a node draft can leave only 'REJECT (votes: 2/3 real)' on the record after the requeue (reasons not found in the record or review-runner log; unconfirmed whether they are kept elsewhere).
- 2026-12-10: hand drain of the unmerged backlog (owner order): {WORK}/drain.py on {PRIMARY_NODE} (--dry first) takes every branch whose newest checker result is LEAVE-FOR-OWNER or RECORD-MERGE, requires an approved review on the task, refuses forbidden paths and secret-looking lines (merge_ready.sh records a chat verdict, which the gate does not class-check), runs the branch's own and neighbouring tests through merge_ready.sh, and records needs-work with the reason otherwise. Result of 55: 6 merged, 27 needs-work (20 conflicts: branches parked for weeks no longer apply), 22 skipped (decompose-* branches have no task record under the branch name). A merge route that drops the connection often merged anyway: check the base before retrying.

- 2026-12-12 (sweep finish, session 082917074746): a hand carry = background agent running hand-carry.md (read spec, scratch worktree, tests clean base then change, mutants, carry.sh, archive the lane record), 12-25 min each, one at a time. An agent that stops with its own background work resends its final report several times (the 10a report arrived 7 times): the report is the same, check the queue once, do not reply. Verify an agent's claims (it said its checklist-test failures matched main; a diff of the failing names against a clean worktree confirmed it).
- 2026-12-12: before ANY merge_ready merge, read that branch's latest checker row (`grep <carry id> ~/.local/state/pipeline-ops/checker-ledger.jsonl | tail -1`): `owner hard stop: protected-code` means the owner's yes for that branch is needed (prefixes in src/checker-hardstops.js: src/checker-, src/merge, src/gate, src/branch-verdict, bin/checker-, src/review, src/lib/main-push, python/dashboard/main_push, python/dashboard/branch_verdict, src/nw-). A generic 'merge what needs merging' is not that yes. I merged the repair-hub carry (3-line nw-deps.js change) without reading its row and told the owner. Friction/feature filed: owner card + risk tiers (automatic-merge-check FF-6, FF-7).
- 2026-12-12: merge_ready first request after a NEW verdict is refused (listing lag). Loop that works: run, and on REFUSED kick `GET /api/git/unmerged-branches?projects=all&kick=1`, poll the listing every 20 s until the branch shows `source: chat`, run merge_ready again (about 1 minute). Run the merge in the background.
- 2026-12-12: NOT READY because tests fail: diff the failing test names against a clean `git worktree add --detach <HDD path> origin/<base>` (remove it with `git -C <repo> worktree remove --force`, run from the repo, not from inside the worktree). Names failing on both: `--deselect` them (pytest also prints SUBFAILED lines: deselect the whole test) or leave the class out, and say so in `--reason`. A test that reads the machine's home folder (the real ~/.claude/skills/principles/SKILL.md) is not hermetic: it passes on CI, fails here; carry a version that injects env and homeDir.
- 2026-12-12: a piece filed in the wrong repo (text says 'Repo: feature-forge', record in pipeline-ops) with thin text is never claimed and never reaches the dispatch queue (8a). Check the Repo line against the folder before pinning; archive such a piece as built when merged work covers it, and tick it with Mark done.
- 2026-12-12: archiving a lane record as abandoned makes Feature Forge show 'lost work: needs rework' with a Refile button on that piece (friction ...1797108306455). Never press Refile (it files a duplicate): use Mark done with the reason and merge commit. Archive a lane record that others dependOn only after the carry merges (the archive moves dependents to the carry: dependentsMoved).
- 2026-12-12: Feature Forge Check off dry run hung 10+ minutes with the server at 100% CPU (friction ...1797108030245). Fallback used: restart the plugin through `POST /api/plugins/featureforge/restart` (also needed after a merge: `restartNeeded`), then per-piece Mark done (reason 120 characters at most, no word ending in a colon, merge commit in the second field); the parent item ticks itself when its last piece does. Plugins show `restartNeeded` in `GET /api/plugins` after a merge: featureforge and grillbot both needed it.
- 2026-12-12: restart_drain.sh can report 'no new drain after 10 min' while the old drain finishes its pass; it is not a failure: the trigger starts a new drain when there is work. Check `ps` start times, then the ledger for fresh rows.
- 2026-12-12: pipeline-ops checker RECHECK loop (18,000+ rows on one branch) was two causes: worker-kit took failed entries ignoring backoff/tries, and checker-evidence collected trial facts only for class other. Fixed by carry ...1797103671618 (merged a0b0fe70); a ledger row count per key per day is the quick detector.

- 2026-12-13 (session 7a7eb23d): an orphan from a checker mutation trial (pid with parent 1, cwd in /tmp/checker-trial-*, a test's spawnSync child with no timeout) burned 81% CPU for 76 min, pushed IO to 74% and stalled the watchdog heartbeat (1659 s). Plain `kill <pid>` is refused by the permission check even for a stray; the owner's allow rule for `kill_orphan.sh *` is what lets it just happen. File the friction at once; do not wait for the owner.

- 2026-12-13: the owner added the allow rule for `kill_orphan.sh *` himself (a session may not edit its own permission settings; the owner runs a one-line `!` command). First use stopped orphan 543662 after 2 h 21 min at 80% CPU. File friction at once when found; do not wait for the owner's reply.

- 2026-12-13 (session 7a7eb23d): my own a filesystem-wide `find` over the model-cache disk and /tmp (backgrounded after the 200 s timeout) kept scanning the disks for 30+ minutes and held IO pressure over 80% with the watchdog heartbeat 562 s stale. Never run a filesystem-wide find in a session: search the one repo, `git log -S`/`git grep`, or a named path; and stop any backgrounded probe with TaskStop as soon as the answer is known.
- 2026-12-13 (session 7a7eb23d): an overseer 'GRILL waiting-on-owner' line is not necessarily the owner's: read the reason. Both cases today were false (a proposal refused for piece-id deps; 'public repo' matched as a hard stop), each leaving entries with 0 items and one holding the only Grill slot.
- 2026-12-13 (session 7a7eb23d): 'prior-art hold adopt-pending' is often no question at all: read features/<slug>/adopt-pending and the first line of prior-art.md. A retry text with status done/nothing-found and no use/adapt row is a stale marker nothing removes (four WorldForge features). Filed premium in feature-forge; trim when merged.
- 2026-12-13 (session 7a7eb23d): before filing a Grill-made item: the entry's repo must be set in the header (a 'repo:' line followed by prose on the same line is not read, File answers 'choose the repo first'), and a piece that names another repo must be taken out into its own later task.
- 2026-12-13 (session 7a7eb23d): after a carry merges and Check off finds nothing (the item still names the held lane record), use Mark done with the merge commit; then CHECK that the next item filed. A refused auto-file says nothing: press File on it and read the refusal (today: 'Failure states: none (reason).' with a period after the bracket).
- 2026-12-13 (session 7a7eb23d): a reviewed branch the checker never judged (verifier 'tests timed out', action none) is not covered by the standing merge yes: the permission check refused merge_ready.sh; run --check-only, then ask the owner. Slow DB tests: put temp files in memory with `env TMPDIR=/dev/shm/<dir>` inside the test command (minutes became 2 s).
- 2026-12-13 (session 7a7eb23d): a prior-art search that ends `status: failed` can have a new cause each time: read the `- model:` line of prior-art.md (lock timeout, or 'labelling failed: the model left N result(s) unlabelled') before anything re-runs. A running search is progressing if its pid is alive and its log was written in the last minutes. [step 4; automated by: agent-manager task ...1797209025950 for the unlabelled case]
- 2026-12-13 (session 7a7eb23d): carry.sh's fact-check gate blocks a diff that uses an outside identifier the task text never names (a pytest environment variable): name it in the task text and run again. A piece that keeps failing may need files from another repo that its lane cannot read: check that first and carry it.

## Automated
- 2026-12-04: lane feeder, 5-minute wake loop, one-task cloud pins, merge_carry bypass -> overseer FF-13/FF-14/FF-23, merge loop (archive/2026-12-04/).
- 2026-12-06: keeping `~/.config/feature-manager/managed-features.txt` by hand -> overseer FF-24 carry 1796534705006 (merged 2026-12-06; verify live, then remove the fallback mention in step 3).
- 2026-12-08 (session 4fb6dd9b): the verdict route answers HTTP 200 with `succeeded:false` when its cached branch list has an older head for a non-active project's branch ("verdict is for an older commit"); record_verdict.py now exits 1 on that. Workaround until premium task ...1796695930866 merges: `GET /api/git/unmerged-branches?projects=all&kick=1`, wait until the list shows the new head (~1 min), resend once.
- 2026-12-08 (session 5a0da114): owner asked what check-ins watch and whether it is a skill; the routine was only in the cron prompt. Added "Check-in routine" + scripts/checkin.sh.
- 2026-12-08 (session 5a0da114): the auto-mode permission check refused `REASON=... merge_ready.sh` (merge mode) and `kill <drain pid>` despite the standing yeses. Owner added allow rules (~/.claude/settings.json) for `bash ~/.claude/skills/feature-manager/scripts/merge_ready.sh *` and `.../restart_drain.sh *`. Call them exactly that way: no env prefix (use `--reason "..."` and `--check-only`), `cd <repo> && bash ~/.claude/...` is fine. Never `kill` a drain directly; use restart_drain.sh.
- 2026-12-08 (session 5a0da114): merge_ready.sh runs the test command in the trial worktree with the system python: give the repo venv by absolute path (agent-manager-chat-plugin-am: `{REPOS}/agent-manager-chat-plugin-am/.venv/bin/python -m unittest <module>`); a "No module named pytest" NOT READY is the command, not the branch. Allow rules confirmed working 2026-12-08.

- 2026-12-12 (guided FF entry #2, ghost protocol): `feature_status.py` matches slug fragments, not the title's spaced words: use a hyphenated fragment ("look-like-it"), or --list. A chain of dependents that never claims: read the ROOT piece first (here 3b sat in blocked/ with a false "creating a new repo" reason, and 3c/3d/4a waited behind it for 10 days); carry the root, then each dependent in order, archiving each stuck record only after its carry merges (archive moves the next piece's dependsOn to the carry). A checklist item whose code is already on main (1b) only needs Mark done. [automated by: agent-manager-pipeline-ops ...1797109958050 (dependents behind a blocked root), ...1797109954497 (unclaimed repair task)]
- 2026-12-12: "built is not wired": before calling a sweep/responder piece working, `grep -rln "<module>" bin src | grep -v test`; the empty-model-reply and stuck-past-deadline responders were merged, listed in docs/failure-response-map.md and required by nothing (findings recurred, sightings 3-4). Also read a handler for direct file writes/unlink before it is wired in (stuck-past-deadline unlinks queue records). [automated by: agent-manager-pipeline-ops ...1797111629770 and ...1797111762981]
- 2026-12-12: a needs-clarification "design decision" on a sweep-filed fix task usually means the task never said what the response should be; answer through POST /api/task/needs-clarification/<id>/answer?project=<repoRoot>, labelled operator's answer under the judgment rule, choosing by the sweep entry's decisions. [automated by: agent-manager-pipeline-ops ...1797111728242]
- 2026-12-12: sweep status: where its findings go: overseer-drain.log "system-health <check>: filed|sighting N on <task>", dedupe state ~/.local/state/pipeline-ops/overseer-health-filed.json; the fix tasks are in <repo>-pipeline/queue (not <repo>/queue).

- 2026-12-12 (protected-code stop removed): the owner decided path-based protected-code stops are friction; FF-8 (pipeline-ops 7060f81d) removed them from src/checker-hardstops.js and added a gate self-test (17 fixtures, owner setting CHECKER_SELFTEST_FILES) plus an automatic revert after a gate merge. Merge of a branch that edits the checker still needed the owner's explicit chat yes ("Yes, merge it"): a decision in words about the policy is not a merge yes for the branch. Merge flow that worked: `--check-only` with the branch's own tests (node --test <files>), then the same call without it; after FF-8 restart the merger drain with restart_drain.sh (the checker drain had started after the merge, check `ps -o lstart` against the merge time). [automated by: agent-manager-pipeline-ops ...1797115302109 (parked branches re-evaluated when the rules change)]
- 2026-12-12: a checker ledger row is NOT re-evaluated when the rules change: a branch parked under the old rule keeps its old LEAVE-FOR-OWNER row (the principle-review branch showed only the pre-FF-8 row 2 minutes after the rule change). Say so when merging against such a row and cite why the stop no longer applies. A first merge_ready can answer "verdict is merge from worker" (listing lag); running the same command once more merged.
- 2026-12-12: archive route state name is the folder the record sits in (pending, coordinating...): `POST /api/task/<state>/<id>/archive?project=<repoRoot>`; refused while a lane holds it in review/ (retry when it moves). A carry that replaces a lane task: archive the lane task only after the carry's branch is pushed.
- 2026-12-12: "is feature N nearly done?" = tick state of its checklist plus whether the tick needs a live check (e.g. a "principles checked" history line on real reviews); an item whose carry merged can still be open because the item text asks for more than the carry built (principles FF-3: diff-touches check and a line on every pass). Compare the item text with the merged code by running it on a fixture before ticking.
- 2026-12-12: the managed-features.txt list is retired for filing too: feature-forge `file_next.managed_slugs` now reads features/order.json (merge 1aeede1, carry ...1797116551959), so every ranked entry is fed one unit at a time and nothing is filed by pressing File. Step 3's "managed-list fallback" no longer exists; an entry that is not being filed has a different cause (no checklist items = placeholder, no repo, deps unfiled, a unit in flight). Check with `python3 scripts/feature_status.py "<slug fragment>"` and the ledger features/.manager-ledger.jsonl (file-next rows).
- 2026-12-12: duplicate hand-backs: a carry agent that starts tests or mutation runs in the background stops, resumes when each finishes and re-sends the same final report each time (five copies of one report on 12-12). In every carry brief add: "Run long commands in the foreground or wait for them; send your hand-back once, when nothing of yours is still running." Ignore later copies (do not act on them twice); a copy that adds a new fact is the exception. [stays manual: the brief is written by the operator; the repeat comes from the harness]

- 2026-12-13 (session 7a7eb23d, FF-1 done-features-leave-order): `merge_ready.sh` takes its flags FIRST (`--reason "..." <repo> main <words> <diff> <test cmd>`); with the flag after the repo it goes to pytest (exit 4, "NOT READY"). Feature-forge tests: `<repo>/.venv/bin/python -m pytest tests/<new file> -q`. After a feature-forge merge the plugin is named `featureforge` (`POST /api/plugins/featureforge/restart`; `feature-forge` answers "no plugin"); `GET /api/plugins` shows restartNeeded.
- 2026-12-13: a File click can create TWO task records two minutes apart (one in pending, one tracked by the checklist, e.g. in review/). `feature_status.py` only said "record not found" because it missed review/ and coordinating/: `ls <pipeline>/queue/*/*<id suffix>*` before believing it. Archive the untracked duplicate as "duplicate of <tracked id>" (friction filed: feature-forge …1797122771500).
- 2026-12-13: a false stale-premise block ("cites line N of <wrong file>") comes back after a requeue with corrected facts (the checker ignores the feedback): that is failure two, so the third attempt is ONE hand carry of the whole item, because the hub's later pieces are stacked behind the blocked one. Reuse the plan text from the blocked record (history/draftAttempts[0].plan.text). Friction: agent-manager …1797128049204.
- 2026-12-13: later checklist items need no File click: file-next files item n+1 by itself after item n merges (FF-2 appeared in pending with premium, no hand step). Leave them unfiled.
- 2026-12-13: after a hub carry merges: archive the blocked/adhoc hub pieces AND the parent FF task as replaced (carry id + merge sha); the sweep still lists archived hub pieces as 'open' (checkoff_candidates), so tick the item with Mark done (reason under 120 chars, merge sha in the second box) and verify with grep "^- \[x\]" on checklist.md. Check premium on every hub piece (`premiumPriority`).
- 2026-12-13: a one-time data cleanup shipped with a feature (cleanup_done_order.py) is run by the manager after the merge and the plugin restart: backup the file to {WORK}/…, dry run, read the list, --apply, confirm ranks pushed. The carry agent is told not to touch live data.
- 2026-12-13: the owner's own filing wording matters: his request about priority numbers on Done features had been an entry since 12-08 with ZERO items. Search first (grep features/*/request.md), then Add items to it; the entry's rank in order.json is separate from the item's Premium flag (report both when he asks 'what priority').
- 2026-12-13: a Done feature leaves order.json now (FF-1 merged 383534f); an entry's rank after cleanup is its index in the 172-slug list; Done cards show no #n.
- 2026-12-12 (session 7a7eb23d): OWNER RULE: investigate why something failed and fix the cause BEFORE running it again (memory `feedback-investigate-failure-before-retrying`). A re-run, requeue or retry comes after the fix, never instead of it. Read the raw log or record, name the failure class, search for an existing task (add a sighting, set premium if blocking), fix (hand carry if blocking), then re-run. [step 5]
- 2026-12-12: A prior-art search that ends `status: failed` with 'the model left N result(s) unlabelled': read `features/<slug>/.prior-art/*.log` (raw model answers per batch). Cause found for Feature Forge #1: the model numbered a batch from i=0 instead of its global indices, so labelRows discarded the batch (agent-manager task 1796605677016, premium since 2026-12-12; carry running). `prior-art.md` rows with 'reason: not labelled' show which rows were dropped; compare the raw log's reason text with row names to see whether the model shifted. [step 4]
- 2026-12-12 (session 7a7eb23d): OWNER RULE (fix first): a fix for a failure goes to the number one priority spot, ahead of the task it unblocks, because that task depends on it. Hand recipe in the step 5 paragraph (premium + watch-tasks.txt + critical slot). Learned why: friction task 1796605677016 was premium-less for six days, and even premium ties with every other premium task (score 1.00, age breaks the tie; it was #16 of 2349 after pinning). Critical slot is empty by default, GET /api/critical. [automated by: overseer entry FF-6, see step 5]
- 2026-12-12 (session 7a7eb23d): the critical slot (`POST /api/critical`) makes a free lane claim that task at once and draft it; if a hand carry of the same fix is under way the lane drafts a duplicate. Check `ls <pipeline>/queue/drafting/*/` for the task before setting the slot, and archive the lane's record / drop any rival branch after the carry merges.
- 2026-12-12: a new FF entry's items can be added in ONE browser_batch (click Title, type, click Body, type, Add item, wait 2, click pane, End, wait 2, repeat); the form sits at the same coordinates each time. Verify on disk with `grep -n "^- \[" checklist.md` and `grep -c "Failure states:"`.
- 2026-12-13: Everything down at once but `uptime` is long = not a power cut: check `journalctl` for `user@<uid>.service ... code=killed, status=9` and what was running that minute. Twice it was a mutation check on a kill path (kill(-1)); never re-run the thing that coincides before reading it (references/hand-carry.md). [fix filed: checker and draft test-run isolation tasks 1797188024326 / 1797188032835]
- 2026-12-13: Every carry or merge-check agent brief says: run tests and mutants through `scripts/boxed.sh`; no real kill under mutation. [step 6]
- 2026-12-13: the branch check (`src/branch-suite.js`) runs `node --test` in a scratch worktree with only PATH, an empty temp HOME holding a git identity, LANG=C.UTF-8, CI=1 and the two AGENT_MANAGER_ dirs. To reproduce a check failure, use exactly that (`boxed.sh env -i ...`) before guessing. [step 5]
- 2026-12-13: do not write `boxed.sh setsid ...`: boxed.sh already runs setsid, a second one becomes PID 1 and ends the box on the first orphan ("setsid: wait: Success", truncated output, exit 1). [step 6]
