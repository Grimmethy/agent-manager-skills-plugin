---
name: uxforge-walkthrough
description: Drive a UI flow (the agent-manager dashboard or a Forge app) in the browser as a real user would, record every friction point with evidence, and turn them into uxforge scenario files, a run log in the uxforge repo and Agent Manager fix tasks. Use when the owner says "do it as a user", "walk through", "record friction", "test this flow", or asks for a repeatable UI/process friction test; also when an operator action (merge a branch, retire a hub, approve a task) was just done by hand and its friction should be captured.
parents: [Developer]
---

# uxforge walkthrough (a manual pass that the harness will later repeat)

uxforge (`{REPOS}/uxforge`) is the repo for repeatable UI friction tests: a scenario file, a runner, checks, and findings that become Agent Manager tasks. Its design is in `Docs/PRODUCT_SPEC.md` (scenario format, Finding format, categories); the harness is still being built as AM tasks (`Docs/BACKLOG.md`). Until it exists this skill is the manual runner: it produces the same artifacts (a scenario file, findings in the Finding shape) so the harness can replay them later.

## 0. Rules (these come first)
- **Do only the authorized action.** A walkthrough that changes data (merge, retire, approve, requeue, discard) needs the owner's explicit yes for that exact action in this conversation. Everything else is read-only: look, scroll, open modals, read network calls. Never click Discard, Delete, Retire or Merge to "see what happens".
- **Native dialogs freeze the browser extension.** `confirm()` and `alert()` cannot be answered by the tools. If the authorized action's button opens one, tell the owner, then stub them in the page and record the text: `window.__dlg=[]; window.confirm=m=>{__dlg.push({type:'confirm',msg:String(m)});return true}; window.alert=m=>__dlg.push({type:'alert',msg:String(m)})` (javascript_tool), click, read `window.__dlg`. Never stub a dialog for an action the owner has not authorized. The dialog text is itself evidence: include it.
- **Verify before you claim.** Every finding needs evidence you checked: a screenshot, a DOM scan (javascript_tool), a network read, or a `git grep` of the code. Findings you did not check are listed as "unconfirmed". Wrong findings happen: a nested hub's label differs from its record id, which made one hub look like a duplicate of another; check ids, not labels.
- **Never put credentials or private data in a scenario, a screenshot note or a task.** Screenshots stay on this machine.
- Do not leave tabs open: close the tab you created when done.

## 1. Pin the goal
One sentence: who (an operator), what flow (for example "retire a hub from the Hub Tasks tab", "merge a ready branch"), which app and URL, which viewport(s) (the dashboard desktop window is about 1366x647; add a 375x812 touch pass only for phone-facing apps), and which real actions are authorized.

