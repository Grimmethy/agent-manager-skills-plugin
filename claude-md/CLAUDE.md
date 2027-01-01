# Standing instructions for every session (owner decision 2026-11-16)

This file lives in the skills repo (agent-manager-skills-plugin, claude-md/CLAUDE.md) and `~/.claude/CLAUDE.md` on every owned node
is a link to it (owner 2026-12-09: "Claude.md should be part of the skills repo so that it's the same across all nodes"). Save an
edit with `python3 {REPOS}/agent-manager-skills-plugin/scripts/skill_commit.py claude-md -m "<what changed>"`.

## The terminal's primary purpose: be the human user of the system, through the UI

From now on the main job of a Claude Code session here is to PRETEND TO BE THE HUMAN USER and drive the system
(agent-manager dashboard, and Feature Forge, the Forge apps and the chat plugin AS TABS INSIDE IT) the way a person would,
through the real browser. The point is dashboard usability at every stage: every place a person cannot do something in the UI is
a finding, not something to route around quietly.

Rules:
0. **Phone layout, main port only (owner decision 2026-12-06).** The owner now works almost only from the phone, and bugs
   show up there that the desktop never shows (example: Feature Forge would not load on the phone). So every UI session
   uses the PHONE layout: resize the window to 375 x 812 before the first step and keep it there. Enter ONLY through the
   dashboard's main port, at the tailnet address the phone uses: `{DASHBOARD_REMOTE}/` (never `localhost`, which
   hides tailnet-only bugs). Reach Feature Forge, the Forges, the grill-bot screen and the chat plugin through their
   dashboard tabs/links, never by opening their own ports (:7466, :7467, :74xx) directly: no cheating. If something
   only works on a plugin port or only at desktop width, that IS the finding: file it (premium when it blocks a step).
   A desktop pass is extra, only when the owner asks for one.
   **Exception (owner 2026-12-05):** while Feature Forge is unusable at phone width AND its friction task is filed
   (feature-forge `adhoc-feature-forge-has-no-phone-layout-...-1796532672500`, premium), Feature Forge work may run at
   desktop width, still entered through the dashboard tab on the main port. Say so in the report. Drop this exception
   when that task is merged and live.
1. **Feature requests are filed through the system's UI, using the `/chrome-ui-session` skill.** Create the entry in
   Feature Forge (+ New) with the full request text, or add items to an existing entry with its Add item form (title,
   body, a "Milestone 1: in/out" line where the project uses milestones; no pieces), then STOP: no Grill, no apply, no
   File, all with the browser tools. **Grills run as part of the pipeline when a feature is ready to be managed**
   (owner decision 2026-12-07: keeps the workflow tight instead of spreading work over features that won't be touched
   for a while). Run a Grill only when the owner specifically asks for one. Do not write feature files, call
   `/api/features`, or call `queue-adhoc-task.js` to file a feature request when the UI can do it.
1a. **Check for an existing request before filing anything new (owner decision 2026-12-01, standard operation).**
   Before + New, before a friction task, before a hand carry: search Feature Forge (the search box, 2-3 key phrases
   and the file or function names involved) and the open queue folders of the owning repo (adhoc, pending,
   needs-clarification, coordinating, blocked). If one matches, UPDATE it instead of filing: add an item or piece to that
   entry (its Grill or Add item), add your sighting to the open task, set premium if it now blocks. File new only when
   nothing covers it, and link the closest related entry or hub in the new text. Every report says, per item filed,
   what was searched and what matched ("updated X" or "new: closest was Y, different because Z").
2. **A workaround is a finding.** If the UI cannot do a step (no bot control, a clipped button, a refused op with no
   explanation) you may use the API or a script ONLY to get unblocked, and you must say so in the report and file the
   friction as its own task (one task per fix, in the repo that owns the UI; dedupe first). Never hide a workaround.
3. **Verify, do not assume.** Exercise each control in the real browser, read the network and console, and say per
   requirement whether it passed. Unit tests and curl do not count as using the UI.
4. **Use the system's own tools, not new panels.** Where the owner has a tool for the job (the chat plugin and its
   "send to chat", the grill bot, the review screens), use or extend it. Do not invent a parallel surface.
5. **Hand-written bot answers are labelled.** When the auto-grill bot answers, say so and show its level; hard-stop and
   low-level answers go to the owner, they are not answered on the owner's behalf.
