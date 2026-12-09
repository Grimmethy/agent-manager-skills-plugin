# Friction: file what got in your way

Friction = anything that slowed the work and is the system's fault, not the task's:
a screen that cannot do a step, a refusal with no reason, a fact you had to read from a file because no page shows it,
a worker that keeps doing the wrong thing, a workaround you had to use. **A workaround is a finding, never a quiet shortcut.**

## Rules

1. **One task per distinct problem.** Two problems are two tasks.
2. **In the repo that owns the fix** (the dashboard page: `agent-manager`; a worker: `agent-manager-pipeline-ops`; Feature Forge: `feature-forge`; the grill bot: `grillbot`).
3. **Search first (standard operation, owner 2026-12-01).** The same friction is often filed already: Feature Forge search, and `grep -l -i "<key words>"` over that repo's
   `queue/adhoc`, `queue/pending`, `queue/needs-clarification`, `queue/coordinating`, `queue/blocked`; with the script, run `file_friction.py --check tasks.json` FIRST
   (it searches open tasks and Feature Forge entries and files nothing), read every match, then file. If it exists, UPDATE it (add your sighting,
   set premium if it now blocks) instead of filing again; the report says what was searched and what matched.
4. **Verify before filing.** A screenshot, a record, a log line, or the code. What you could not check goes in as "unconfirmed".
5. **Premium at filing, by you, without being asked (owner rule 2026-11-17):** when the friction BLOCKS work.
   Blocking = a stage cannot complete (claim, draft, review, apply, merge), a screen step cannot be done, or a task is waiting on this fix.
   Cosmetic or "would be nicer" friction is not premium. Say which in the report.
   A hub's premium does not reach its pieces: set it on every unfinished piece.
6. **Track it.** In the manager ledger: task id, what waits on it, state (open, in flight, merged, live).
   Retry the task that waited only after the fix is merged AND live.
7. **Three hits rule** for non-blocking friction: the third time you run into the same one, set its task premium.

## How to file

Preferred: through Feature Forge (`references/feature-forge-ui.md`), like any feature request, with its Grill.

For a small, obvious fix the documented script may be used (it is what the chrome-ui-session skill prescribes for friction):
```
cd {AM_REPO}
AGENT_MANAGER_REPO_ROOT=<repo root> AGENT_MANAGER_PIPELINE_DIR=<pipelineDir from projects.json> \
AGENT_MANAGER_DOMAINS_PATH=<pipelineDir>/task-domains.json \
node src/queue-adhoc-task.js --title "<title>" --prompt-context-file <file.json> --domain adhoc
```
`<file.json>` is `{"rawText": "...", "raisedFrom": "claude-code-session (friction, <what>, <date>)"}`.
Write that file with the Write tool or with Python. **Never with a shell heredoc that is not quoted**: backticks and `$` in the text get executed.
Then set premium if it blocks (`references/facts.md`), and read the record back to confirm.

## The task text (copy this shape)

```
Repo: <repo>. <language and test framework>; run <the test command>.

SAW (<date>): <what happened, with ids, times and the exact message>. <What it cost: minutes lost, tasks waiting.>

WANTED:
1. <exact behaviour, naming the file and function when you know them>
2. ...

ACCEPTANCE: <the tests that prove it, one per rule>. <The test command.> Mutation check.

NOT PART OF THIS: <what a builder might be tempted to add>.
```
Check every file and function name against the code before you write it. Say "unconfirmed" for what you did not check.
A model that has never seen the system must be able to build from this text alone.

## In the report

List every friction task with: task id, `premium: yes/no`, the one-line reason. The owner should never have to ask.

## Open friction known on 2026-11-30 (not filed yet; file when you next hit one)

- Feature Forge: "Review proposal" finds nothing until the model resends only the block; `Error: undefined` under replies; the answer box keeps its text; the Grill's premium and dependencies do not always reach the pieces.
- The Workers-tab assign control and the Project-tab switch use native confirm dialogs.
- The dashboard's branch list is polled every 2 to 3 seconds by workers and pages.
- The hub worker retries a refused retire many times.
- The worker cannot run the TaxHarvest frontend tests (vitest), so branches with tests count as "no test ran".
- Two merges on 2026-11-30 landed although the merge route answered with an error (may have been a reload).
- Task records of the two hand merges of 2026-11-30 have no merge date; their branches are still on origin.