## 2. Write or refresh the scenario file
`scenarios/<target>/<name>.json` in the uxforge repo, per the spec: `{name, baseUrl, viewports:[{name,width,height,touch}], mutates, steps:[{kind, ...}]}` with step kinds `goto, click, fill, setFiles, press, wait, shot`, each with optional `expect` text and `note`. Set `"mutates": true` when any step changes data (the harness will only run those against a throwaway data dir). Use `target` text, not coordinates, in `click` steps (`{"kind":"click","text":"Hub Tasks"}`); coordinates are for your own driving. A `click` step may carry `onDialog: "accept" | "dismiss"` to say how a native confirm()/alert() it opens is answered (the harness maps it to the browser's dialog handler and records the text). A `scroll` step is `{kind:'scroll', to:'bottom'|'top'|<selector>}`. Existing scenarios in `scenarios/dashboard/` show the shape.

## 3. Drive it as a user (Claude in Chrome)
1. `tabs_context_mcp` with createIfEmpty, work in your own tab, `navigate` to the URL.
2. **Click by what is visible, with coordinates from a screenshot.** The agent-manager dashboard re-renders its sidebar every poll (5 s), so element refs from `find` and `read_page` go stale between calls ("No element found with reference"); a ref is only worth using in the call right after you got it. Scroll the sidebar (`scroll` at x=90) to reach tabs far down the list.
3. Screenshot at every decision point (`scale: 0.5` saves context) and after every action; read the page text or run a short `javascript_tool` expression instead of screenshotting when you only need a fact.
4. Keep a running list as you go: step, what you expected, what happened, how long it took, any workaround you needed. A workaround IS a finding (for example "the only way to retire a hub was the API").
5. Note what worked well too (a filter that did what it said); a pass that only lists faults teaches the next run nothing.

## 4. Classify
Use the Finding fields from the spec: `{id, fingerprint, category, severity, source:'manual', step, viewport, title, detail, evidence}`. Categories: `layout navigation feedback input copy naming quality bug state setup speed queue race infra`. Severity: blocker (could not finish without a workaround), major (finished but with confusion or risk), minor. `fingerprint` = check + selector + normalised detail, stable across runs. Infra problems (a daemon behind, a gateway down) are categorised `infra` and are not UI fixes.

## 5. Do not file what already exists
Before filing, search the target pipeline's queues for the same finding: titles and `promptContext.rawText` in `queue/adhoc`, `pending`, `needs-clarification` of the repo that owns the fix (for the dashboard, `{AM_REPO}/queue`). One task already covering it: say so in the report and do not file a duplicate. Related but different: file yours and name the other in its text.

## 6. File the fixes
One task per distinct fix, in the repo that owns the code, through the real queue helper (never by hand-writing queue files): write the JSON with Python (not a shell heredoc, backticks run), then from the agent-manager checkout with `agent-manager.env` sourced, `AGENT_MANAGER_PIPELINE_DIR`, `AGENT_MANAGER_DOMAINS_PATH` and `AGENT_MANAGER_REPO_ROOT` set to the target repo, run `node src/queue-adhoc-task.js --title "..." --prompt-context-file f.json`. **Premium at filing (owner rule 2026-11-17, standing): a friction task that blocks work is filed PREMIUM, by you, without being asked.** Blocking = a stage cannot complete (claim, lease, dependsOn, draft, review, apply, merge), a UI step cannot be done, or a task is waiting on this fix. Set it right after filing with the dashboard premium route (`POST /api/task-anywhere/<id>/premium-priority?project=<repoRoot>` body `{"premium":true}`; the CLI `--premium` flag replaces this once HUB0564-01 is merged) and re-read the record to confirm. A hub's premium does not reach its pieces yet (F11): set it on every unfinished piece. Cosmetic or product-feedback friction stays non-premium; say which in the report. Never wait for the owner to say premium. Each `rawText` is self-contained: the observation with its date, the cause with `file:line`, the wanted behaviour, the tests to write and the command that runs them, and what NOT to change.

## 7. Write the run log into the uxforge repo
`Docs/walkthroughs/<YYYY-MM-DD>-<name>.md`: goal, method (tool, viewport, what was stubbed), the steps with what happened, the findings table (id, category, severity, evidence, status: filed / already filed / fixed in session / unconfirmed), and the tasks filed with titles. Commit it and the scenario on a branch in a worktree (never directly on the shared checkout's main: the pipeline's apply stage resets it) and push the branch for the owner to merge from the Unmerged Branches tab.

## 8. Report
Findings by severity, what was already filed, what was filed now, what changed in the real system (the authorized action and its result, verified), and what you could not check.

## Method limits (state them in the log)
Touch emulation is not a phone; the dashboard window is small and desktop; the pass is one operator on one machine; visual judgment is yours, not a model's. A real-device check stays a manual step.

## What a pass found on 2026-10-24 (so the next one starts informed; verify, these may be fixed by then)
See `Docs/walkthroughs/2026-10-24-dashboard-merge-and-retire.md`: no Retire control for a hub in the dashboard; a dead hub header row; the sidebar rebuilding every poll; native confirm on Merge; a merge that reported syncing the live checkout while a stray untracked file silently prevented it; local reviewers unable to see a very large added file.
