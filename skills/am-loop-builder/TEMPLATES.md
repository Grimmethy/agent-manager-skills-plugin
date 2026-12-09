# Templates for the Agent Manager loop builder

Fill these from the hand-run loop's own record. Every `<angle>` is a value to replace. The stalled-task worker's real instances: spec `agent-manager-pipeline-ops/docs/stalled-task-worker.md`, guide `docs/running-the-worker.md`, code `src/{stalled-index,evidence-pack,classify,execute,tick,deps,metrics}.js`, panel `agent-manager/python/dashboard/routes/stalled_worker.py` + `static/js/stalled-worker-panel.js`.

## 1. SPEC (docs/<name>-worker.md in the worker's repo)

```
# <Name> worker: scope, stages, limits
Status: draft | as built. Written from <N> items the operator handled by hand (ledger/friction log: <paths>).

## 1. Purpose (one sentence)
Take every <item> that is <stuck condition> in <where> and move it to exactly one outcome with written evidence, so <bucket> trends to zero and every recurring cause becomes a mechanism fix instead of a pile of hand fixes.

## 2. The unit of work
ONE <item> per tick. A tick never touches two items, never touches an item that is not <stuck condition>, and always ends with a ledger line.

## 3. Outcomes (closed vocabulary; nothing else is allowed)
| Outcome | Meaning | Evidence the ledger line must carry |
|---|---|---|
| <OUTCOME-1> | ... | <fact in the pack, checked by code> |
| ESCALATE-MECHANISM | the cause is a gate/prompt/route defect shared by several items | one filed task naming the failure class and the members; members stay parked |
| HOLD-FOR-OWNER | only the owner can decide | the ONE question, never silent |

## 4. Hard limits (the worker may not)
merge, discard, push; edit a live checkout; git stash in a shared repo; throttle; touch <reserved GPU>; archive/act on the strength of an unverified note; hand-fix one item whose cause is a class.

## 5. Stages
1 index (script) / 2 evidence pack (script) / 3 classify (the ONLY model call; closed in/out + validator; retry once then HOLD) / 4 act (dry-run default, write-ahead ledger) / 5 mechanism-task drafter (stronger model).

## 6. How it runs (as built)  -- the default: watchdog trigger `bin/<name>-trigger.js` + perpetual drain `bin/<name>-tick.js --drain` (no timer, no run-time cap; names of the state, lock, log, heartbeat, settings and marker files; the paths the trigger watches; the settled-by-state rule and its factsKey). For a lane instead (a model-drafted diff): the lane entry (id, taskClasses, endpoint), the task source, the tick seam, who restarts the pipeline. Say why, and that the owner chose it.
## 7. Measures  -- per day by outcome; HOLD ages; actions undone within 24 h (target < 5%).
## 8. Status and what is NOT built (and what that means today).
## 9. Owner decisions (<date>)  -- provider/budget (or "none: no model call"), authority, home, visibility, dry-run period (default 30 minutes), run shape (trigger + drain; lane only with the owner's say). Mark each decision SETTLED or OPEN.
```

## 2. Evidence pack: one fact per required-evidence rule

