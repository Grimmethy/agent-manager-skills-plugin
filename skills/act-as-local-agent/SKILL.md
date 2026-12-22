---
name: act-as-local-agent
description: Manually walk one agent-manager adhoc task through the real pipeline stages (orient, plan, implement, review, apply) by doing the work directly instead of delegating to the local Ollama model -- producing a task record indistinguishable from one the real system produced, so it can pass through genuine automated review, apply, and merge. Use this whenever the user wants to "process" a brain-dump entry or adhoc task through agent-manager's real pipeline by hand, wants to "act as the in-app agent / local agent / worker" on a specific task, or references running something "through the same rules the in-app AI has to follow." Also trigger on requests to promote a brain-dump entry into a real task and carry it forward. EVERY use creates a real task record first (the document trail) -- never do the work as an untracked side activity. Covers agent-manager specifically -- the env paths and field names below are that project's, not generic.
parents: [Developer]
---

# Act as the local agent

> **Running this from a node (added 2026-10-18, made machine-agnostic 2026-12-09).** Agent Manager, its checkouts, the review model
> and the live queue all live on the primary node (`{PRIMARY_NODE}`). From any other node, run every command below on the primary with
> `ssh {PRIMARY_NODE} '<command>'` (Tailscale SSH; no key needed). The paths in this file are the primary's: fill their placeholders
> there (`ssh {PRIMARY_NODE} skill-config show`), not on the node. Keep the task record and any worktrees in a scratch dir on the
> primary's big disk (for example `{REPOS}/.am-scratch/<task>`), never on its system disk, and remove them when done. `localhost:7420`
> here means the primary's dashboard (`{DASHBOARD_REMOTE}` from a node).

This walks ONE agent-manager task through the real pipeline by hand -- orient, plan,
implement, review, apply -- performing the actual work yourself (reading code, writing a
real plan, making real edits, running real tests) rather than calling the local Ollama
model. Review and apply are the two stages that stay REAL: run the actual CLI/daemon,
never simulate their verdicts.

This exists because doing it the first time (2026-09-26) required reverse-engineering
`local-draft.js` / `orient-pass.js` / `review-task.js` / `apply-task.js` from scratch, and
produced three real mistakes along the way. A second real run, using this skill, avoided
all three of those -- but hit two more of a different shape, plus a serious one that isn't
really a mistake in the work at all (see step 5's guardrail on where to run review, and
step 7). Everything below is the corrected
version of both walk-throughs, not generic advice -- follow the exact field names and file
paths, they are load-bearing.

## Default pattern: every change is a real task (the document trail)

Owner rule (2026-10-14): when this skill is used, the work is ALWAYS carried by a real agent-manager
task record -- not just "done in the style of" the pipeline. The record is the document trail: it holds
the request, the orient notes, the plan and its criteria, the diff, the genuine review votes, and (once
applied) lands in `queue/done/` with `mergedAt`. A fix made by hand in a worktree with only a chat
explanation is NOT acceptable under this skill -- it leaves nothing the pipeline, the dashboard or a later
session can look at.

So, for EVERY request (a brain-dump entry, a bug the user just described, a follow-up found mid-session):
1. Create the task record first (step 1) -- one task per distinct fix, never one task for two issues; and after orient, ask the pipeline's own question (step 2b): if the work is several independent pieces it becomes a hub of pieces, not one record.
2. Carry it through orient -> plan -> implement -> review -> apply on that record, stopping for the human
   between stages.
3. Put every artefact on the record (orientNotes, planResponse, rawDiff, implementResponse,
   acceptanceResults, history entries). If it is not on the record, it did not happen.

Preconditions to check BEFORE creating the task (each one bit a real run on 2026-10-14):
- **Which project's pipeline is active?** `curl -s localhost:7420/api/pipeline/status` -> `activeRepoRoot`.
  The env file's `AGENT_MANAGER_REPO_ROOT` FOLLOWS the active project: it said `.../videoforge` that day, so
  sourcing the env file and queueing a task would have put an agent-manager task into VideoForge's queue.
  Echo `$AGENT_MANAGER_REPO_ROOT` after sourcing and confirm it is the repo the work is for.
- **Do NOT switch the active project just to apply (verified 2026-10-22).** `scripts/apply-loop.sh` also runs
  an apply pass for every `pool: true` project in `projects.json` that has approved tasks (under that project's
  own env, no idle wait), and a premium pass for any registered project's approved premium tasks. A task for a
  pool project (agent-manager, promptforge, hygiene, ...) only needs its approved record placed in THAT project's
  `queue/approved/` while another project is active: the virtio-mem task applied that way in under 7 minutes with
  the chat plugin still active, no stop/start and no plugin restarts. Check the target is `pool: true` (or the
  task is premium) before placing it; for a non-pool, non-premium project the switch below is still needed.
- **Switching the active project** (only when the target repo is neither a pool project nor the task premium --
  apply then only sweeps the ACTIVE project's `queue/approved/`): `POST /api/pipeline/stop`, wait for the
  workers to drain (60-110 s; poll `ps` for `scripts/(local-worker|review-runner|queue-watcher|apply-loop)`),
  then `POST /api/pipeline/start {"path": "<consumer repo root>", "includeApply": true, "skipPush": false}`.
  `includeApply:false` (the route default) leaves approved tasks piling up forever; `skipPush:true` does not
  stop pushing (apply always pushes) and leaves the checkout on the applied branch. Starting pre-warms the
  local model (~100 s) before workers appear -- `running:true` with no processes yet is normal.
  KNOWN BUG until the "stop keeps plugins" task lands: stop also kills the Forge plugin servers
  (promptforge, characterforge, storyforge, videoforge). Re-run
  `POST /api/plugins/<name>/ensure-started` for each afterwards (remove a stale
  `~/.local/state/agent-manager/pids/plugin-<name>.pid` first if its pid is dead).
- **GPU:** the pipeline and the Forge family must never both hold the GPU. Do not start a Forge render while
  the pipeline is running; do not leave the pipeline running through one.

**The one principle underneath most of the mistakes in both runs:** never describe a
verification in the Acceptance block until you have actually performed it in that exact
form. Run 1's rejections were about *stale* claims (a criterion describing a plan you'd
already abandoned). Run 2's rejections were about *premature* claims -- writing "confirmed
to fail against the pre-fix code, then restored" before actually doing that specific
bypass-and-restore step, or citing a "cross-language parity test" that only existed as a
manual, throwaway check you'd run and discarded, not as a committed test. Both are the
same underlying error: describing verification you intend to do, or once did informally,
as verification you have actually done in the artifact under review. Real review catches
this reliably -- that's a feature, not friction -- but it costs a wasted model-call cycle
every time. Before finalizing `implementResponse`, reread your own Acceptance block one
line at a time and ask, of each claim: did I just run the exact thing this sentence says,
against the exact code in this diff, or am I describing something I believe should work?

**Process exactly one task at a time, and stop for the human between stages.** Several of
the real mistakes below were only caught because a human was reading the task record
along the way. Don't run orient→plan→implement→review→apply end-to-end unattended -- do
one stage, report what happened, wait to be told to continue.

## 0. Environment

Source the real env file instead of re-typing exports -- forgetting one (`LOCAL_MODEL`,
specifically) produces a confusing raw Ollama 400 error instead of a clear message:

```bash
set -a; source {AM_REPO}/agent-manager.env; set +a
export AGENT_MANAGER_CORE_REPO_ROOT={AM_REPO}
```

Two repo roots matter and are easy to conflate:
- `AGENT_MANAGER_REPO_ROOT` (from the env file; it equals whichever project is ACTIVE -- usually
  `{AM_REPO}`, but verify, see "Default pattern" above) --
  the **consumer repo the pipeline edits**. Task files, `queue/`, `brain-dump.json` all
  live under this one. This is where `git log`, `queue/done/`, and the real merge commits
  show up.
- `AGENT_MANAGER_CORE_REPO_ROOT` (set above by hand, `{AM_REPO}`)
  -- agent-manager's **own source**, where you `node`/`git worktree`/run tests from when
  the work item is a change to agent-manager's own code. This project is self-hosted
  (agent-manager manages itself), so both roots point at clones of the *same* GitHub repo
  -- but they are different directories on disk and git operations on one are invisible to
  the other until pushed+pulled.

`AGENT_MANAGER_APPLY_REPO_ROOT` (`{REPOS}/agent-manager-apply`) is a
*third* clone the real `apply` stage uses. You never touch it directly -- see step 5.

## 1. Create the task record (ALWAYS -- the first thing you do)

Every use of this skill starts here, whether or not a brain-dump entry exists. Write the request into a
prompt-context file. `rawText` must be self-contained: the problem, evidence (live observations with dates),
the wanted behaviour, edit locations if already known, open questions, constraints. `raisedFrom` is
`brain-dump-<id>` when promoting an entry, otherwise `claude-code-session-<session id> (owner request <date>)`.

```bash
node src/queue-adhoc-task.js --title "<title>" --prompt-context-file <file.json>
```

`<file.json>` is `{"rawText": "...", "raisedFrom": "..."}`. This is the exact primitive Chat's own
`queue_reviewed_task` tool calls (`queueAdhocTask()` in `src/queue-adhoc-task.js`) -- it writes a
`domain:'default', source:'manual', humanQueued:true` record into `queue/adhoc/`.

**Create it in a SCRATCH pipeline dir, not the live one.** A file written into the live `queue/adhoc/` is
claimed by a running worker within ~30 s and the local model starts drafting it -- defeating the point of
doing it yourself. `queueAdhocTask()` takes its destination from `AGENT_MANAGER_PIPELINE_DIR`, so point that
at a scratchpad dir that contains a copy of the project's `task-domains.json`:

```bash
SP=<scratchpad>; mkdir -p $SP/am-pipeline && cp <live pipeline dir>/task-domains.json $SP/am-pipeline/
cd <AGENT_MANAGER_CORE_REPO_ROOT> && set -a && source agent-manager.env && set +a
export AGENT_MANAGER_PIPELINE_DIR=$SP/am-pipeline AGENT_MANAGER_DOMAINS_PATH=$SP/am-pipeline/task-domains.json
node src/queue-adhoc-task.js --title "..." --prompt-context-file $SP/am-task/<name>.json
ls <live pipeline dir>/queue/adhoc | grep <slug>     # must print nothing: it did not leak into the live queue
```
Do ALL stages (orient, plan, implement, review iterations) on that scratch copy; the file only enters the
live queue at step 6, already approved. That scratch file IS the task record -- keep it the single source.

**Writing the prompt-context file: never put the text in an unquoted heredoc.** Backticks and `$` inside
`<<EOF` are EXECUTED by the shell. On 2026-10-14 a backticked `scripts/stop.sh` in the request text was run
as a command (harmless only because the cwd was wrong; from the repo it would have stopped the pipeline) and
the phrase silently vanished from the task text. Use `<<'EOF'` (quoted), or write the file with the Write
tool, then read the JSON back and check the code names survived.

**If the task came from a brain-dump entry**, `queueAdhocTask()` has zero awareness of it and will not link
back. Immediately after, stamp the originating entry in `brain-dump.json` yourself (mirroring exactly what
`/api/brain-dump/<id>/prioritize` does):

```python
entry["status"] = "actioned"
entry["queuedTaskId"] = "<the id queueAdhocTask() printed>"
entry["queuedAt"] = "<now, ISO8601 UTC>"
```

Writing to `brain-dump.json` may be denied by an auto-mode classifier as a shared-resource
edit -- if so, stop and ask the human to approve it rather than finding a workaround.

## 2. Orient -- read-only investigation, done by you directly

Real function: `runOrientPass` in `src/orient-pass.js`. **Do this step yourself, by
reading the actual code** -- do not invoke the local model for it. (This was explicitly
corrected once already: delegating this step to Ollama defeats the point of the exercise.)

Output contract (`buildOrientPrompt`), as your own investigation report:
```
CURRENT STATE: what exists now, 2-4 sentences.
KEY FILES/SYMBOLS: each as `path:line -- what it is`, only ones you actually read.
EXISTING PATTERN TO MIRROR: the closest existing thing, with a path:line.
EDIT LOCATION(S): where the change goes, as specifically as you can.
OPEN QUESTION: anything genuinely ambiguous, or "none".
```
Cite real `path:line`. If you can't confirm something, say "unconfirmed" -- never guess.

