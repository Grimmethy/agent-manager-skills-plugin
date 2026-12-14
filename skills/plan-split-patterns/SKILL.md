---
name: plan-split-patterns
description: Find why tasks get decomposed into a hub in the middle of a build, find the patterns that predict it, and move the split into the plan phase. Use when the owner says "why did this split into a hub", "reduce hub decompositions", "improve the plan phase", "split tasks smaller up front". For why first builds FAIL use first-pass-success.
parents: [Developer]
---

# Plan split patterns

## Purpose
Owner, 2026-12-13: "investigate tasks that result in split into a hub ... identify patterns that we can use to split the tasks generated into smaller parts in the initial plan so that we reduce the number of hub decompositions mid build. The goal is to improve the plan phase overall."

## Steps
1. Find every split: task records that became hubs, however they were split. Queue is `{AM_REPO}/queue/<stage>/*.json`; read `coordinating`, `done`, `blocked`, `needs-clarification`, `pending`, `adhoc` only. Never glob all of `queue/` (worklogs and node-packages make it run over 5 minutes). [stays manual: no split report exists yet - file it after the first analysis]
2. Count every hub, planned or mid-build (owner grill 2026-12-13), and record which it was and what split it (`agent-manager-pipeline-ops` `src/hub-splits.js` does this). Done by yield-loop-find-why-tasks-fail-on-the-first-build-fix-the-source-check-it-worked FF-5 (since 2026-12-14); the hub rows are in the pipeline-ops state folder, `hub-splits.txt`. [stays manual: reading them is judgement]
3. For each split, take the features known at PLAN time (files named and their line counts, plan steps, acceptance criteria, source job type, repos touched, drafting model) and compare with tasks of the same source that did not split, using the existing hubs as the data source. Report rate per feature with task ids. [stays manual: analysis]
4. For each pattern that predicts a split, search Feature Forge and open queues for an existing request (CLAUDE.md 1a), then file one fix at the plan stage (friction-report skill). No caps or throttles: the aim is that no hub is needed. A request too big for one pass is cut into a chain of separate tasks before it becomes a task, each merged before the next; stalled hubs are converted, nothing is discarded without a yes. [stays manual: judgement]
4a. For each split that was built, measure what it cost and whether it delivered: run `scripts/hub_cost.py <queue dir> <HUBnnnn>`, then take the parent's acceptance criteria one by one and name the piece that makes each one work where a person sees it. A criterion no piece owns is a split defect, even when every piece passed review. [stays manual: analysis; the gap itself is filed, see Learned 2026-12-14]
5. Re-measure hubs per 100 built tasks, planned and mid-build shown separately, with the same query. [stays manual: run the scripts below; per-cause fixes are the yield-loop entry's part 2]

## Scripts
`export SPLIT_OUT=<scratch folder on the big disk>`, then in order `python3 <skill>/scripts/probe.py` (writes a large record cache), `analyze.py`, `tables.py` (writes `tables.txt`). The queue read is the Agent Manager checkout's (`AGENT_MANAGER_CORE_REPO_ROOT`, else `skill-config get AM_REPO`). `SPLIT_CUT=YYYY-MM-DD` sets where the recent columns start (default: 30 days ago).

`python3 <skill>/scripts/hub_cost.py <queue dir> <HUBnnnn>` (read-only, seconds): per piece, filed-to-approved, wait before first draft, drafts, blocks, requeues.

## Learned
- 2026-12-13: queue counts at the start: coordinating 493, done 4938, blocked 215, needs-clarification 780.
- 2026-12-13: `plan-step-split.js` already splits a task's own numbered plan steps, but only after an implement pass has given up.
- 2026-12-13: mid-build splits fell from 28% of built adhoc tasks (before 10-01) to 8% (since 12-04). Compare within a period, never across.
- 2026-12-13: strongest predictors: split proposed by the size check then rejected by review (25% vs 12%); 11+ plan steps (42% vs 10%); a named function over 150 lines (38% vs 15%); 4+ source files (29% vs 13%, Haiku only). Request length predicts little.
- 2026-12-13: a rejected split sets localRejectCount, so `src/lib/draft-context.js` runPreliminaryDecomposeGate skips the task and it is built whole. Feature Forge pieces skip the size check too.
- 2026-12-13: filed in Feature Forge: entry `the-plan-splits-big-tasks-up-front-so-fewer-of-them-turn-into-a-hub-in-the-middle-of-a-build` FF-1..3 (steps 4 and 5 measure against it) and FF-2 (size check) on the `feature-forge-checks-a-piece-before-it-files-it` entry.
- 2026-12-13 (session cb40d18d): built and merged: a rejected split is redone with the reasons; the planner writes `UNITS:` when one pass cannot land the work (`src/plan-units.js`); size facts for named files (`src/named-file-sizes.js`); Feature Forge warns before filing (`server/core/piece_size_lint.py`). Step 5 is the next measurement: compare mid-build splits after this date.
- 2026-12-13 (session cb40d18d): check a new size number against the real file before trusting it: `size-limits.js` reported a 17-line function as 1851 lines (template literals read as code).
- 2026-12-13 (session cb40d18d): a test for a scanner must fail with the new handling removed: two quotes in one regex example paired up and hid a missing branch. Use a lone quote or brace.
- 2026-12-13 (session cb40d18d): owner: "Every time a hub gets created. We should trigger an investigation into why and figure out how to improve the system in such a way that future tasks do not continue to decompose into hubs." The one-off analysis scripts here are batch tools, not a per-hub trigger.
- 2026-12-13 (session cb40d18d), owner grill, overrides steps 2 and 4: every hub counts, planned as well as mid-build; too-big requests are cut into a chain of separate tasks before they become tasks (each merged before the next, no hub exception); existing hubs are the data source; stalled ones are converted, nothing discarded. Items: yield-loop entry FF-5/FF-6, this work's entry FF-4/FF-5, re-files entry FF-5.
- 2026-12-14 (session 7a7eb23d), case study work-queue HUB0001 (one Feature Forge item, ~2,200 chars, no files named, split by Haiku during the build after 4-5 turns): all six pieces passed review and the item was still not met (placeholder child rows, no row names, no filter chips or next page on screen, touch drag likely broken). The split cut by CODE LAYER (helpers, builders, wiring, stylesheet, check), so no piece owned a behaviour through to the screen: chips and expand were in the builder and stylesheet pieces, not in the wiring piece. Ask of every split: which piece makes each acceptance criterion work where a person sees it?
- 2026-12-14 (same hub): cost. Four corrective pieces had to be added (10 pieces, 16 drafts, 9 blocks at 7 approved), and the dashboard showed the item unmet (2/6) all night because nothing counts until the last piece merges.
- 2026-12-14 (same hub): pieces added later with `hub-add-piece.js` skip the size check. My own piece 09 (filter chips AND next page, 5-6 files) stopped on a full context. Size a hand-added piece like a filed one: one behaviour per piece.
- 2026-12-14 (same hub): the size check reads `main`, so it cannot see files that exist only on a hub's stacked branch; a context stop is reported as 'ran out of turns' (check `implementTurns.stoppedBy`). Fix task ...1797242871788.
- 2026-12-14 (same hub): handoffs are a hub cost of their own: a ready piece waits in adhoc/ while lanes reject it (...1797239663350), and the overseer once dropped a stacked piece from the queue for ~80 min (fixed).
- 2026-12-14 (same hub): a piece whose own acceptance needs something the lane lacks (a real browser; sandbox commands stop at about 30 s) has not been built in any attempt. Check at split time that each piece can prove itself where it will run.
- 2026-12-14: splits now make a chain of separate tasks, never a new hub (agent-manager merge cf8b23c8a, src/split-chain.js, live in the checkout 12-14 03:03); HUB0001 predates it. Not yet seen on a real split. A chain cut by layer would merge each layer green and still miss the feature, so the criterion-ownership check above still applies. `src/split-check.js` (file and symbol rules) had no caller outside itself on 12-14.
- 2026-12-13 (session cb40d18d): first run of hub-splits.js on live data (2,526 rows; 544 with activity since 12-07): size check during planning 275, empty 'split it' answers 101, node draft answer 93, chose to split while building 66, gave up with partial edits 3. The empty answers are wasted runs, not hubs: likely the cheapest cause to fix first.
- 2026-12-14: moved into the skills repo; the one-off drill-down scripts stayed behind.

## Automated
- 2026-12-14: step 2's per-hub record -> yield-loop FF-5 (merged 8d3fdd9b, run on live data).

## Replaying the size check on past splits
`scripts/replay/` runs the current size check on past split originals and one-piece tasks, on in-memory copies (no queue writes). Set `REPOS` and `REPLAY_DIR` (scratch), source agent-manager.env, then: write `projects.json` (from agent-manager's projects.json) and `hubfiles.txt` (`grep -rlE '"decomposeHub": *true|"adhocResolution": *"decompose"'` over each pipeline queue) into REPLAY_DIR, `index.py`, `run.py build`, `run.py go`. `p40.env` in REPLAY_DIR holds the model lines copied from the lane to run on (LOCAL_MODEL, OLLAMA_URL, LOCAL_KEEP_ALIVE).
- 2026-12-14 (session cb40d18d): first run, 55 tasks, about 1 h. The env file's LOCAL_MODEL may not be the resident model: the client then waits for ever without an error; use a running lane's settings. "Built in one piece" controls include hand-built and many-attempt tasks, so judge over-splitting only on lane-built, first-attempt ones (filter that in `build` next time).
- 2026-12-14 (session cb40d18d): after the chain work, splits of pieces on an old hub branch still extend that hub by design (open hubs finish); the real remaining hub makers are re-splits of a step or separate piece, and candidate splits (hub-tasks candidate-split-hub.js). Count re-splits by `stacked` before calling them a gap.
- 2026-12-14 (session cb40d18d): prompt wording did not stop the local model asking how-to-build questions (two variants, both replays still asked). Catch it in code: a needs_owner question naming a file or "option A/B" is re-asked with the choice given to the model. To replay one change on a few tasks: `HT_PASS=<decompose-pass.js to test> SAMPLE=<subset of sample.json> RESULTS=<file> python3 run.py go`.
- 2026-12-14 (session cb40d18d): when the local model keeps doing something the prompt tells it not to (asking how-to-build questions), stronger wording and a re-ask with "you choose" both failed; removing the option from the second call's prompt (no needs_owner answer offered) worked on both replayed tasks. Replay the real cases before shipping a prompt change.
- 2026-12-14 (session cb40d18d): a chain cut leaves no hub; its only trace is the history line `requeued | Cut into a chain of N steps, no hub` on the last step's record. Count those with the hubs, or the split rate looks falsely low.