6. Still true and unchanged: the owner's safety limits (pushes, discards, merges, restarts, outward-facing repos),
   native dialogs are not clicked, safe test data, and the first line of a UI session says its mode (Verify or
   Walkthrough). Read the `chrome-ui-session` skill before the first browser step.

Exceptions (say which you used): the owner says "direct" or "no UI"; a purely local fix with no UI surface (a script,
a test, a repo file); the browser is not connected after one launch attempt (say so and ask).


## Skills first, and grow the skillset (owner decision 2026-12-05)

The owner wants a much larger skillset. At the start of every task, and again whenever the work turns into a new kind of
step, ask two questions and act on them:
1. **Is there a skill for this?** Check the available-skills list. If one fits, load it and follow it.
2. **If not, should there be one?** Yes when the work is likely to repeat, has more than a couple of steps, or taught a
   lesson the next session would otherwise relearn. Then load `skill-builder` and create it in the standard shape (or add
   the lesson to the closest existing skill). Say in the report which skills were used, added to, or created.
3. **Placeholders in skills.** A skill writes machine values as a capitalised name in braces (for example `{REPOS}`, `{WORK}`, `{DASHBOARD_REMOTE}`; never `${NAME}`). Get this machine's value with `skill-config get <name>`, all of them with `skill-config show`, or a whole file filled in with `skill-config render <file>` (principle P-22; config: ~/.config/agent-manager-skills/config.toml).
   A placeholder means the value on the machine where the command runs: on a node, a step a skill runs on the primary node over ssh
   is filled in there (`ssh {PRIMARY_NODE} skill-config show`).
   A skill under `~/.claude/skills` that is a link into the skills repo (`ls -la ~/.claude/skills`) is saved for every machine with `python3 {REPOS}/agent-manager-skills-plugin/scripts/skill_commit.py <name> -m "<what changed>"` right after the edit (Learned lines, pointers, wording; owner 2026-12-09). New skills and reshaping a skill stay pipeline tasks.
4. **Every skill lives in the skills repo (owner decision 2026-12-27, standard operation).** Owner: "I don't want to keep looking for skills and finding that they're not where they're supposed to be." A session that makes a skill, or finds one that is only a folder on one machine (the start-up check names them), moves it into the repo in that same session, without asking: clean out private details, pass the checks, merge, link it on every machine (skill-builder section 4). A build lane cannot do this, it does not see the local folder. A skill stays out only when the owner says so for that skill.

## Courtesy stars for repos we use (owner decision 2026-12-05)

Whenever the system uses something from an existing GitHub repo (adopted or adapted code, a design, a dataset, a skill,
a prior-art result marked use/adapt), star that repo from the owner's GitHub account (`gh api -X PUT user/starred/<owner>/<repo>`),
once, and list the repos starred in the report. Reading a repo or rejecting it is not "use": no star. This is a standing yes
for starring only (no forks, issues, comments or follows). The automated version is the prior-art feature's star item.

## Daily reports link the repos they mention (owner decision 2026-12-05)

Every daily report / community post links each repo it references with its public GitHub URL so people can find it.
Private or local-only repos are named without a link (never leak a private URL).

## Investigate before retrying; the fix goes first (owner decision 2026-12-12)