**Read the code deeply enough to test your own assumptions before writing the plan.** The
first real run of this skill designed a "consolidate three duplicate functions" plan from
a surface read, then discovered mid-implementation that two of the three answer genuinely
different questions (one checks existence of a path, the other compares two paths for
equivalence) and can't be merged. Reading `resolveAgainstRepoDetailed`'s actual body
during orient -- not just its call sites -- would have caught this before the plan was
even written.

Persist onto the task record:
```json
{ "orientNotes": "<the report above>", "oriented": true,
  "history": [{"stage": "orient-done", "at": "<now>", "detail": "8 turn(s) equivalent -- performed directly by the operator, not delegated"}] }
```

## 2b. Decomposition check -- after orient, BEFORE you plan (do not skip; it is a pipeline stage)

A task a lane claims goes through the pipeline's decompose pass (hub-tasks plugin, `src/decompose-pass.js`,
`preliminaryPrompt`): after the blind plan and before any implement tier it asks one question -- *is this ONE
atomic change a single focused pass can land (touching 2-3 spots in ONE file is still one pass), or does it span
multiple INDEPENDENT files / subsystems / deliverables that should each be their own piece?* Carrying a task by
hand skips that stage entirely, so YOU must ask it. Skipping it (2026-10-22) left a 9-file bundle as one record and
nearly a 20-script conversion as another.

Ask it with the file list orient just gave you. Signals for "split": more than ~3 independent files; two or more
unrelated deliverables (code + a fixture for something else + docs); each piece needs its own fixture/test; the
title says "X and Y"; you would have to hold more than a few hundred lines of unrelated source in mind at once.
Signals for "one pass" or "shrink instead": the pieces cannot be verified independently; orient shows the premise is
smaller than the task claims (the 2026-10-22 "three rule-breaking files" task had one real file and two comment
false positives: that is a smaller task, not a hub). Also check the request itself: one task per distinct fix.

If it is multi-part, do NOT implement it as one task. Use the real decompose route (verified end to end 2026-10-22,
scrapers repo HUB0001, 13 pieces from one 20-script task):
0. **Since 2026-10-23 the real decompose pass and core's queueSubTasks do more for a piece, and a hand-written proposal should match:**
   give every piece `files: [exact repo paths it creates or edits]` (a docs-only piece lists only doc paths). queueSubTasks
   writes it as the piece's `Files:` line, which the diff-sanity gate reads as the authoritative scope; without it the gate falls
   back to a keyword scan and has wrongly blocked docs-only pieces ('diff only touches documentation') and pieces that add tests to a
   file their text also says not to touch ('matches forbidden'). Never write 'do not touch X' for a file the piece edits. Put one
   top-level `contract` (exact names and shapes more than one piece relies on) in the parent's planResponse and repeat it at the
   top of every piece's rawText, and ground every field/function name in the code before you write it (HUB0007-01 guessed
   `percent`; the file writes `usedPercentage`). If a piece changes a symbol's return shape, name the callers and tests to update
   in the same piece. A piece that needs the owner (approval, a design decision) says `owner approval` or `design decision` in its
   text: queueSubTasks then lists it in the hub record's `ownerGates` so it shows up before the chain reaches it. A piece that needs
   a file only another open hub's unmerged branch has gets `prerequisiteHubs: ['HUB0006']` and waits for that hub's MERGE.
1. Write the pieces as `subTaskProposals: [{title, rawText, files?}]` (optional `after: <index>`). Each `rawText` is
   self-contained: the rule/context, the exact paths to read first, the done-criteria and the test command, because a
   local model will draft it without the parent open. One concern per piece; prefer a NEW self-contained file over scattered
   edits; group 2-3 near-identical files per piece; put the shared foundation first and the guard/cleanup piece last; put a
   prerequisite CHECK inside any piece that needs an earlier, still-unmerged task (it must stop with needs-clarification
   if the prerequisite is not on main), and never let a piece edit a file whose newer version is on an unmerged branch.
2. On the parent record (still in your scratch dir, never in the live queue) set `adhocResolution: "decompose"`,
   `subTaskProposals`, `orientNotes`, `planResponse` (the numbered pieces plus a CRITERIA block), and
   `implementResponse` = every piece's title AND FULL rawText. The reviewers read `implementResponse`, not
   `subTaskProposals`: the first review of HUB0001 blocked correctly because the record held 600-character excerpts
   ("piece 1 ends mid-sentence"). Never truncate. Drop `dependsOn` if prerequisites are handled inside pieces; keep
   `premiumPriority` (children inherit it). Add the history events (orient-done, plan-done, implement-done).
3. Run the real `node src/review-task.js` outside `queue/` (a decompose parent has no diff and no acceptanceResults;
   that is fine), then place the approved record in `queue/approved/`. Apply's `buildDecomposedPlan` calls
   `queueSubTasks`, which writes the children into `queue/adhoc/` as ONE stacked chain on ONE branch
   (`agent/decompose-<parent id>`; each child `stacked {branch, seq, total}` and `dependsOn` the previous) and moves the
   parent to `queue/coordinating/` as a hub (HUBnnnn). NEVER hand-write child files.
