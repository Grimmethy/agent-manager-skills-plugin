---
name: friction-report
description: File a friction report - something in the system that got in the way of a person or a session (a UI step that cannot be done, a workaround through an API or script, a stalled stage, a misleading message, a missing step) - as one Agent Manager task per fix in the repo that owns it, after searching Feature Forge and the open queues for an existing request, with premium set when it blocks work, and a report line per task. Use when the owner says "file friction", "file that as friction", "report this", "that's a finding", or whenever a session hits a workaround, a refused or silent UI step, or a stall it had to route around (CLAUDE.md rule 2: a workaround is a finding).
---

# Friction report

## Purpose
Owner rules (CLAUDE.md): "A workaround is a finding" (rule 2), "check for an existing request before filing anything new" (1a, 2026-12-01), and "a friction task that blocks work is filed PREMIUM, by you, without being asked" (2026-11-17). Owner, 2026-12-07: friction filing "should be" a skill upgraded over time through skill-builder. Until 2026-12-07 these rules were spread over CLAUDE.md, chrome-ui-session section 4, feature-manager step 10 and memory notes, and sessions filed by hand without the script. This skill is the one place. Friction is a fix to something that exists; a NEW feature idea is described to the owner first and filed in Feature Forge (ff-entry-update), not here.

## Steps