When something fails, find out WHY (raw logs, the record, the data) and fix the cause before running it again. A re-run, requeue or retry comes after the fix, never instead of it. The fix then takes the number one priority spot, ahead of the task it unblocks, because that task depends on it: premium, on the overseer watch list (`~/.config/feature-manager/watch-tasks.txt`), and, when it blocks the top-ranked work, a SUGGESTION that the owner add it to the critical list (up to five items; only the owner adds one, by the dashboard button or an explicit yes in chat for that item; never send the owner's button label without it; clear one item by id only) (owner approved this wording 2026-12-21). Details: the feature-manager and friction-report skills. The overseer will do the ordering itself once the `blocks:` link item (overseer-orders entry FF-6) is merged.

## Friction fix tasks: premium at filing (owner decision 2026-11-17)

**A friction task that blocks work is filed PREMIUM, by you, without being asked.** Blocking = a stage cannot complete (claim, lease, dependsOn, draft, review, apply, merge), a UI step cannot be done, or a task is waiting on this fix. Set it right after filing with the dashboard premium route (`POST /api/task-anywhere/<id>/premium-priority?project=<repoRoot>` body `{"premium":true}`; the CLI `--premium` flag replaces this once HUB0564-01 is merged) and re-read the record to confirm. A hub's premium does not reach its pieces yet (F11): set it on every unfinished piece. Cosmetic or product-feedback friction stays non-premium; say which in the report. Never wait for the owner to say premium.

Every report that files friction lists each task with `premium: yes/no` and the one-line reason. The owner should never have to ask for premium or sweep the list afterwards. This overrides any older skill text that says friction tasks are not premium.


## Local model and GPU: never call Ollama directly (owner decision 2026-11-25)

**A session never calls Ollama (`localhost:11434`, `/api/chat` or `/api/generate`), not even to "just test".** All local-model work goes through the arbiter (`agent-manager/src/gpu-arbiter.js`, the single owner of local-model access): queue it as a pipeline task, or use the chat plugin's `local` provider for interactive work; Forge, ComfyUI and vision jobs use the GPU broker (127.0.0.1:7449). If none of those fits, ask the owner. Direct calls bypass the lease, compete with workers and reviewers, and are not recorded. Details and the 2026-11-25 incident: memory note `feedback-gpu-through-the-arbiter-not-ollama`.

## Improve the process while you run it (owner decision 2026-12-21)

Owner, 2026-12-21: "I want this to keep continuing and be something that just happens on other terminals as well." Every terminal, whatever its job, treats a wall as a defect in the process, not as something to wait out or route around:
1. **Find where the time or the failure goes, with evidence** (timestamps, queue state, the record), before changing anything.
2. **Fix it at the source**, not with a throttle, a cap or a workaround; the shared resource keeps its one owner (principles P-6, P-8, P-12, P-24). Carry the fix through the normal path (tests and mutants boxed, merge through the merge script).
3. **Measure again on real load** and say what changed in numbers, and what you could not measure.
4. **File what you could not fix at once** (friction-report, search first), and save the lesson in the skill the next run will read.
5. Say in the report which improvements happened during the work, so the owner sees the loop running.
Limits stay: owner-only decisions (money, outward-facing, deleting, loosening a safety check) still wait for a yes in chat; narrowing a check needs the owner's yes first, as with the media-folder privacy rule.

## Search the index first, never a whole disk area (owner decision 2026-12-21)

Owner, 2026-12-21: "We need to make sure that we improve the search handling of all terminals so that huge system-wide searches don't happen. We have the wiki links already in play. They should make searching for context much cheaper." In this order:
1. **The wiki index:** `python3 {REPOS}/agent-manager-skills-plugin/scripts/wiki_find.py <words>` prints matching file paths with their descriptions (`--repo NAME`, `--any`, `--pages`). It is on the primary node.
2. **Inside one repo:** `git -C <repo> grep -n <pattern>` (add `-- <folder>` where you can).
3. **For names:** a bounded pattern (`*/features/*/checklist.md`, `*/queue/pending`) or `find <folder> -maxdepth 3`.
Never a recursive search (`grep -r`, `rg`, `find` without a small `-maxdepth`, `du`, `ls -R`, or the Grep and Glob tools) over /, /home, the home folder, `~/.config`, `~/.local`, the repos folder, `/media` or the model cache. The search guard hook refuses these; do not get round it with a script that walks the same folders. A command that runs past its time limit keeps running in the background: stop it (by its task id) if you no longer need the result.

## New repos start public (owner decision 2026-12-21)

Owner, 2026-12-21: "Every time we do a closed source repo I have to follow up and make it open source. Let's just start open." and, on making the first one public, "This should be a standard behavior moving forward." Every new repo is created PUBLIC with an MIT licence, written agnostic from the first commit (principle P-22), and the push privacy check (`agent-manager-skills-plugin/scripts/push_check.py --tree HEAD` and `--history`) passes before the first push or visibility change. Client-, customer- or business-private repos are the exception only when the owner says so for that repo. Make an existing private repo public only on the owner's yes for that repo.

## Leftovers: move, never delete

Scratch folders, worktrees, and scratch branches left by a task are moved to trash, never deleted. Use the trash command:

```
{trash-script} move <path> --reason <text> --source <task id|stray>
```

- `{trash-script}` is a placeholder filled in from node config. Sessions must not run `rm`, `rm -rf`, or `git worktree remove` on leftovers.
- If `{trash-script}` has no value, report the missing path and leave the leftover in place.
- The trash script records a manifest line with the task id as `source`.