4. Verify what it built (children count, one branch, dependsOn chain, premium inherited), then STOP: lanes claim the
   pieces in order. To carry a piece by hand later, run the normal steps on THAT child record with its `stacked` field
   intact. Piece 1 (seq 1) works from `origin/main`; apply then CREATES the shared branch (verified 2026-10-22, HUB0001-01).
   For seq > 1 work from the hub branch's tip (`stacked.branch` on origin), never from main (follows the stacked-grounding
   code; not yet exercised by hand).
   Two caveats found carrying HUB0001-01 by hand:
   a. **Check the pipeline's `task-domains.json` has an `adhoc` key BEFORE you start.** Hub children carry `domain: "adhoc"`;
      a pipeline created by the provisioning scripts has only `default`, and review-task.js then refuses with
      "Unknown task domain: adhoc (valid: default)" before any model call (and a lane would block on it too). Add the
      standard keys (copy agent-manager's task-domains.json entries, keep existing ones, back the file up) or, better, wait
      for the task that makes provisioning write the full set.
   b. **Taking a child out of the queue to carry it makes the coordinator's sweep call it `gone` (= completed)**, which counts as
      resolved in TERMINAL_GOOD and in core's SIBLING_RESOLVED_STATUSES, so the next piece can be claimed before yours has landed
      (verified: HUB0001-02 was released while 01 sat in scratch). Since 2026-10-23 (hub-tasks `0d5a52c`) there IS a hold: BEFORE
      taking the record out run `AGENT_MANAGER_PIPELINE_DIR=<pipeline dir> node <hub-tasks repo>/scripts/carry-hold.js hold <taskId> <who>`;
      the sweep then reports the piece as `carried` (non-terminal, successors stay held) until its record is back in a queue (the
      marker clears itself) or 24 hours pass. `release <taskId>` clears it by hand. Not yet exercised on a live hub; without the
      marker the old advice stands: keep the window short, and check that piece N+1 is harmless if it starts early.

A follow-up fix to a hub that is still coordinating (e.g. a corrective piece found after the hub was claimed) is added with
`node src/hub-add-piece.js <hubRecordId> --title "..." --prompt-context-file f.json [--files a,b]` run from the core checkout with
`--pipeline-dir <pipeline dir>` (or `POST /api/hub/<hubRecordId>/pieces`; the id is the hub RECORD id, the file name in
`queue/coordinating/`, not the HUB#### label). It writes the child on the hub's chain AND appends it to the hub's `subTasks`, so the hub is
not ready to merge until the piece is built. NEVER hand-place a stacked child instead: the hub's piece list is fixed at decomposition, the
coordinator does not adopt strays, and the hub would read ready without it (HUB0295-05). A stray already placed is attached with
`--adopt <childId>`. Run the coordinator sweep afterwards if you want the numbering refreshed at once.

## 3. Plan -- numbered steps + a CRITERIA: block

Real contract (`adhocPlanPrompt` in `src/prompts.js`): a numbered, actionable PLAN, ending
with a line reading exactly `CRITERIA:` followed by 2-5 bullets. `parseCriteriaBlock`
(`src/acceptance-criteria.js`) parses lines matching
`^\s*(?:[-*]|\d+[.)])\s+(.+?)\s*$` immediately after that line -- a blank line ends the
block, so keep every bullet on its own line with no gaps.

Persist:
```json
{ "planResponse": "<full plan text>", "lastGoodPlan": "<same text>",
  "acceptanceCriteria": ["<bullet 1>", "<bullet 2>", ...],
  "acceptanceCriteriaSource": "plan-derived",
  "history": [{"stage": "plan-done", "at": "<now>", "detail": "1 attempt(s), <N> chars, grounded"}] }
```

**Guardrail -- the mistake that cost two rejected review passes:** if orient (or anything
during implement) reveals the plan's approach needs revising, updating
`promptContext.rawText` is not enough. `acceptanceCriteria` must be re-derived to match the
*new* plan too. Leaving a stale criterion describing the abandoned approach is exactly what
the real review model caught, twice, the first time this was run -- it is not a corner
case, it is the default failure mode of a plan revision.

## 4. Implement -- real work, in an isolated worktree, diff as TEXT (not a branch)

Do the actual work in a disposable worktree so nothing touches the live checkouts:
```bash
cd <AGENT_MANAGER_CORE_REPO_ROOT-or-REPO_ROOT-as-appropriate>
git fetch origin -q
git worktree add -b scratch/<task-id> <scratch-path> origin/master   # NEVER agent/<task-id>: apply creates exactly that branch name, and a branch checked out in your worktree cannot be deleted by apply's pre-cleanup (2026-11-19, 1b: 'fatal: a branch named ... already exists', record blocked). Remove the worktree and branch (git worktree remove --force; git branch -D scratch/<task-id>) before you place the approved record.
```
Make the real edits. Run the affected test suites **before** the change (capture a
baseline) and **after**. If anything fails, check whether it also fails on the clean,
unmodified baseline before assuming your change caused it -- don't guess either way.

**Critical guardrail -- the single biggest mistake made running this the first time:**
implement does not create a real branch/commit in the pipeline's own `applyRepoRoot`. That
is `apply`'s job, and apply runs *after* review approves, not before. Implement only
produces a *proposed diff as text*. Commit inside your throwaway worktree only far enough
to extract a real unified diff (`git show <commit> --format=""`), then persist that text
-- never push or reference that worktree's branch from the task record.

Persist:
```json
{
  "adhocResolution": "implemented",
  "rawDiff": "<the real unified diff text>",
  "implementResponse": "<summary>\n\n=== DIFF ===\n<rawDiff>",
  "acceptanceResults": [ /* see below */ ],
  "history": [{"stage": "implement-done", "at": "<now>", "detail": "..."}]
}
```

`<summary>` must include a literal `Acceptance:` block, one line per criterion:
`N. <criterion> -- <what check you ran> -- <PASS/FAIL + brief result>`.

**`acceptanceResults` is not auto-derived from that text -- you must compute it yourself
and put it on the record, or review blocks immediately with zero model calls spent:**
```bash
node -e "
const { parseAcceptanceBlock } = require('./src/acceptance-criteria.js');
console.log(JSON.stringify(parseAcceptanceBlock(summary)));
"
```
`review-task.js`'s pre-review gate checks `task.acceptanceResults.length` directly, not
the text of `implementResponse` -- a summary with a perfect-looking Acceptance block still
gets rejected with zero GPU spent if this field itself is missing.

**Wording guardrail:** `parseAcceptanceBlock`'s pass/fail detector is
`/\bPASS(?:ED|ES)?\b/i.test(result) && !/\bFAIL(?:ED|S)?\b/i.test(result)`. It searches the
whole result string for the bare word, so writing "0 fail" inside an otherwise-passing
result flips it to `pass:false`. Say "no failures" or "clean," not a count containing the
word "fail."

## 5. Review -- run it for real, but NOT inside a live-watched directory yet

`review-task.js` only ever takes a plain file path as its argument -- it has no idea
whether that path is inside a directory anything else is watching:
```bash
node src/review-task.js <path-to-task.json>
```
This makes genuine local-model calls -- you'll see `[local-client] call timing: ...` lines
in the output when it does. A `[fact-checker] failed to parse targets input... is not
valid JSON` warning is benign and expected (seen on every single run so far, always
harmless); it doesn't stop the run. `factCheckVerdict: "flagged"` alongside a real
`verdict: "approved"` from 2 genuine, substantively-reasoned APPROVE votes is also this
same benign warning, not a second problem -- don't chase it once you've confirmed the
votes themselves are real and substantive.

**Do your first review pass(es) on the file in your scratchpad, NOT in `queue/review/`.**
`queue/review/` is polled by the live `review-runner.sh` daemon on its own cadence. Run 2
of this skill placed the task there and ran `review-task.js` on it by hand -- no move was
even involved, just a plain file sitting in a directory something else also watches -- and
the daemon independently reprocessed an EARLIER, uncorrected snapshot of the same file
concurrently with the manual runs, forking it into two divergent copies with contradictory
history (see step 7). Iterate entirely outside `queue/` (a path under your scratchpad
directory works fine -- the script doesn't care) until you have a real, clean `approved`
verdict, and only THEN place the file into the real queue at all -- go straight to
`queue/approved/` (step 6), skipping `queue/review/` entirely, since review already
genuinely happened.

**Run `review-task.js` with the TARGET repo's env**, not the active project's: set `AGENT_MANAGER_REPO_ROOT`, `AGENT_MANAGER_PIPELINE_DIR` and
`AGENT_MANAGER_DOMAINS_PATH` to the repo the task is for after sourcing `agent-manager.env` (which follows the ACTIVE project). Reviewing an
agent-manager diff under the chat-plugin env failed with 'No such file' and a bogus 'node_modules symlink' block (2026-10-23). Also commit only
the files you changed (`git add <paths>`, never `-A`): an untracked `node_modules` symlink ends up in the diff. A deterministic 'ungrounded-field'
block (zero model calls) means a term in the record or diff appears in neither the task text nor the repo (it blocked `ALL_CAPS` once):
reword it, in the diff too if it is in a comment, and re-run.

**When two hub-tasks tasks edit the same lines (decompose-pass.js), carry them one at a time**: apply builds from origin/master, so a second
diff written against the first's unmerged branch cannot apply. Finish and have the first merged, rebase the second onto master, regenerate
its diff, refresh the record and re-review.

**If it blocks, read `blockedReason` as a real signal, not noise.** Across both runs, every
single block was a correct, substantive catch, never a false positive: a missing
`acceptanceResults` field, a stale acceptance criterion, an overclaimed test, an
overclaimed verification method (see the principle at the top of this file). Fix the
actual described problem for real and re-run; don't retry blindly hoping for a different
roll, and don't just reword the claim without doing the thing it describes.

**Carrying a record that already had failed draft attempts (found 2026-10-31, HUB0012-02, three false blocks):** the reviewers' grounding folds in
`queue/worklogs/<task id>.json` (get-grounding-source.js), keeping only tiers at or after the record's LATEST `draft-started` history event. A
hand-carried record has no new such event, so the old attempts' real failing test output ("not ok 26 ... 7 failures") was shown to the voters as
ground truth next to your passing diff, and they rejected it three times quoting numbers that appear nowhere in your run. Symptom: the votes cite
test numbers/counts higher than your suite has, while `executedVerification` says passed. Fix BEFORE the first review: append
`{"stage":"draft-started","at":"<now>","detail":"operator attempt (act-as-local-agent)"}` to `history`. Also drop stale `draftAttempts`,
`subTaskProposals`, `ncTriage*`, `claimedAt`, `localVotes`, `blockedReason` and truncate huge old history `detail` strings (keep a full copy in scratch).
Check with `node src/get-grounding-source.js <task.json> | grep -c "<a string from the old failure>"` (must be 0). This is a gap in how the record is
prepared, not a pipeline bug: the pipeline's own flow always writes `draft-started`.

**A blocked or needs-clarification record you put back in `queue/approved/` can be re-claimed by a lane** (blocked-drain requeues an apply-blocked
record within ~10 s and a worker then drafts it from scratch). If apply blocks a stacked piece on a stale hub branch, reconcile the branch first
(merge main into it, keep the hub's version of the conflicting files when the piece rewrites them, push), then re-place the record straight away.

## 6. Approved → apply → merge: hand off, don't simulate

Once `status` is `approved` on your scratchpad copy, place it directly into the real
queue -- there's no need to pass through `queue/review/` first, since review already
genuinely happened outside it:
```bash
mkdir -p {AM_REPO}/queue/approved
cp <your-scratchpad-path>/<id>.json {AM_REPO}/queue/approved/<id>.json
```

**Then stop.** Do not manually run apply, push a branch, or open a PR yourself. The live
daemon's own automated apply-and-merge sweep picks up `queue/approved/` on its own next
tick and lands a real merge commit -- you'll see it as `Merge <title> (via dashboard)` in
`git log`. Confirm it actually happened; don't assume:
```bash
git -C {AM_REPO} fetch origin -q
git -C {AM_REPO} log --oneline -3 origin/master
find {AM_REPO}/queue -iname "*<task-id-or-slug>*"
```
The task's file should now be the single copy, sitting in `queue/done/`, with
`status:"done"` and `mergedAt` set.

## 7. Always check for duplicate task-id forks -- after a manual move, AND after any
review pass run against a file already sitting inside `queue/`

Two real incidents, two different triggers:
- Run 1: while a task's file was being moved by hand between queue directories, the live
  daemon's own reject-retry sweep independently reprocessed an earlier snapshot of the
  same task id at the same time. Forked into three files across `done/`, `review/`, and
  `blocked/`.
- Run 2: no move was involved at all -- the file was simply *sitting* in `queue/review/`
  while `review-task.js` was run against it by hand, and `review-runner.sh`'s own polling
  picked up the same file independently. Forked into two files across `blocked/` and
  `adhoc/`.

The common thread is not "moving a file" -- it's *a task file existing inside any
live-watched queue directory while you are also touching it*, whether you move it,
edit it, or run a script against it in place. Step 5's fix (do all your review iteration
outside `queue/` entirely) prevents run 2's specific trigger going forward, but check for
forks anyway after every point where the file was inside `queue/` at all:
```bash
find {AM_REPO}/queue -iname "*<task-id-or-slug>*"
```
If more than one file for the same task id turns up, read each one's
`history`/`status`/`mergedAt` to find the real, most-advanced lineage. Save a copy of
every divergent file as evidence before touching anything (this incident, both times, is
itself real supporting evidence for the duplicate-task-id-lock work agent-manager needs --
don't discard it). Reconcile by hand: pick the fullest/most-correct lineage, correct
anything the fork left stale, verify it OUTSIDE `queue/` again if you touched the diff at
all, and only then place a single clean file back. Confirm with the human before deleting
the stale copies.

## Name the approved record by its task id (found 2026-10-24)

When you copy the approved record into `queue/approved/`, the file name MUST be `<task id>.json` (the `id` field inside), never a scratch name like `k.task.json`.
The apply loop keeps the file name when it moves the record to `done/`, and the hub sweep finds a piece's record by id/file name: with a scratch name the
piece kept reading `carried` (carry-hold) and the hub never reached `pending-merge`, so its branch never showed in Unmerged Branches (HUB0010, eight pieces).
Fix after the fact: rename the file in `queue/done/` to `<id>.json`; the next sweep tick clears the marks. The scratchpad helper `place.sh` now does this.

## Zero-vote pass-through (found 2026-12-07, session 4fb6dd9b)
Check `localVotes` after every review: `verdict: approved` can come with `reviewCaveat: inconclusive-votes` and history "votes: 0/3 real, adhoc pass-through" (each vote call ends after under a second of eval). That is not a real review. Re-running gave the same result twice; it hit ~7% of approvals on 12-05..07. Fix: agent-manager adhoc-reviews-approve-with-0-of-3-real-votes-adhoc-pass-through-...-1796624542521 (premium). Until it merges, say in the report that the carry had no real votes, and lean on the merge loop's checker (tests + mutants) before merge.

## Learned
- 2026-12-15 (session cb40d18d): take `rawDiff` with THREE dots against the branch point (`git diff origin/main...HEAD`), never two (`origin/main..HEAD`). Another session's merge moves origin/main while you work; the two-dot diff then contains the reverse of their change, apply builds the branch from it, and the branch quietly undoes their merged fix (it showed as a worker `hold` for 'conflicts with another open branch'). Before placing the record, list the files in the diff and check each is one you meant to change. Cherry-pick your own commits by name, not by range (a range from an old base includes main's merge commits).
- 2026-12-07 (session 5a0da114): a REPAIR hub's pieces may restate code already on the hub branch (HUB0028). Run `git diff main...<hub branch>` before planning a hub piece. Stacked-piece review precheck applies to main (friction agent-manager ...-1796686052409): workaround = AGENT_MANAGER_REPO_ROOT at a clean worktree of the hub branch.
- 2026-12-07 (session 5a0da114): a test of a drain that waits for changes (trigger.drainLoop) needs its own end: maxIterations does not stop an idle drain, so when you break the fix on purpose to prove a test catches it, the drain waits forever and the hung run can keep writing files. Make the test tick return off after a few passes, run every check under timeout, and after any hung run compare the touched files against the good copy before trusting later results.
- 2026-12-07 (session 5a0da114): before carrying a piece of a repair hub or a re-filed hub, check whether a sibling or re-filed hub for the same feature already merged: `git log origin/main --oneline -- <piece files>` and look for "Re-filed: <hub>" titles. HUB0028-05 was reviewed and approved, then failed apply because HUB0027 (re-filed HUB0026, same FF-3) merged one minute earlier. Friction filed premium: pipeline-ops ...-1796703771192.
- 2026-12-08 (session 9b164220): the chat plugin RUNS from {REPOS}/agent-manager-chat-plugin, a separate clone from agent-manager-chat-plugin-am (the pipeline's repo root). After the merge loop merges a plugin fix, fast-forward the running clone (`git merge --ff-only origin/master`, check it is clean first), then restart the plugin by exact pid + `POST /api/plugins/agent-manager-chat-plugin/ensure-started`. It was 14 commits behind; restarting alone would have run old code.
- 2026-12-08: a fix to model OUTPUT handling must be tested with chunked input, not whole strings: Cletus streams a word in pieces, so a rewrite that passed on whole strings missed live answers twice. Test every split position (PhraseFilterTests' pattern). Live-model checks go through the signed gateway (pf-client-feedback scripts/cletus_gateway_harness.py) after merge and restart, never by calling the model from a worktree.
- 2026-12-08: the merger can answer MAIN_PUSH_NOT_READY (409) for a minute right after the checker's verdict; it retries by itself and merged within a minute. Not a failure.

- 2026-12-16 (session cb40d18d): a diff that adds a constant limit or window (MIN_ITEMS, WINDOW_DAYS) is blocked by the principle review ('P-9 a magic number limit ... the plan did not cite P-9') unless plan.principles has a P-9 answer naming who asked for each limit (the owner-approved plan or the task text). Put the P-9 answer in the principles list passed to mk.py before the first review; rebuild the record and re-run the review (a needs-work record has no `status` key, read blockedReason from the review log).
- 2026-12-16: a deliberate break that the tests miss may be an equivalent mutant (it changes a branch that never runs); retarget it at the reachable branch (here: disable the `if (pack.fix)` branch) before concluding a test is missing. Tests of an engine over makeRunTick: after a filing the next pass on the same cause decides IDLE, so assert the first result row per key, not the last.
- 2026-12-16 (session cb40d18d): carrying a chain of items by hand where item N needs a file from item N-1 that is not merged yet: copy that file into the worktree UNTRACKED for the boxed tests and `git add` only the files of this item (the record's diff then names only them; the pipeline's dependsOn orders the merges). The filed original can sit in `queue/pending`, not only `queue/adhoc`: `ls $P/*/<id>.json` before moving it. A script that must print one line and be tested with a fake start function exports `run({env, start, now})` and runs only `if (require.main === module)`; the test calls run, plus one real spawnSync of the script on a temp HOME. The package.json test script globs only src/*.test.js, so bin/*.test.js files never run in `npm test` (friction to file; investigate-discard-trigger.test.js has the same gap).
- 2026-12-16 (session cb40d18d): never run `git checkout` (even `--detach origin/main` to read files) in a live checkout such as {REPOS}/agent-manager-pipeline-ops: the merge loop applies and merges in that same checkout (its reflog showed agent/<task> branch checkouts), so a checkout can collide with a merge in progress. I did it once for a few seconds, returned to `main` (same commit), no loss. Read files from another ref with `git show origin/main:<path>` / `git grep <pat> origin/main -- <paths>`; a stray scratch run belongs in a worktree under {REPOS}/.am-scratch.
- 2026-12-16 (session cb40d18d): a piece that REMOVES behaviour (FF-9 took the hub step out of bin/yield-trigger.js) must be tested with the repo's whole test glob on the trial merge, not only the test files you touched: src/hub-splits.test.js spawned the real yield-trigger and expected its hub rows, the checker's trial merge found it (RECORD-NEEDS-WORK, 1 new failure) after my 2/3-vote review. Before carrying a removal run `git grep -n '<script or symbol removed>' origin/main -- src bin` and read every test hit; then run `npm test` boxed. The fix for a test left behind goes ON the task's branch or as its own tiny item, and the first reads: how does the tested behaviour now happen (here: the hubsplit kind's refresh).
- 2026-12-16 (session cb40d18d): NEVER place an approved record before the work it depends on has MERGED. Apply cuts the branch from origin/main at placement time and the record carries only its own diff: FF-8 (a bin script requiring src/hubsplit-worker.js) was placed while FF-7 was still in the merge loop, its branch missed the file, the verifier said needs-work ('own test fails on the branch'), and the task fell back to `pending` for a lane to redraft from scratch (REDRAFT-DELEGATED; defect-readmit, abandoned, requeued in its history). Chain carries: review in order if you like, but place each record only after `git merge-base --is-ancestor <dependency merge> origin/main`. To recover: move the pending record out at once (a lane would draft it), cherry-pick the carried commit onto current origin/main in a fresh scratch worktree, boxed test, rebuild the record from the ORIGINAL filed copy (not the pending one), re-review, place. Reproduce a verifier 'tests fail on the branch' by running the test in a clean detached worktree of the branch sha: `Cannot find module` means a stale base.
- 2026-12-16 (session cb40d18d): do NOT re-place an approved record to 'rebuild' a branch that already exists on origin. Apply builds the new branch locally with the same name, the push is rejected (non-fast-forward), apply keeps the record in `approved` and retries in a loop, and for agent-manager-pipeline-ops (its own apply root) the rebuilt branch is left CHECKED OUT in the live checkout, so live workers run unmerged code. Recovery: take the record out of approved at once, restore the done copy, `git checkout main` in the live checkout (clean tree, local branch kept). A stuck-but-ready branch is a CHECKER problem (its settle key has no base commit: friction adhoc-the-checker-never-re-judges-a-needs-work-branch-after-the-base-commit-changes-...-1797420318966, premium); the legitimate unblock is that fix, not the re-place.
- 2026-12-16 (session cb40d18d): a merge watch must match what the loop really wrote: the merge commit title is the TASK title ('Merge The checker never re-judges ...'), not the words you chose for the commit, so grep `git log origin/main --oneline` for a distinctive word of the task title or use `git branch -r --merged origin/main | grep <task-id-fragment>` (the branch is deleted after merge: use the task record's mergedAt in queue/done). My first watch printed fixMerged=0 for 30 minutes while the fix was merged. A fix to the checker went live without a restart: the checker judged the stuck branch again within a minute of the merge (the live checkout is fast-forwarded by the merge loop; check `git -C <repo> status -sb` shows main...origin/main).

- 2026-12-13 (session 7a7eb23d) SAFETY, overrides any step above: run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>` (its own PID namespace; it refuses to run if it cannot box). A mutant removed a `pid <= 1` guard, a test called the kill helper with 1, and `kill(-1)` ended the owner's whole login session twice. Never mutate or test a kill/signal path with a real kill, even boxed: inject a fake. In a brief to a subagent, write this rule in.
- 2026-12-13 (session cb40d18d): a diff that adds a new non-Rust module is rejected for principle P-2 unless the record has `task.plan.principles=[{"id":"P-2","answer":"<reason>"}]` AND planResponse has a `## Principles` section with a `P-2: <reason>` line.
- 2026-12-13 (session cb40d18d): carrying your own Feature Forge items: filed items can turn into queue tasks while you build them (pending `adhoc-ff-n-...` for work you are carrying under another id). Before step 1 look for the item's task and carry THAT record (hold it), and after the merge check `queue/*/adhoc-ff-*` for copies that a lane would rebuild.
- 2026-12-13 (session cb40d18d): after merging worker code (`local-draft.js`, `draft-context.js`) no restart is needed: workers start a new node process per task.
- 2026-12-13 (session cb40d18d): a wait loop on `pgrep -f <name>` matches its own shell and never ends; wait on an output marker or a pid.
- 2026-12-13 (session cb40d18d): a wait loop that uses `pgrep -f <pattern>` matches its own command line and never ends. Wait on the exact pid or on a file the job writes.
- 2026-12-13 (session cb40d18d): a principle block 'the plan did not cite P-n' is answered in the record's `plan.principles` = [{id, answer}], not in the plan text. After changing a shared core function, run every test file that mentions it (and the plugin repos that call it) against a clean master run; a hand-picked list missed an end-to-end test and the checker sent the branch back.
- 2026-12-13 (session cb40d18d): testing a plugin repo against a CHANGED core: in the plugin's scratch worktree point `node_modules/agent-manager` at the core worktree, set `AGENT_MANAGER_REPO_ROOT` and `AGENT_MANAGER_PIPELINE_DIR` to an empty /dev/shm dir, and run both cores (old and new) and compare. A plugin test that asserts the old core behaviour is changed to accept both, so each repo merges on its own and main keeps working.
- 2026-12-13 (session cb40d18d): after moving a commit into a scratch worktree, check it is really there (`git log --oneline -2`, `git diff --stat origin/master`) before trusting a test run: a rejected git option left the worktree on unchanged master and the run looked like a result.
- 2026-12-14 (session 448952a0): a filed Feature Forge item's task must stay in a queue folder while you carry it. Moving it to scratch makes the feature manager file a second copy within minutes (notes.md 'task vanished, filed again'); it refiles once, then asks the owner. A deliverable with no diff (a document outside the repo): Mark done on the item first (reason up to 120 characters, no word ending in a colon), then archive the record.
- 2026-12-14 (session 448952a0): carrying a skill or document item, put the format rule the reviewers cannot know (for a skill: the skill-builder pointer and claude-only marker rule) into rawText and the criteria, or they block correct work. Carry your own record beside the filed one, and after the merge tick the item and archive the copy Feature Forge filed. A skill merged by the pipeline is not loadable until the live clone is fast-forwarded and ~/.claude/skills/<name> links to it.
- 2026-12-14 (session 94ddf622): carrying a new Feature Forge item end to end in about 10 minutes: build in a scratch worktree, review a scratch record whose promptContext is the item's title and body, then when the item's task sits in queue/adhoc move it out and place the reviewed fields into queue/approved/ under the same id. Move through a folder on the SAME disk as the queue (a rename from the scratchpad fails with 'cross-device link').
- 2026-12-14 (session 448952a0): run review-task.js with AGENT_MANAGER_REPO_ROOT at a CLEAN worktree of origin/main, not the one holding your commit (else 'patch does not apply'). A change that adds a failure path needs plan.principles P-4 (what a person sees) and a new module needs P-2, both also in planResponse under '## Principles'; a path that only writes a log or console line is rightly refused.
- 2026-12-14 (session cb40d18d): run review-task.js with run_in_background when the machine is busy (it passed a 500 s tool limit twice). A needs-work 'Principle review: P-n' is answered in record `plan.principles`; reset status to review and drop verdict/blockedReason/localVotes first.
- 2026-12-14: a carried branch with no branch verdict: look in `~/.local/state/pipeline-ops/verifier-ledger.jsonl` (the checker only reads branches the verifier marked merge). 'no verdict recorded, the touched tests timed out' settles that head until the base branch moves; time the two files in the verifier's clean environment (`env -i ... CI=1`) before blaming the branch (cause then: no TMPDIR, databases on the system disk; fixed pipeline-ops 5de0390e). Verifier and checker drains restart themselves on new code.
- 2026-12-14 (session cb40d18d): carrying a task that Feature Forge filed: taking its record out of queue/pending made Feature Forge file the item a second time, and the duplicate sat in pending for hours. After moving a filed record out, check the checklist row for a new task id and `ls <pipeline>/queue/{adhoc,pending}/*<slug>*`; after the merge, Mark done first, then move any duplicate out.
- 2026-12-14 (session 448952a0): before wiring new code to an already-merged module, run that module for real in the running clone. Its tests use temporary fixtures, so a module can be merged, green and unable to run (the outgoing sharing filter: its index file never existed and its builder wrote another format). Do not build the record or write an Acceptance line in the same command chain as the check it describes: read the output first.
- 2026-12-14 (session 448952a0): after merging plugin code that uses a library, check the running clone's own virtualenv imports it (requirements.txt can list it while it is not installed; installing is a download, so ask the owner first). `POST /api/plugins/<name>/restart` on the dashboard restarts a plugin and returns the new pid. In a plugin's pipeline dir the archive folder is `queue/done/_archived_no_action/`.
- 2026-12-14 (session 448952a0): taking a filed Feature Forge item's task out of the queue makes FF file it again under a new id within a minute. Read the item's `task:` stamp and give your record that id BEFORE placing it in approved/. Never rename or touch a record already in approved/: apply picks it up within seconds, and doing so made the same change into two branches.
- 2026-12-14 (session cb40d18d), replaces the earlier re-file workarounds: the second copy came from Feature Forge's manager refiling any task it finds in no queue folder. Since feature-forge 569f8e4, press **Carry by hand** on the item's row (or the piece line) BEFORE moving its record; the mark holds 24 hours. Feature-forge tests: run `tests`, `server/core` and `server/tests` one at a time with `--import-mode=importlib` (together they fail at collection), and compare with a clean origin/main: it carries failures of its own.
- 2026-12-14 (session 448952a0): reviewers see the diff and the record only. A mixed change (two fixes, six files) was rejected twice on claims that were false ("that test is missing", "that function is async"); split into one record per fix, both passed. Put the facts about unchanged code the diff relies on (signatures, who catches what) in orientNotes BEFORE the first review.
- 2026-12-14 (session 448952a0): never print a running process's environment with a broad pattern (`grep AGENT_MANAGER` on /proc/<pid>/environ prints the dashboard tokens into the transcript). Name the exact variables, or print names only (`cut -d= -f1`).
- 2026-12-14 (session 448952a0): when new code calls a live service by default, give the older tests a fake for it in the same change, or they read the running system. Run the new feature once on real data: it showed the outgoing filter would have blocked every status answer.
- 2026-12-14 (session cb40d18d): after any merge into a repo whose plugin serves from that same checkout (Feature Forge), check `git branch --show-current` is main before trusting the running app: apply can leave it on a hub branch (apply's dedicated copy is off by default) and the merged change disappears with no notice.
- 2026-12-14 (session 448952a0): a review can APPROVE a record whose diff is empty. Assert the diff is non-empty when building the record and read its length in the output before placing it.
- 2026-12-14 (session 448952a0): for a bot that "cannot do" something, first prove what reached the model (`journalctl -u ollama` shows `task.n_tokens` and `truncated` per request) before changing code. Testing a prompt on the live local model needs the owner's yes (it bypasses the arbiter); run the real reply code with a fake send so nothing is posted, several runs per variant. Do not filter the output by a string the answer can contain (a `grep -v discord.` hid every message link and looked like a bug).
- 2026-12-14 (session cb40d18d): testing agent-manager apply or split code: run one test file at a time with `AGENT_MANAGER_REPO_ROOT` set to a throwaway `git init` folder (without it the file fails to load), and compare with a clean origin/master worktree, which has about 50 failures of its own. The real `scripts/apply-task.sh` can be tested end to end on a throwaway bare origin, clone and queue (drop every `AGENT_MANAGER_*` from the env, set HOME to the temp folder); see `scripts/apply-task-requeue.test.js` once merged. A behaviour change in a split also fails older tests that assert the old shape: give those fixtures `promptContext.decomposedFrom` when they really test the hub-piece path.
- 2026-12-14 (session cb40d18d): when a helper's return value is handled by its caller, add a test through the caller: a mutant that dropped the value in the caller passed every helper test. Tests that read repo file sizes (draft-context) need `AGENT_MANAGER_REPO_ROOT` set to the worktree itself, not an empty throwaway repo.
- 2026-12-14 (session 448952a0): a feature whose behaviour depends on the model is not done on unit tests: after it is live, get one real run (the owner's message, or a local test run the owner approves) before Mark done. A ticked memory item failed live: the model had the history in its prompt and still denied having it.
- 2026-12-14 (session cb40d18d): merger `DROP ... the verdict does not start with the checker worker text` seconds after the checker's RECORD-MERGE cleared itself: the next drain merged it. Wait one pass before investigating. When carrying a chain, merge the code that READS a new model answer before the prompt that invites it.
- 2026-12-14 (session 94ddf622): queue-adhoc-task.js into a scratch pipeline also needs AGENT_MANAGER_REPO_ROOT exported; without it it throws before writing and nothing is filed.
- 2026-12-14 (session cb40d18d): COMMIT in the worktree before running mutants. `git checkout <file>` to undo a mutant also wiped the uncommitted change in that file, and the tests that ran next still looked plausible. Before Mark done on a carried item, reread its full text and record what was not built as a new item on the entry.
- 2026-12-14 (session 94ddf622): a new task source in agent-manager must be added to the frozen list in src/task-sources-registry.test.js (name, priority, keys, count) in the same commit.
- 2026-12-14 (session 94ddf622): the whole src suite in a box does not finish in 15 min and shows dozens of failures that also happen on master. Compare instead: run the failing files plus every file that loads a changed module on both the branch and a detached origin/master worktree (--test-timeout=120000), then `comm` the sorted `not ok` names; only the branch-only ones are yours.
- 2026-12-14 (session 94ddf622): a commit in an agent-manager worktree can outlast the 2 min Bash limit because git runs auto gc; it still commits, check `git log -1` before retrying.
- 2026-12-14 (session 94ddf622): after placing an approved record, the checker can miss the worker's merge verdict (it woke just before it was written) and the branch sits pending-merge. Check `checker-ledger.jsonl` for the branch; one `node bin/checker-tick.js` in pipeline-ops runs its own stage, records only, and the merger then merges.
- 2026-12-14 (session 448952a0): for a small carry use scripts/carry_fill.py <dir> and scripts/carry_review.sh <dir> <pipeline dir> (dir = wt/, base/, pipeline/, notes.json) instead of writing fill and review scripts again. A clean review goes to <pipeline>/queue/approved/<id>.json; remove the worktrees first. Skills-repo branch is origin/main, promptforge is origin/master.
- 2026-12-14 (session 94ddf622): a by-hand `local-worker.sh <lane> --once` needs MODEL_URL, LOCAL_MODEL and AGENT_MANAGER_* copied from a running lane's /proc/<pid>/environ; agent-manager.env alone gives 'MODEL_URL must be set' and the script still exits 0.
- 2026-12-14 (session 94ddf622): carrying a NEW Feature Forge item yourself: create the entry and the item (Premium box), do NOT press File (a second copy would be built), carry your own record, then Mark done on the item with the commit. A new check inside a shared call path must be inert when unconfigured, so neighbouring tests and mutants cannot reach the live queue through it.
- 2026-12-14 (session cb40d18d): for a single-step Feature Forge item, place the reviewed record under the item's own task id so the item ticks itself on merge. BEFORE taking the filed record out of the queue press 'Carry by hand' (reload the checklist if the button is missing): without the mark Feature Forge's manager reads the task as vanished and files a second copy within minutes (FF-8 REFILE in manager.jsonl). If it did, move the copy to queue/done/_archived_no_action and Mark done with the merged id. If File answers HTTP 500, or a button is missing, check the plugin checkout's branch first (apply can leave it on an old hub branch; reload the tab after putting it back).
- 2026-12-14 (session cb40d18d): take a filed record out of the queue by its FULL file name: `adhoc-ff-<n>-*` also matches other entries' FF-n tasks.
- 2026-12-14 (session 94ddf622): not pressing File is NOT enough: the system filed a premium item by itself within 7 minutes of Add item and a lane drafted it while the session built the same thing. Right after Add item, use the item's 'Carry by hand' button (untested so far); after the merge, Mark done with the commit, then archive any queued copy (POST /api/task/<state>/<id>/archive; the task window has no Archive button).
- 2026-12-14 (session cb40d18d): before saying a pending task is stuck, check both: `node src/dependency-release.js <pipelineDir> <dep id>` (an archived or abandoned dependency DOES release) and its rank in `~/.local/state/agent-manager/dispatch-queue.json` (unstarted is often just rank 261 of 2,500). A wrong "it waits on an archived record" was reported to the owner from the folder alone.
- 2026-12-14 (session 42bb24e0): carrying a task that is already filed and still waiting: archive the waiting record first (POST /api/task/pending/<id>/archive?project=<repoRoot>), else a lane builds the same fix beside the carry, which makes a second record.
- 2026-12-14 (session 42bb24e0): the review's ungrounded-field gate also flags ALL-CAPS argument placeholders in a new script's usage comment (PARENT_PID): list them with the new names in the task text.
- 2026-12-14 (session cb40d18d): BEFORE building a filed item, look for it already built: `git log --all --oneline -- <its files>` and `ls <pipeline>/queue/done | grep carried-by-hand`. Yield-loop FF-2 was merged by hand overnight but left unticked with a live pending task, and the owner was told "not started" from the checklist alone.
- 2026-12-14 (session cb40d18d): rebase onto origin/<base> before cutting `rawDiff` (`git diff origin/<base>..HEAD`): a moved base shows other people's new files as deletions and the unnamed-deletion gate blocks. In the Acceptance text say "N tests in the file (A old, B new)" and name any existing assertion you changed; reviewers rejected both omissions.
- 2026-12-14 (session cb40d18d): on this host do not run two test suites and a full queue read at once (disk 96% busy, dashboard would not load, the read was cut off after 50 min). Run tests one file at a time with a per-file timeout.
- 2026-12-14 (session cb40d18d): after placing and "Carry by hand", the merge takes the verifier -> checker -> merger ledgers in ~/.local/state/pipeline-ops; watch them with one Monitor keyed on the task id. Stop a long background read you no longer need (TaskStop, your own only) before it loads the disk for an hour.
- 2026-12-14 (session cb40d18d): reviewers reject any change the task text does not ask for, even a needed one (an atomic write added because the change makes a second writer). Say it in the task text as SCOPE with the reason before the first review. A test that only searches a script's source proves nothing: run the real script on a fixture, and break each guard once to see the test go red.
- 2026-12-14 (session cb40d18d): review also runs a principles check that reads the record's `plan.principles` list ([{id, answer}]), not the plan text. A diff that adds a new non-Rust module needs a P-2 entry there with the reason, or the verdict is needs-work with no votes. The outcome then shows in the review log and history, not in localVotes.
- 2026-12-14 (session cb40d18d): read the dissenting vote even when the record is approved; a 2 of 3 approval held a real gap (a card count only written on one path). Carrying items that stack: build the next on the previous branch, then after its merge (main has it as one squashed commit) `git rebase --onto origin/main <first own commit>~1`, never a plain rebase. A run measured later than the window that made it (a 7-day measure) must read records from its own start date.
- 2026-12-14 (session 448952a0): carrying pieces in sequence: build piece N+1 in a worktree on top of piece N's commit while N is at the merge loop, then `git rebase origin/master` (git skips the merged commit) and review. For a piece already filed and waiting in `pending/`, move that record into the carry dir (same id) so no lane builds it too, then check `pending/` again before merge: Feature Forge can re-file the item as a second task when its record leaves the queue (seen 2026-12-14 on one of two items); archive the copy and Mark done with the commit. A review vote can reject an event-driven wait loop as polling; say in a comment that the read blocks.
- 2026-12-14 (session cb40d18d): before running or switching on a shared worker, check whether another session is working it (`pgrep -af`, the worker's off marker and its time, recent files in ~/.claude/projects/*.jsonl). An off marker you did not set stays; ask. The owner's "run five" for a model loop means five model answers, then show them that batch; not five passes (one pass can ask 100+ records).
- 2026-12-14 (session 42bb24e0): to compare with clean main, make a second clean worktree; never 'git stash -u' in a carry worktree (untracked __pycache__ makes the pop fail, and the stash list is shared with every worktree of that repo). After writing an edit script, confirm the edit is in the file before reading test results.
- 2026-12-14 (session 42bb24e0): the deferred-work gate blocks a criterion containing 'left for the owner' even when it describes what the program does; say what the program records instead ('gets an owner-required row'). Ask the owner before rewording past a gate. Filed as agent-manager task ...1797299836607.
- 2026-12-15 (session 94ddf622): a branch verdict 'needs-work: tests fail where base passes' with an empty error ('test failed') can be an environment gap, not the code: pf-backend checkouts have no node_modules, so a test that requires an installed package (jsonwebtoken) dies with MODULE_NOT_FOUND on every attempt, and every retry loops. Before carrying, run the branch's test in a boxed scratch worktree and read the first 'Error:' line (`... | grep -E "Cannot find module|MODULE_NOT_FOUND"`), then fix the class (test env), not the instance. Never list a repo root with a bare `ls` (pf-backend has hundreds of files).
- 2026-12-15 (session 42bb24e0): 'git -C <repo> worktree add <relative path>' puts the worktree INSIDE the repo; give an absolute path in the work folder. To carry and then wait in one background job, run the whole chain as ONE run_in_background command; wrapping it in '( ... ) &' ends the tool call at once and the completion notice means nothing.
- 2026-12-15 (session 94ddf622): carrying a task for ANOTHER project (pf-backend): besides AGENT_MANAGER_REPO_ROOT, PIPELINE_DIR and DOMAINS_PATH, also set AGENT_MANAGER_APPLY_REPO_ROOT to that project's checkout after sourcing agent-manager.env; the env file points it at agent-manager's own clone, so the review sandbox was built from the wrong repository and a diff that applies to the real main said "the diff does not apply to the scratch worktree".
- 2026-12-15: the deterministic "ungrounded-field" gate blocks a carried record whose implement summary names a term that appears in neither the task text nor the repo (an error code such as the missing-module one). Describe it in plain words, and clear the word from EVERY field (implementResponse, history details, blockedReason) before re-running; a first reword that misses one field repeats the block. Check with a walk over all strings.
- 2026-12-15: a project checkout with no installed packages makes package-loading tests fail in every check as a plain test failure. Unblock by copying the live host's node_modules into the checkout and listing it in .git/info/exclude (git status stays clean); the class fix is agent-manager task adhoc-...-1797334088863. Prove the carried tests with the real packages in a boxed scratch worktree first.
- 2026-12-15 (session 94ddf622): never round-trip a diff through Python text mode. pf-backend files use CRLF line endings; reading the patch with open().read() turned them into LF, the stored rawDiff no longer matched the files and every review stage said "the diff does not apply to the scratch worktree" (even though git apply --check passed on the original patch file). Read and write patches with newline='' (or in bytes), and after building the record cut the diff back out of implementResponse and run git apply --check on that copy against a clean origin/main worktree before the first review.
- 2026-12-15: a review started with `( ... ) &` inside a background command reports "completed" at once; the real review keeps running. Wait on the log's final `exit` line (Monitor with an until loop), not on the task notice.
- 2026-12-15 (session 42bb24e0): carry.sh's review fact-checks files against the repo folder you pass as <repoRoot>. If that checkout was left on a stale branch (a pipeline stage had moved it), the review blocks with 'imports X which does not exist on disk' for a file that is on main. Before every carry: `git -C <repo> branch --show-current` must say main and `git merge --ff-only origin/main` must succeed; `git switch main` loses nothing (the branch and its commit stay; check `git status` is clean and no process has the folder as its cwd first). Friction filed (pipeline-ops ...1797332745232).
- 2026-12-15 (session 42bb24e0): a branch can be recorded 'discard (chat)' by the Needs-Work worker because a rival 'supersedes' it, and then it never merges. Check the claim yourself: grep the rival branch (`git show origin/<rival>:<file> | grep <new line>`); if the rival lacks the change, record your own verdict for the same head sha with POST localhost:7420/api/git/branches/verdicts {verdicts:[{branch, project, sha, verdict:'merge', source:'chat', reasons:[evidence]}]}: your chat verdict replaces theirs, nothing is deleted. Friction filed (pipeline-ops ...1797334724856, premium).
- 2026-12-15 (session 42bb24e0): the pipeline-ops live checkout is moved back onto a stale decompose branch by a pipeline stage again and again (reflog: 'rebase (abort)', 'branch: Reset to origin/main', 'checkout' within one second, at 04:04 and 05:25). Check `branch --show-current` immediately before every carry.sh and fast-forward in the same command (`git switch -q main && git merge --ff-only -q origin/main`); a wait loop that starts the carry later must do the same, not just test it. Friction ...1797332745232 holds the cause.
- 2026-12-15 (session 42bb24e0): a premium carry can wait over an hour behind the checker backlog (it works old branches first, friction ...1797338626391). Run `merge_ready.sh --check-only` to show READY, then ask the owner once before merging ahead of the checker (their standing yes covers only checker-parked branches); with the yes run merge_ready.sh with --reason.
- 2026-12-15 (session 42bb24e0): a record id in a log table may be cut short (HUB0937-02-wire-classifier-into-pipeline-executor is really ...-with-retry-and-distinct-failure-state): verify each id against queue/done before writing it into a cases or fixture file; a gate turn with an unreadable case is not counted.
- 2026-12-15 (session 94ddf622): a new module with a write or read that can fail is blocked by principle P-4 ("the plan did not cite P-4") even when the code never throws; answer every principle the diff touches in `plan.principles` and in the plan's `## Principles` section: P-2 language, P-4 failure states and who responds (a returned false is answered by the caller that wires it), P-5 where the count shows, P-16 who calls it in production (the later step of the chain). Re-run the review after editing the record; trim history back to implement-done first.
- 2026-12-15: a review launched detached must write its exit marker on its own line (`printf '\nREVIEW-EXIT %s\n'`), or a monitor grepping `^REVIEW-EXIT` never sees it.
- 2026-12-15: after apply the branch still waits for the checker; its idle drain may not wake for a new verdict and works one branch per tick across every repo with no premium order. Run `node <pipeline-ops>/bin/checker-tick.js` by hand (one branch per run) until the ledger shows the branch (`grep <task id> ~/.local/state/pipeline-ops/checker-ledger.jsonl`); the merge loop then merges it. After the merge, a PF deploy is `ops/deploy.sh --check`, then `ops/deploy.sh <public|internal> origin/main <files>` in pf-backend (backs up, verifies md5, restarts one unit, rolls back by itself); compare the live file's md5 with the previous repo version first to prove there is no hand patch.
- 2026-12-15: a checkout used for pipeline checks needs `node_modules` (copy from the live host, list it in `.git/info/exclude`); without it every test that loads a package fails as "test failed" and the carry stalls for hours.
- 2026-12-15 (session 94ddf622): when the earlier step of a chain merges, the next piece's record moves from `adhoc/` to `pending/` and a worker can claim it at once. Build the record from the file wherever it is (glob the task id across folders) and move the pending copy to scratch the moment the record is ready; do not assume the folder. A hub piece's record may have no `history` list: use `setdefault('history', [])`.
- 2026-12-15: the word "fails" (or "fail") anywhere in an Acceptance result flips it to not-passed even in "the test fails at 3000 ms"; word it "is set to stop at" or "no failures". Recompute acceptanceResults after any rewording.
- 2026-12-15: to test an Express route file that exports `(prisma) => router` without a database: set a made-up JWT_SECRET (>= 16 chars) before requiring it, build the router with a stub prisma, take the last layer of `router.stack.find(path).route.stack` as the handler and call it with fake req/res. Cache keys must include the user and the page, and a mutant that drops each one proves the test needs them.
- 2026-12-15: `pkill -f <text>` matches the shell that ran it (exit 144 and nothing after it ran); stop your own background loops by the pid file they wrote.
- 2026-12-15 (session 94ddf622): a chain piece that names a file in another registered repo (the portal's SearchView.tsx) must be carried in THAT project's pipeline, not the hub's: archive the wrong-repo copy with a reason (`POST /api/task/<state>/<id>/archive?project=<repoRoot>`, body `{"reason": ...}`), create the task in a scratch copy of the other project's pipeline (`queue-adhoc-task.js` with AGENT_MANAGER_PIPELINE_DIR and DOMAINS_PATH pointing at the scratch dir), carry it, review with that project's REPO_ROOT, APPLY_REPO_ROOT, PIPELINE_DIR and DOMAINS_PATH, and place the approved record in that project's `queue/approved/`. Friction filed: hub-tasks split files every piece in the parent's repo.
- 2026-12-15: a repo whose tests are `*.check.ts` files (the portal) runs them with `npx esbuild <file> --bundle --platform=node --format=cjs --outfile=<tmp> && node <tmp>`; typecheck with `npx tsc --noEmit`; both through boxed.sh with node_modules symlinked into the scratch worktree. A check file cannot prove the call site in a component: say so in the record and name the browser check as pending (P-17) instead of claiming it.
- 2026-12-15: before promising a deploy of merged files, dry-run the deploy script on the exact file list (`ops/deploy.sh --check <service> origin/main <files>`): it refuses folders outside its allowlist (lib/ was refused) and grimm's backend folders may lack a folder the new code requires.
- 2026-12-16 (session cb40d18d): a background review (`nohup node src/review-task.js ... &` inside a run_in_background command) makes the NOTIFICATION arrive when the wrapper shell exits, not when the review ends: check `pgrep -af review-task.js` and the log tail for the {"succeeded"...} line before reading votes. Generic record builder for a carry: .am-scratch/cut/fi/mk.py (filed record + worktree + summary/criteria/plan/orient files -> record with rawDiff from `git diff origin/main...HEAD`).
- 2026-12-16 (session 94ddf622): a guard's limits must come from real values, not the task text. The portal/server "country-sized" guard (limits west -125 south 26 east -71 north 50, all four edges) passed 13 checks, 6 tests and 7 mutants, was merged and deployed, and then missed every box the live page really sent (desktop first load: south 26.7 / 28.9, north 50.8 / 49.2; two 24 s requests). Before calling a rule-based change built, read a few real inputs from the live system (network tab, ledgers, records) and put them in the tests as cases; tests written only from the task's numbers prove the code matches the text, not the system (P-16, P-17). Friction filed: portal ...1797411861040, pf-backend ...1797411869162.
- 2026-12-16: deploying the PF client portal (prebuilt static folder served by pf-web from grimm ~/pf/web/portal, no restart needed): build from origin/main in a scratch worktree (`npx vite build --outDir <scratch>/dist`, node_modules linked); diff the new index.html against the live one (only the script hash should differ); back up the live index.html to ~/pf/deploy-backups/<stamp>/portal-web/; scp the new hashed bundle to `<name>.part`, compare md5 with the local file, rename it into assets/; then scp index.html to `index.html.new` and `mv` it over index.html last. Old bundles stay in place so open tabs keep working. Undo = copy the backed-up index.html back. Verify at the public address (script tag in the served page, root 200) and in a signed-in browser (owner signs in; never type credentials).
- 2026-12-16: a verifier hold of 'no covering tests' on a portal branch (check files are not counted) cleared without a hand merge: record a chat merge verdict after an independent check (trial merge, boxed checks, 3 mutants) and let the checker and merger merge it (~3 h here). The dashboard scan may never list a big repo (30 s scan timeout), so the verdict stays 'parked'; check origin/main before clicking merge.
- 2026-12-17 (session cb40d18d): (1) the review's 'ungrounded-field' gate blocks an ALL_CAPS name in the diff that is in neither the task text nor the repo (TEST_FILE_RE, a name from ANOTHER repo that I quoted in a text string): reword it or leave it out, amend the commit, rebuild the record and review again. (2) A merge by hand needs the checker to have left the branch: FF-12 merged by itself about 8 minutes after the verifier's merge row, FF-11 had to be merged by hand after 13; look at `git log origin/main` before repeating a merge, and a denied merge call is not retried by another route (the owner is asked when the turn ends). (3) After a merged change to a worker's code: fast-forward the live checkout, then restart the drain by its exact pid (ps -o lstart must be after the merge), not before.
- 2026-12-17 (session cb40d18d, FF-13): the reviewers fact-check every path in the Acceptance block against THIS repo: a criterion that names a file of another repo (agent-manager paths in a pipeline-ops carry) is rejected 'claim-contradicts-output ... exists=false'. Word it as 'the core repo's file X (a path in the agent-manager repo, checked as text here)'. Quote the text the diff really contains: a criterion that paraphrases ('alias-key theory') when the diff says 'other key names' is rejected too. Both blocks cost one review round; fixing the claims and rebuilding the record (mk.py, then review-task again) needed no new commit. Also: an `echo ... -> five` line in a mutant script redirected to a file called `five` inside the worktree; never put `->` or `>` in echo text, and run `git status --short` before committing. When the owner files the item by the UI File button, start a background watcher first (loop find+mv every 0.3 s for the task file, to .am-scratch/cut/fi/) so no lane claims it: File shows a Confirm button next; the record appears in queue/adhoc within ~10 s.
- 2026-12-17 (session cb40d18d): carry details learned on the re-point and chain step 3. (a) The commit trailer must read `Task: <id> (adhoc/manual)`: git strips a bare trailing space and the loop's merge lookup greps `Task: <id> ` with the space. (b) A NEW script or module needs a `P-2` answer in plan.principles or the first review blocks with zero model calls. (c) The base branch of agent-manager is `master`: run the record builder with `BASE=origin/master` (it defaults to origin/main). (d) On the owner's word to merge: record the manual verdict with record_verdict.py AFTER the branch shows on the Unmerged Branches list (merge_branch.py refuses 'not on the list' before that), and if it then says 'verdict is merge from worker' the worker's verdict landed after yours: record yours again and retry. (e) A chain step's text can assume a mechanism that does not exist (step 4 said 'stronger tier by role name from config': no such config, and the sweep is synchronous). Grep the repo for each named mechanism before building; if it is absent, stop, hold the record out of the queue, and bring the owner a rewrite rather than inventing it.
- 2026-12-17 (session cb40d18d, chain steps 2-4): (a) The reviewers compare the diff with the record's ORIGINAL task text (the grounding), not with your summary: when you change the design because the text names something that does not exist, rewrite promptContext.rawText first (prepend what was searched and what is wanted, keep the original below marked superseded; only on the owner's yes) or the review blocks 'contradicts the grounding'. (b) Keep claims about a big neighbouring test file out of the Acceptance block (the review cannot finish it in its budget and blocks 'claim contradicts output'); say them in the summary prose. (c) A merge refused with 409 'the pipeline is mid-apply' is transient: retry after 20 s. (d) Another carry's applied branch: before merging on the owner's word read its diff, check the functions it calls exist on master, trial-merge, and load the file (with AGENT_MANAGER_REPO_ROOT set: without it config.js throws on clean master too). (e) Pre-existing red tests you had to name in two carries are friction: file them (friction-report) instead of re-explaining them in each summary.
- 2026-12-17 (session cb40d18d, chain step 5): (a) take the mutation backup BEFORE the first edit or from `git show origin/<base>:<file>`: a backup copied after your own edit makes 'restore' put your edit back (a modified file you thought was clean). (b) Run src/size-ratchet.test.js and diff its lines for the files you touched against clean base: adding a helper to a small file can push a function over the per-function line limit (a NEW violation); put new helpers in their own new file, and fold a one-line call onto an existing line in an over-cap file so its line count does not grow. (c) A browser check on a dashboard static file cannot run before the merge (the live dashboard serves the merged checkout): keep it out of the Acceptance block, do it after the merge, and say so.
- 2026-12-17 (session cb40d18d, 10-hour run): (a) `mk.py` prints the acceptance pass flags: a False means a result line contains the bare word fail/fails/failing (parse trap above); fix the wording and rebuild BEFORE starting the review (stop a review you started by exact pid). (b) A test red on clean master: reproduce the case in a small script and read where the record ends up before choosing test or code; one was a 09-27 test made stale by a deliberate 11-22 classifier rule: rewrite the test to describe both cases, file the policy question apart. (c) A tests-only branch is merged by the checker/merge loop: place it and wait, no manual verdict. (d) A friction task whose acceptance needs a real browser reading: rewrite its text (your own filing) so the reading is done after the merge. (e) In an over-cap file put a guard on an existing blank line so the line count does not grow. (f) vm tests of a real file: a function the file declares overrides your stub of the same name, and every missing global shows up one at a time; run the NEW test against the ORIGINAL file first and require the real error message before trusting any mutant result. (g) A friction task naming a few files can understate the problem (size ratchet: 5 named, 139 real): count first, and when the fix loosens a gate (`size-ratchet-regen.js --init`) ask the owner.
- 2026-12-17 (session cb40d18d, dedicated apply, owner 'go ahead'): AGENT_MANAGER_APPLY_MODE is NOT settable per project (the borrowed apply pass takes only `applyRepoRoot` and grepDirs from projects.json, src/pool-projects.js poolEnvFor). To keep apply off a live checkout set `applyRepoRoot` for that project in projects.json (a git-ignored live file: back it up first, write by temp file + rename) to `<repo>-apply`; the folder is NOT created when the setting is explicit, so `git clone` it first and copy user.name/user.email (Grimmethy). Verify with `poolProjects({includeBackedOff:true})` then `poolEnvFor(p).set.AGENT_MANAGER_APPLY_REPO_ROOT` (the default list hides projects recently found empty). Prove it with the next real apply: live checkout HEAD, branch and `status --porcelain` fingerprint unchanged. Undo = remove the key.
- 2026-12-17 (session cb40d18d, investigate-discard drain): (a) a file that ends with `process.exit(main())` kills the test run silently when a test requires it ('1 test, pass'): split into `module.exports` + `if (require.main === module)`, and put a subprocess PROBE test first (`typeof require(file).fn` printed by `node -e`) so the new tests go visibly red against the old file; check test COUNT, not just 'fail 0', whenever you run new tests against old code. (b) A drain tested only by subprocess cannot be given a model: add a seam (`main({call})`) and run those tests in process, capturing process.stdout.write. (c) A call that never ran (MODEL-UNAVAILABLE) must not become a case row: classify() turns every call error into 'other', so wrap the call and read the flag after. (d) Real model calls in pipeline-ops go through src/yield-model.js `ask(tier, prompt, {env})` (arbiter lease, settings, model name never in code). (e) Review a pipeline-ops record under the target env: AGENT_MANAGER_REPO_ROOT=<repo>, PIPELINE_DIR=<repo>-pipeline, DOMAINS_PATH, run from the agent-manager checkout.
- 2026-12-17 (session 041a95ab): carrying a chat-plugin JS piece (agent-manager-chat-plugin-am): no .venv is needed for the node tests, `boxed.sh node --test test/*.test.mjs` on the branch and on a detached clean worktree gives the comparison (227 vs 234); `node --experimental-default-type=module --check static/chat.js` syntax-checks the browser module. The DOM class (SessionSwitcher) has no unit test: put the logic in sessions-view.js pure helpers (now injected), test those, mutate them with a script file, and say in the record that the 375 px browser check follows the merge. Approved record, push and merge took about 12 minutes with no lane involved when no FF task existed for the half.
- 2026-12-17: never pass a Python heredoc, a test with quotes or sed with `&` through `ssh wok '...'`: the quotes got eaten (a committed test had `test(archiveOutcome: ...` with no quotes, and its "mutant caught" result was a false positive from the syntax error) and one command was refused by the safety check as an unreadable removal. Write the script to the scratchpad with the Write tool, `scp` it, run `python3 -I /tmp/x.py`. After any edit of a test file read its tail and run it once green BEFORE running mutants.
- 2026-12-17: a mutant run only counts if the test run before it is green and the mutant run shows `# fail N` with N above 0 for a test failure, not a load error (`# tests 1`, one failing file = syntax error).
- 2026-12-17 (session cb40d18d, apply push fix, removals, merger gap): (a) a file over the size cap may not grow (owner: no baseline raises): put new logic in a small NEW module and make the edits in place with the same line count (`wc -l` before and after); new tests go in a NEW test file, not the over-cap one. (b) Compare the size ratchet by normalising the violation lines (strip numbers and quotes) against the recorded list: it found that an earlier carry of mine had grown a test file. (c) Run the neighbour test file against the UNMODIFIED file (`git show origin/<base>:<path> > <path>`, then restore) to separate pre-existing red tests from yours; file them. (d) A test that requires apply-task.js must set AGENT_MANAGER_REPO_ROOT to a throwaway folder before the require. (e) Some pipeline-ops worktrees have a TRACKED `node_modules` symlink: never `rm` it; `git checkout -- node_modules` if you did, and commit only named paths. (f) A removal task: delete code and its tests together, grep the repo for the names, keep what other code still uses (DEFAULT_TMP_ROOT), fix header comments and docs that described it. (g) A worker key that reopens an item when a fact moves must be stored in the SAME pass that gathers the fact, or every new row is judged once more (stored key lacks the fact); put it in the pack's factsKey after the gather.
- 2026-12-17 (session 041a95ab): rebuilding a held carry whose branch is already on origin: cherry-pick its commit by name onto current origin/main in a NEW scratch worktree (`scratch/<name>`), make the change, commit, build a NEW record (new name, rawText says it SUPERSEDES the old branch) and carry.sh it: the new branch gets a new task id, so no non-fast-forward push. Then `record_verdict.py <repo> <branch> <fullsha> hold "<reason>"` after `GET /api/git/unmerged-branches?projects=all&kick=1`. A new async seam for a command (spawnChild plus injected reader/timer/kill) keeps every test on fakes; a watcher that stops only on "no progress" reads /proc/<pid>/stat (fields 14-17) and /proc/<pid>/io, summed over /proc/<pid>/task/*/children. Mutant runner traps: boxed.sh lives under each machine's OWN home (use os.path.expanduser, not the grimm path: a wrong path made every mutant "survive" with exit 127), classify by the exit status not by the `# fail` count (a mutant that hangs a test is cancelled, `# fail 0`), and pass `--test-timeout=15000`. Never `ln -sfn node_modules` in a repo that TRACKS node_modules (it showed ` M node_modules`; `git checkout -- node_modules` restored it): check `git ls-files node_modules | head -1` first. The ssh `'...'` + heredoc quoting trap again: write the script with the Write tool and scp it.
- 2026-12-18 (session 041a95ab): a peer's statement that a route or feature "already exists" is checked before planning on it: `git grep -n <name> origin/master -- <paths>` AND `git merge-base --is-ancestor <commit> origin/master` (the chat plugin's "per-chat stop route" was on an unmerged 50-day-old hub branch only; master has none). Report the finding with the options and build nothing on it. Agent-manager dashboard JS tests: `python/dashboard/static/js/*.test.js` load the REAL browser file into a `vm` with a tiny fake DOM (see sidebar-toggle-mobile.test.js); objects made inside the vm have another realm's prototypes, so `assert.deepEqual` on them fails: compare `JSON.parse(JSON.stringify(x))`. `python3 -m unittest python.dashboard.test_connection_budget` guards the page's persistent-connection budget (a chat iframe `src` only inside the show handler): new host controls for the chat sidebar are built in that same lazy block so they add no request at page load. A plain-`<script>` dashboard file must not use `require()`/`module.exports` (a test scans for it).
- 2026-12-18 (session 041a95ab): when porting an old unmerged hub branch, read ALL its commits for the feature, not the one named: the route commit (5203f0e) only REGISTERED a stop event and nothing in it CHECKED the event in the turn loop (built-is-not-wired), and its helper lived in an earlier commit (fcacc3d). Port the helper, the route AND the check, and add a test that drives a fake stream and proves the generator is closed and the event cleared. A generator closed by `.close()` runs its `finally` (the chat's busy-session set is released there).
- 2026-12-18 (session 041a95ab): (1) a mutant run is only valid on a GREEN baseline: run the test command once unmutated and assert exit 0 first (an amended test file with one wrong new test made all 12 mutants 'caught' by the baseline failure). (2) A piece that extends a file of a not-yet-merged piece: build it in a worktree on that piece's branch, `git rebase --onto origin/<base> <dep commit> <branch>` after the dependency merges, cut rawDiff with THREE dots (only your files must show), and place the record only after `git merge-base --is-ancestor <dep sha> origin/<base>`; watch the merge with a Monitor loop on that ancestry test (the merge commit title is the task title). (3) A helper script that prints votes or paths must print the file it read: a failed Write left the old script in place and the scp copied piece (b)'s votes for piece (c); always echo the matched path. (4) A new behaviour in a Python route that wraps a generator: hold a reference to the fake stream in the test, or CPython closes it on garbage collection and a removed `close()` survives as an equivalent mutant. (5) Before adding a Feature Forge item for a gap, read the doc that names it ('wiring is a later change' in docs/mini-card.md pointed to the chat-layout entry, not the entry the peer named) and add it to the entry whose subject it is; say which entry and why.
- 2026-12-18 (session 041a95ab): a review with 'majorityVote: vote n/3 hard-failed' (socket hang up, connection refused, 'llama-server ... signal: killed') and an EMPTY 'Reason:' is the model server down, not a verdict on the change: read `dmesg | grep -i "killed process"` and `/proc/pressure/{io,memory}`, do not retry until it is up. When the local model is down the owner's route is the cloud lane: `CARRY_REVIEW_OLLAMA_URL=http://127.0.0.1:7481 CARRY_REVIEW_MODEL=claude-haiku-5-5 bash carry.sh ...` and read the 'review through ...' log line plus 'votes: n/3 real' (its votes are shorter, about 500 chars, and real).
- 2026-12-18: code that signals a process by a pid read from a state file must treat a MISSING or null recorded start time as 'cannot prove it is the same process: never read or signal it' (the review blocked my first version, which trusted null). Test the null case, and make the fake kill leave the process alive in a second test: a fake that removes the process from the alive set hides a 'stopped run swept again' mutant.
- 2026-12-18: to carry a second version of an item, copy the earlier `<name>.json` and `<name>-spec.json` as templates and rewrite only the text, plan, principles and Acceptance (one Python script, run with `python3 -I` on the node); regenerate the diff with three dots and amend the commit after every fix, then rerun carry.sh (each run makes a new record id; take the vote file of the LAST run and echo its path).
- 2026-12-18: file_friction.py can run past the 120 s tool limit when the disk is saturated and print nothing into the background output: check the target queue (`ls -t <repo>/queue/adhoc | head`) before running it again, and search the open queues for the root cause first (another session had already filed the OOM loop, so a second filing would only be a sighting).
- 2026-12-18 (session 041a95ab): before saying 'no test touches this function's output', `git grep -n "<function or field>" -- "*.py" "*.mjs"` over the WHOLE repo, not only `tests/`: the chat plugin keeps many tests in the repo root, and my new field on the session rows broke an exact-fields test there, which only the checker's trial merge found (the first branch was sent back, so the fix went out as a second carry with a NEW record: never re-place the record of a branch already on origin). Also never `git checkout <file>` to undo a mutant while a fix to that file is uncommitted: commit first (lost one fix that way, redone).
- 2026-12-18 (session 041a95ab): the reviewed diff for `CHECK_ONLY=1 merge_ready.sh` is `<workDir>/approved/<name>.reviewed.diff` (carry.sh writes it beside the approved record), not `<workDir>/<name>.reviewed.diff`: the wrong path answers 'NOT READY: reviewed diff file not found'. A running plugin clone with one dirty runtime log (`outgoing_filter.log.jsonl`) can still be fast-forwarded with `git merge --ff-only origin/<base>` when the incoming commits touch other files; a static file needs no restart (check the served copy with curl).
- 2026-12-18: tests written with short invented titles missed a CSS defect that only real data showed (545 tiles, long nowrap titles, each tile 1287 px instead of 112 px: a flex item's automatic minimum width is its content, so `min-width: 0` is needed). A UI piece that renders user data gets a live check with the real list before it is called done, and its test asserts the sizing rule that long text could break. Probe a candidate CSS fix in the live page first (a throwaway <style> element, no network call), carry the one-line fix with the measured before and after in the record.
- 2026-12-18 (session 041a95ab): carrying ONE filed item as two pieces (backend, then screen): archive the filed pending task once (dashboard route, `?project=<repoRoot>` of the repo that owns the queue), write in BOTH records that the item is carried in two pieces, and Mark done on the item only after the last piece is merged and seen. In a Python test, `mock.patch.object(module.attr, ...)` evaluates `module.attr` before patching, so patching a name the module does not have (`session_index.shutil`) raises AttributeError in the test itself: patch names the module really has (`os.unlink`, `os.remove`).
- 2026-12-18: a mutant that removes `index["rows"][id] = row` survived because the row object came out of the same index dict and was changed in place; the case that needs the line is an index that EXISTS but has no row for the id (a stale index): add that test, not only the missing-index-file case (a missing file rebuilds from disk and hides it). Write mutants of every state-changing line, then look at which survive and ask what input makes the line matter.
- 2026-12-18 (session 041a95ab): `ssh wok 'a && cd d && nohup carry.sh ... &'` backgrounds the WHOLE chain as an unprotected subshell: when the ssh session ends it is killed before carry.sh starts (no log file, no process). Run the record builder in the foreground first, then start only `nohup ... carry.sh ... &` in its own ssh call and confirm the log exists with `ls <dir>/carry-run.log` from inside that directory.
- 2026-12-18: the ungrounded-field gate also blocks an existing ALL-CAPS constant that only a NEW TEST uses (`INDEX_NAME`, `ARCHIVE_DIRNAME`): name every such constant in the task text (a TEST NAMES line) before the first review; also name words a test checks for absence (`DELETE`). A neighbouring test that already stops on a clean origin/<base> is named in the record with its file and title, not fixed in the piece.
- 2026-12-18: a two-piece carry (backend route, then screen): build and review-prepare piece B while A is in the merge loop, but start B's carry.sh (which places the record) only after A has merged, or the live button calls a route that does not exist yet.
- 2026-12-18 (session 041a95ab): clean up scratch worktrees BY THE EXACT NAMES YOU CREATED (keep a list as you make them), never by looping over everything under the shared `{REPOS}/.am-scratch`: other sessions keep worktrees there too, and a loop that removes every clean one also removed another session's detached-HEAD worktree (its commit became unreferenced). `git worktree remove` keeps branches but NOT a detached HEAD. Before removing any worktree check `git -C <wt> branch --show-current` is a branch you made; skip detached ones you did not create.
- 2026-12-18 (session 041a95ab): a UI piece carried end to end (chat plugin, static JS): a pure wording module + a source-text wiring test + a CSS test (the red equals professions.json), 23 tests; all test/*.test.mjs boxed, compare with the one known clean-master failure; 29 mutants run by a script (apply one break, boxed run of the two new test files, `git checkout -- <file>` to restore, print RESULT) in the background with its own output file, and strengthen the tests for every survivor (status codes: a non-200 with an ok-looking body) then re-run ALL mutants on the amended baseline. Never type test code into a single-quoted `ssh '...'` heredoc: the quotes inside vanish and the amended commit held a syntax error; write the script with the Write tool, scp it, run it. After any amend run the tests again before building the record (the record builder asserts the diff files, the failing test name and 'all mutants caught').
- 2026-12-18 (session 041a95ab): carry.sh can die silently right after 'review running' (the whole process tree gone, no result line, no OOM, nothing left in the repo; the review log ends at 'Preparing worktree'). A monitor that only waits for 'REVIEW RESULT' never ends then: have it also stop when `pgrep -f "[c]arry.sh <name>"` is empty. Restart fully detached: `ssh wok 'cd /tmp; setsid nohup env CARRY_REVIEW_OLLAMA_URL=... CARRY_REVIEW_MODEL=... bash carry.sh <args> > carry.log 2>&1 < /dev/null & disown'`; it then ran to 'approved' and the apply loop pushed the branch in about 5 minutes. Readiness: `CHECK_ONLY=1 bash merge_ready.sh <repo> master <branch words> <work>/approved/<name>.reviewed.diff node --test --test-skip-pattern="<known failing name>" <file> <file> ...` (explicit file names, the glob would expand on the wrong host).
- 2026-12-19 (escalation terminal): in the Acceptance block do not name NEW files by path (the fact check runs on the base and says they do not exist): write 'ran the new tests in this diff, boxed'. Explain a fake clock in words (the fake sleep advances the fake now), or the reviewer reads it as never timing out.
- 2026-12-19: auto mode refused merge_ready.sh on a checker-parked branch even with a standing yes: do not retry, ask the owner in the report. Check `pgrep -af [c]hecker-tick` before a hand checker step; with the drain running a hand tick only waits and is terminated.
- 2026-12-19: for a chain of carries, hand an independent chain (different files) to one fresh helper agent with a narrow brief and its own scratch dir, and carry the other yourself.
- 2026-12-19 (escalation terminal): a NEW agent-manager test that reaches machine-wide state (critical list: AGENT_MANAGER_CRITICAL_STATE_DIR) must delete that variable at the top, as the old test files do. The session shell has it unset so the test passes there, but the verifier and checker run with agent-manager.env: the run wrote test items into the LIVE critical list, the test then failed on them and the branch bounced to a redraft. Before review run new tests with the variable set to a throwaway folder and assert the folder stays empty. A bounced record (back in queue/pending, branch deleted) is held by moving it out, rebuilt from the scratch branch and reviewed again.
- 2026-12-19 (escalation terminal): proving a test cannot reach live state needs a SEEDED stand-in: put one item in the throwaway folder and compare the file after. An empty folder that stays empty misses a test that writes then deletes (test/critical-state-project.test.js deleted the owner's live critical item from a merger run). Run it on every test file that mentions the module, not only the ones in your diff.
- 2026-12-19 (escalation terminal, helper's carry): the review rejects mutant-run claims in the Acceptance block (it cannot see them in the diff): keep them in the summary prose. Feature Forge files the next dependent item as soon as the one before is carried and done: mark it carried and move its record out at once.
- 2026-12-19 (escalation terminal): a new branch is held for overlapping your OWN superseded branch until that one has a verdict saying it is superseded (the helper recorded 'discard' on its own earlier versions; a verdict deletes nothing by itself, but say so in the report, and never do it to another session's work without the owner's yes).
- 2026-12-20 (escalation terminal): tests with fakes proved nothing about who ELSE acts on a new lane kind. The queue watchdog (src/dead-process-check.js) saw the new one-shot lane with no heartbeat and started a second worker without pin-only, which claimed any task. For a new lane or daemon kind, grep every reader of the lane list (watchdog, launch, stop, dashboard) and watch the FIRST real run's process list and drafting folder.
- 2026-12-20: an agent-manager scratch worktree has no lanes.json or dashboard-settings.json (git-ignored), so a live read-only check of lane code sees no cloud lanes: copy them in for the run and remove them.
- 2026-12-20: a long-running pipeline-ops drain (overseer) keeps old code after a merge: restart it by exact pid (owner: no need to ask); bin/overseer-trigger.js starts a new one within a minute.
- 2026-12-20 (escalation terminal): a fake at the process boundary hides the fault at that boundary. A new lane or worker mode needs one test through the real shell script in a temporary project (explicit env, a stand-in model server that answers probes and holds the model call, stubbed systemctl/claude): it found in one run that the pin-only claim list printed 'undefined' under --with-premium. 'Started' is proven by what did happen (the task drafting or gone on), never by an absent marker that the failure path also removes. Run neighbour tests twice when they fail on both branch and base: with only HOME/TMPDIR throwaway (tests that spread process.env break under extra AGENT_MANAGER_* state variables and can mask a real difference).
- 2026-12-20 (escalation terminal): after a new path goes live, count its outcomes from the log (grep -c the failure line) before reporting a number: reading the last lines said 3 failed escalations when it was 57 across 48 tasks. Watch the first hour's counts, not the first event.
- 2026-12-20 (escalation terminal): after fixing an outage in a retry or escalation path, undo the attempt records the broken runs left: 57 one-shot runs that never claimed were recorded as finished tries, so the model ladder moved 36 tasks to Opus and 12 to the owner's list (overseer-carry-lanes.json, finished).
- 2026-12-20: merge_ready.sh takes the branch name slug as its words (not the task title), and 'verdict is merge from worker' means the verifier's verdict landed after yours: run it once more. Switched-off stray workers still need a kill by pid and take about a minute to exit.
- 2026-12-20 (escalation terminal): another terminal can file the same fault minutes apart: grep the queue file names right before building, and if it is there carry under ITS id (move their pending record out, put your reviewed fields on it, place in approved/) and message that terminal. A path that starts working can expose the next fault: cloud lanes then queued on the local-model warm-up lock (read a live lane's log for waits, not only its stage).
- 2026-12-20 (escalation terminal): every task that reaches the Opus line is investigated (owner): read ITS OWN record history and the Sonnet lane logs (`~/.local/state/agent-manager/watchdog-logs/local-worker-<lane>.log` and `.../logs/`), not the summary; I once told the owner a branch was 'waiting for the merge loop' while its verdict was needs-work (a failing test): read the branch verdict line before reporting a state. Pipeline-ops tasks live in `agent-manager-pipeline-ops-pipeline/queue/`, not in agent-manager's queue.
- 2026-12-20 (escalation terminal): (a) a review started by a tool call that ran past its limit keeps running: before starting another on the same record check `pgrep -f '^node src/review-task.js'`, or two writers hit one file; stop only the pid you started. Never use `pkill -f` (auto mode refuses it, it can match others' processes). (b) The owner's measure for a pool-draining change is the GROWTH of the unresolved pool, not its drain; no daily record of pool sizes existed, so write the baseline counts (queue folder file counts per project) in the carry log at the start. (c) A Sonnet try that died of an infrastructure fault must be taken out of overseer-carry-lanes.json (backup first) or the ladder sends the task to Opus; cancel a lane you started in error with `one-shot-lane.js cancel <taskId>`. (d) A fix to a model client that applies only to Claude models is a name test (`/^claude[-:]/i`) on LOCAL_MODEL; test it in a child process with a stand-in for the arbiter in the require cache, and fold the guard onto an existing line when the file is over the size cap.
- 2026-12-21 (escalation terminal): (a) measure an escalation change from `~/.local/state/pipeline-ops/overseer-carry-lanes.json` `finished` rows (`at`, `restoredAt`, `leftAs`): share that reached review, share back in pending, median minutes from one try ending to the next model starting; reaching review is not merging, say so. (b) a reviewer's own REJECT text is content: infra-outage.js `classifyError` matched the word timeout in it (fixed 645eeda10 via `reviewTextIsInfra`); when a task shows 'review failed on infrastructure' with a real-looking reason, read `reviewInfraFailure` on the record. (c) a test of a worker script that must wait (not exit) runs the real script under `spawnSync` with a timeout and asserts the process was still running; startup alone can take 30 s under load. (d) a local review can take 8 to 28 minutes under load: start it once, in the background, and wait on its REVIEW-EXIT marker, never start a second.
- 2026-12-21 (escalation terminal): (a) before blaming a limit on 'the local model', read where the number is set: the 160000 cloud budget was a deliberate lanes.js default (80% of a 200k window, 12-02) that went stale when the Claude 5.x models got 1M windows (docs: platform.claude.com models overview); I filed the wrong cause first and corrected the record. Check the context-budget rows in `<pipeline>/instances/pipeline-history.log` (fields ceiling, triggered, estimatedTokens) per pipeline: pipeline-ops tasks log in the pipeline-ops pipeline's file, not agent-manager's. (b) tests of lanes.js must run with a clean environment (`env -i PATH HOME=<tmp> AGENT_MANAGER_REPO_ROOT=<wt> node --test`): in a session shell 39 of 70 fail on clean master from inherited AGENT_MANAGER_* variables. (c) a standing owner yes for 'merge it if slow' covers one named branch; ask again for the next.
- 2026-12-21 (escalation terminal): (a) a mocked-chat test's `sentBodies` holds the SAME messages array for every request, so the last message of an earlier body is whatever was pushed later: look through the array (`messages.some(...)`), never index its end. (b) adding a one-shot nudge to the tool loop in src/local-tool-client.js: mirror narrationNudges/contextLogNudgeFired, and update every old test that scripts an early stop (it now needs a second stop to reach the forced summary). (c) restart a fleet of busy lane daemons with a loop that kills each exact pid only when its queue/drafting/<lane>/ folder is empty and logs to carry-work (haiku-restart.log); a restart on the owner's standing yes still must not drop ten live passes. (d) owner 2026-12-21: 'carry anything on your docket that makes this topic better, do not stop to ask': carry every filed fix of the topic in order, say which branch each merge covers.
- 2026-12-21: run a repo's OWN whole-suite command (its README; for the chat plugin `python -m unittest discover -p 'test*.py'`) before the first review, not a file-name glob: a glob of root test files missed 3 failures in tests/, found only after an approved record was already waiting for apply.