1. **Notice and verify.** Something got in the way: a UI step that cannot be done, a button that does nothing, a route used instead of the UI, a stage that stalls, a message that hides the real cause. Confirm it before filing: a screenshot, a DOM fact, a network or log line, a `git grep` of the code. Unconfirmed ones go in the report as "unconfirmed", not in the queue. Do not hide a workaround: if you used one to get unblocked, it is a finding even when the work then succeeded.
   [stays manual: noticing friction is the session's job while it uses the system]

2. **Find the owner repo.** The repo whose code must change (the page's repo for a UI gap, the worker's repo for a stage). One task per distinct fix; a problem that needs changes in two repos is two tasks, each naming the other.
   [stays manual: judgement about where the fix lives]

3. **Search before filing (rule 1a).** Write the entry into a tasks file (format in Scripts) with 2-3 key phrases and the file or function names involved, then run `scripts/file_friction.py --check tasks.json`. It searches the repo's open and in-flight queues (adhoc, pending, needs-clarification, coordinating, blocked, drafting, review, approved, awaiting-confirm, and done records from the last 14 days without mergedAt) and every Feature Forge request and checklist. Read every match. If one covers it, UPDATE it instead (add your sighting to the open task's text while it is unstarted, or an item on the Feature Forge entry with Add item) and do not file. Otherwise note the closest match and why it differs, and name it in the new task's text.
   [automated by: none yet - the overseer's FILE-FIX outcome covers only managed features (feature-manager-an-overseer-worker-loop-that-carries-one-feature-to-100 FF-8/FF-9); Feature Forge entry report-friction-from-the-dashboard-one-form-that-searches-for-an-existing-request-files-the-fix-task-with-premium-shows-the-result (agent-manager, filed 2026-12-07, owner: "exactly in the spirit of the skill-builder") automates steps 3, 6 and the premium part of 5; trim them when it is merged and live]

4. **Write the task text and name what is blocked.** When something waits on the fix, give the entry `"blocks"`: the task ids or Feature Forge feature names it unblocks, and `"severity"` (`red` blocks work now, `orange` blocks something not urgent, `yellow` blocks nothing). The Work queue and dispatch put a fix above a feature only when `blocks` names that feature or a task of it; a fix that names nothing sits below all features, premium or not (owner 2026-12-14). Name only what really waits. The text is self-contained, plain words: SAW (date, ids, exact messages, file:line), COST (who is held up and how), WANTED (the behaviour, not the code), ACCEPTANCE (tests that fail today and pass after, the repo path and how to run its tests). If you used a workaround, say exactly what you did. Name related tasks or entries.
   [stays manual: the session that saw it words it]

5. **Decide premium.** Premium when it blocks work: a stage cannot complete (claim, lease, dependsOn, draft, review, apply, merge), a UI step cannot be done, or a task or the owner is waiting on it. Cosmetic or product-feedback friction is not premium. Never wait for the owner to say premium. A hub's premium does not reach its pieces: set it on each unfinished piece.
   [stays manual: owner rule 2026-11-17; the judgement is the session's]

5a. **Investigate first, then put the fix first (owner 2026-12-12).** A friction task is written only after the cause is found in the raw evidence (the log, record or data), not after a bare re-run; say in SAW what the evidence showed. Never retry the failed step before the fix is merged. When the fix blocks other work (a task, a feature piece, a Feature Forge item), also: list that task or feature in the entry's `"blocks"` (step 4); file it premium; add its id to `~/.config/feature-manager/watch-tasks.txt` and `friction-ids.txt`; and if it blocks the top-ranked feature and `GET /api/critical` shows the slot empty, set it critical (`POST /api/critical {"type":"task","id":"<id>","by":"<why>"}`) so it dispatches first; clear the slot when the fix is live. Premium alone only ties with other premium tasks.
   [automated by: the-overseer-orders-the-dispatch-queue-weighted-rules-with-a-logged-reason-evidence-driven-maintenance-owner-overrides FF-6 (the `blocks:` link orders the fix ahead of what it blocks; filed 2026-12-12 premium)]

6. **File.** `scripts/file_friction.py tasks.json` queues one adhoc task per entry in the owning repo (project labels from agent-manager projects.json) as kind friction with its `blocks` and `severity`, sets premium through the dashboard route, re-reads the record and prints `premium: yes` or `NOT SET`. If the dashboard is down, the premium call fails: start or wait for the dashboard, set it again, re-read. Filing by hand (queue-adhoc-task.js) is allowed only when the script cannot express the case; say so in the report.
   [automated by: the same Feature Forge entry (POST /api/friction); then this script becomes a thin client]

7. **Report.** One line per task: repo, title, `premium: yes/no` with the one-line reason, what it blocks (or "nothing"), what was searched and what matched ("new: closest was X, different because Y" or "updated X"), and any workaround used.
   [stays manual: the report is the session's account to the owner]

## Scripts
- `scripts/file_friction.py [--check] tasks.json` - `--check` searches only (run it first); without it, files, sets premium, re-reads. Writes each prompt-context file to {WORK}/friction/ and a summary to filed.json there. Set `FRICTION_RAISED_FROM="claude-code-session-<id> (friction report, <what> <date>)"`.
- tasks.json: `[{"repo": "<project label>", "title": "<= 120 chars", "premium": true, "why": "one line: why premium or not", "keys": ["phrase 1", "phrase 2", "function_name"], "blocks": ["<task id or feature name>"], "severity": "red", "text": "SAW ... COST ... WANTED ... ACCEPTANCE ..."}]` (`blocks` and `severity` are optional)
- The feature-manager skill's `scripts/file_friction.py` only runs this one.

## Learned
- 2026-12-07 (session 4fb6dd9b): created at the owner's request after four friction tasks were filed by hand in one session (claude-client E2BIG, NC bot model key, two AuthorForge grill gaps) without the script.
- 2026-12-07: projects.json lists agent-manager twice ({AM_REPO} and a symlinked second path to the same checkout); the second is a symlink to the first, so both reach the same queue. Not a bug.
- 2026-12-07: after a reboot the dashboard does not come back by itself (only the tailnet gateway does), so the premium route fails until it is started (feedback-dashboard-restart-and-ready-merges-no-asking: restarting it is a standing yes).
- 2026-12-07: never write task text through an unquoted shell heredoc (backticks and $ run); write the JSON with Python or the Write tool.
- 2026-12-07 (session 4fb6dd9b): upgraded the --check search to in-flight work: a fix already drafted and applied sits in done/ with no mergedAt until it merges, and the old search (open folders only) missed it, so a duplicate would be built twice. Backup: scripts/file_friction.py.bak-2026-12-07-before-inflight.
- 2026-12-09 (session 5a0da114): tasks.json takes an optional "dependsOn" list (same-repo task ids) passed to queue-adhoc-task.js --depends-on; a carry had to file by hand because the script could not. Backup .bak-2026-12-09-depends-on.
- 2026-12-10 (session 7c2da030): the --check gate files a SIGHTING (not a new task) when every key appears in one open record; generic keys (file, function or field names) matched an unrelated change-review diff and the friction landed there. Use keys that name the problem in words ('after its resetsAt has passed'), and add identifiers in the text, not the keys.
- 2026-12-14: under heavy disk load the dedupe gate can exceed its 120 s limit and file_friction.py dies with a traceback having filed nothing; check the queue folders and run it again later.

## Automated
(none yet)

## Learned (2026-12-12)
- The dedupe gate can call a new finding a SIGHTING of an unrelated task when `keys` are generic words (LEAVE-FOR-OWNER matched the checker-loop task; a Feature Forge slowness finding matched a narrow-layout hub). Use two specific phrases as `keys` and a specific `where`; re-run `--check` and read the 'closest' it prints before filing. A false sighting files nothing.
- Never put a number, cap or deadline in a filed task that the owner did not set (rule 9): write 'a setting the owner sets in config' or 'measured from the records'.
- Friction found while a UI step is blocked is premium when the step cannot be completed from the page (Check off never returned), non-premium when a workaround exists and nothing is blocked (false 'lost work' tag).

## Learned (2026-12-12, later)
- The dedupe gate matched a new defect as a SIGHTING on the carry that touched the same file (key words in common, same `where`). Give a `where` that names the defect (for example "P-2 new-module detector regex") and keys that only the defect uses ("filters file names", "never start with"); then `--check` says new.
- Friction that exposes a hazard in code that is merged but not yet wired (a responder that unlinks queue records) is premium and must name the task that would switch it on, so the fix lands first.
- 2026-12-14 (session 7a7eb23d): `--check` reported no similar open task while one with the same subject sat in pending/ (file name and test name in its title). Also grep the queue file names for the file or test name before filing: `ls <pipeline>/queue/*/ | grep <name>`.
- 2026-12-14 (session 448952a0): run it as `python3 scripts/file_friction.py` (it is not executable); each entry's key is `repo` (not project) and needs a `why` line.
- 2026-12-14 (session 42bb24e0): the filing run files even when its 'similar open' list holds the same finding (skills/roles red test filed twice). Run --check first and read those titles before filing; archive a duplicate with POST /api/task-anywhere or /api/task/<state>/<id>/archive?project=<repoRoot>.
- 2026-12-14 (session 448952a0): `repo` is the project label in projects.json, not the repo name (the chat plugin's is `agent-manager-chat-plugin-am`); a wrong label fails with a KeyError.

## Learned (2026-12-14)
- A SAW that counts 'stuck' things must have run every gate that can refuse them, or say which gate was checked. A 'log looks frozen' claim needs the process's real log target (`ls -l /proc/<pid>/fd/1`) before it is written down.
- 2026-12-14 (session 42bb24e0): under heavy disk load the dedupe gate passes its 120 s subprocess limit and file_friction.py dies with TimeoutExpired: run it through a small wrapper that raises the subprocess timeout, in the background.
- 2026-12-14 (session cb40d18d): a `--check` answer of SIGHTING can point at a record that is in no queue folder or at an unrelated task (both keys happened to occur). Open the match first; if it is not the same problem, pick keys that are specific to this one (a file or log string) and file.
- 2026-12-15 (session 94ddf622): `--check` said 'new' for a bug that was already being drafted: the task sat in `queue/drafting/worker-<lane>/` (a subfolder) and had been re-filed from a retired hub the day before (title differs: 'database timeout in the auth check answers 401'). Before filing also run `find <pipeline>/queue -ipath '*drafting*' -name '*<key word>*'` and grep re-filed/repair titles for the symptom words ('401', 'auth', file name), and search by symptom, not by your own wording. A duplicate filed by mistake is archived through `POST /api/task/<state>/<id>/archive?project=<repo>` with a body `{"reason": "duplicate of <id>"}` (archive, never delete), and the watch list entry replaced. The script's nested-folder gap is a friction item for the next session to file against the friction-report automation entry.
- 2026-12-15 (session 94ddf622): owner: "Don't ask me when it comes to filing friction tasks. If they're premium, they need to be filed, end of story." File first (after --check), report after; never ask. Check the code before claiming a cause (I said the checker drain "did not wake"; the code showed it sorts oldest-applied first and ignores premium, so the filing named that).
- 2026-12-16 (session 082917074746, friction run): optional fields of an entry, all read by the script: `kind` (default `workaround`) and `where` (file, route or stage; default the first key) form the gate's fingerprint, so a second finding with the same kind + where is a SIGHTING, not a new task; `blocks` (task ids or Feature Forge feature names) and `severity` (red/orange/yellow) decide whether the Work queue puts the fix above a feature (a fix that blocks nothing named sits below all features); `dependsOn` is same-repo only. The queue search uses only the FIRST TWO `keys` (any one hit lists a record); the gate's strong match needs every key in one open record. A friction task that is non-premium because nothing waits on it still gets `blocks` when a named task will be affected.
- 2026-12-16: a run that files many findings (the friction run) reports each as `repo, title, premium yes/no + reason, blocks, searched/matched`, and never asks before filing (owner 2026-12-15).