| Outcome | Required fact (checked in `REQUIRED[outcome].check(pack)`) |
|---|---|
| ARCHIVE-DUPLICATE | `facts.originalLive.live === true && stalled === false` (the lookup scans every registered project's live states, drafting lanes, done, archived) |
| ARCHIVE-SUPERSEDED | `facts.mergedMarkers` non-empty, OR a cited path with `exists:false` and NO `correction` (checked against git objects on origin's default branch, or the hub's stacked branch for a later piece; never the working tree) |
| ARCHIVE-WRONG-PROJECT | `facts.aboutProject.differsFromPipeline === true` (another registered project named >= 3 times and more than the pipeline's own) |
| REQUEUE-KNOWN-FIXED | `facts.knownFixed.id` and `replay === 'passed'` (the registry entry's own `applies(task)`) |
| ESCALATE-MECHANISM | `facts.siblings.count >= 2` (same normalised failure signature) |
| HOLD-FOR-OWNER | a non-empty `question` |

A fact whose dependency is missing is `unavailable`, and an outcome that needs it can never be chosen: say so in the spec's "not built" section.

## 3. Ledger (append-only JSONL, write-ahead)

```
{"at":"<ISO>","mode":"dry-run|on","project":"<p>","taskId":"<id>","state":"<s>","outcome":"<OUTCOME>","reason":"<one or two sentences naming the evidence>",
 "evidence_keys":["facts.x.y"],"phase":"intent|result","action":"archive|requeue|escalate|hold|none","result":"planned|done|failed: HTTP 409|dry-run: not executed|refused: ...","tokens":[{"in":900,"out":40}]}
```
Add `factsKey` (a short stable string of the facts the decision used: a settled item is decided again only when its input version or this key changes), `signature` (the class the item belongs to, for reports and cards), `question` and `recommendation` on a HOLD, and `taskId` on a filed result.
`intent` is written BEFORE the action; if that write fails the action does NOT happen. Dry-run writes the intent AND a `result` line ("dry-run: not executed"): the card, the report and the settled rule read only `result` lines as decisions. `recentlyHandled(ledger, 24h)` keeps a dry-run or a HOLD from picking the same item every tick.

## 4. Task record text (rawText) for each piece

```
PROBLEM: <what is wrong, with live evidence and dates>. WANTED: (a) <file + behaviour, with exact names grounded in the code>, (b) ..., (c) tests: <the specific cases incl. the negative ones>, verified in a REAL BROWSER against a scratch dashboard on a free port (UI pieces). No new timer: state why this is an event and not a poll (ADR-0024).
CONTEXT (owner request <date>, spec: <path>): <two sentences of why>. OWNER DECISIONS: <list>. CONSTRAINTS: the <GPU> is reserved (no model call may touch <host Ollama>; tests never call a model); never merge, discard or push from the worker; no throttling; fail soft; a kill switch env var; dry-run default.
```
Every record's resolution states: the deviation from the filed text (if any) and why; the ADR-0024 sentence; "Not run: ..."; the real review endpoint ("the votes ran against the P40 VM, not the host Ollama on 127.0.0.1:11434").

## 5. Verdict reasons (what the card shows; specific evidence, not "looks fine")

1. `<N> changed files are byte-identical to the locally built commit; whole suite on the pushed head: <n> tests, only <the failure that also fails on clean base>; the new tests fail on clean <base> (<k> of <n>; the rest assert unchanged behaviour).`
2. `<M> mutation runs, every survivor closed with a test or removed as equivalent. UI: <x>/<x> real-browser checks on a scratch dashboard.`
3. `Real review on the P40 approved with executed verification. Behaviour change to know about: <...>. Not run: <...>.`

## 5b. Commit message tail
`Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>` (PR bodies end with the Claude Code line). Commit only the files you changed.

## 6a. Trigger-plus-drain worker: the file set (the default; copy the Needs-Work worker)

```
agent-manager-pipeline-ops/
  src/<p>-switch.js     marker <name>-disabled, <NAME>_DISABLED_PATH, fails OPEN (copy src/verifier-switch.js)
  src/<p>-index.js      the input set + a signature(reasons) that turns variable parts (paths, numbers, shas, quoted names, lists) into '#'; next(entries, {settled, skipSignatures})
  src/<p>-evidence.js   evidencePack({entry, entries, deps}); every check an injected dep; missing -> {unavailable}, throwing -> an error check, never thrown
  src/<p>-deps.js       the real deps (task lookup cached per queue change, mode from the env or the core env file, registries written atomically) + the filing deps
  src/<p>-decide.js     pure decide(pack) + validate(decision, pack) (reuse classify.get for evidence keys); OUTCOMES, MIN_BUCKET
  src/<p>-execute.js    execute({decision, pack, entry, mode, deps}); write-ahead ledger; closed action list; dry-run = intent + result, no side effect
  src/<p>-tick.js       runTick({env, deps}): off / disabled / idle / handled; settled-by-state; failures last; classes with open coverage skipped whole
  src/trigger.js        + <name>Paths(env)
  bin/<p>-trigger.js    watchdog script (copy bin/verify-trigger.js)
  bin/<p>-tick.js       one tick, or --drain: unlimited, linger, codePaths, restart (copy bin/verify-tick.js)
  bin/<p>-report.js     the dry-run review: outcomes by type and project, holds oldest first, classes escalated, items that left the bucket, the same-outcome warning
  docs/<name>.md, docs/running-the-<name>.md, docs/<name>-go-live.md
agent-manager (core): routes/<p>_worker.py + static/js/<p>-worker-panel.js (+ tests) + wiring in workers-tab.js, templates/index.html, app.py
```
Tests: real temp git repos for the git facts, `HOME` and every path override in a temp dir, a spawn of each bin against a temp HOME with the worker `off`, an end-to-end tick on a real repo, and mutation checks over every rule.

## 6. systemd user units (only for a model gateway; a worker's tick is NOT a timer) (~/.config/systemd/user)

```
# <name>-gateway.service
[Service]
WorkingDirectory={REPOS}/cloud-providers
Environment=PATH=~/.local/bin:/usr/local/bin:/usr/bin:/bin
Environment=CLOUD_PROVIDER=claude-subscription
Environment=CLOUD_SUBSCRIPTION_CONFIRMED=1
Environment=CLOUD_SUBSCRIPTION_MODEL=sonnet
Environment=CLOUD_MODEL=claude-sonnet-5-5
Environment=CLOUD_PROVIDERS_PORT=<free port: ss -ltn>
Environment=CLOUD_TOKEN_BUDGET_PER_HOUR=5400000
Environment=CLOUD_LEDGER_DIR=~/.local/state/<name>/gateway
ExecStart=/usr/bin/node bin/cloud-providers.js
Restart=on-failure
RestartSec=30
[Install]
WantedBy=default.target

# <name>-tick.service            # <name>-tick.timer
[Service]                         [Timer]
Type=oneshot                      OnBootSec=5min
WorkingDirectory=<worker repo>    OnUnitActiveSec=10min
Environment=<NAME>_MODE=dry-run   [Install]
Environment=<NAME>_MODEL_URL=http://127.0.0.1:<port>   WantedBy=timers.target
ExecStart=/usr/bin/node bin/<name>-tick.js
TimeoutStartSec=600
```
Start the gateway, test one tiny generate, run the tick service once by hand and read `journalctl --user -u <name>-tick.service`, THEN `systemctl --user enable --now <name>-tick.timer`.

## 7. Dashboard panel payload (fields the panel needs)

`{configured, mode, timerActive, lastTickAt, lastTickAgeS, stalled{total,projects,topBuckets[]}, today{outcome:n}, decisions, holds[{taskId,project,question,ageHours,ageS,dryRun}], recent[<=8], budget{perHour,used,remaining}, provider, model, gateway{available,error?}}`; `{configured:false}` when there is no ledger, no index, no running timer and the gateway does not answer. Send exact seconds for ages (rounded hours show a 2-minute-old hold as 0).

## 8. Scratch-dashboard browser check (skeleton)

Start `AGENT_MANAGER_DASHBOARD_PORT=<free> AGENT_MANAGER_PIPELINE_DIR=<scratch> AGENT_MANAGER_REPO_ROOT=<scratch git repo> <WORKER_PATH_ENVS> .venv/bin/python python/dashboard/app.py` from the worktree (it auto-reloads on edits), a fake gateway on another free port, fake ledger/index/marker files; drive with Playwright (`createRequire('{REPOS}/uxforge/package.json')`, executable `~/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell`). Assert: each state renders, values are escaped (an HTML-looking value shows as text), every element >= 12px, it updates on the next refresh with no reload, a down gateway and a failing endpoint degrade without console errors, `[hidden]` is not overridden by a display rule. Stop the scratch dashboard by pid (check the cmdline; the reloader has a parent and a child).
