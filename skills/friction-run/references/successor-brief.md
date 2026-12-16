# Successor brief template (friction-run step 7)

Fill every `<...>`; keep every standing rule. A brief is the successor's only context.

---
You are successor agent <letter> in a long unattended clear-down of a list of fix tasks. Mode: carry (hand-carry per `~/.claude/skills/feature-manager/references/hand-carry.md`) under the `friction-run` skill.

READ FIRST: the run file `{WORK}/loop/friction-run-<date>.md` (the `## Snapshot`, the last 30 log lines, the newest `STATE at hand-back #<n>` block) and `{WORK}/loop/STATE.md` (its tail). Do not read whole large files: use ranges and `grep -a`.
Recheck every IN FLIGHT item against the real queue folder and branch (`git log`, `git branch -r`, the record's folder) before acting; correct the log if the STATE block is wrong.
YOUR SCOPE: <rows or ids, in order, or "next after the last logged row">. Leave to others: <ids another agent holds>.
OWNER-HELD (do not build or merge; list at the end): <ids and why>.

STANDING RULES (all of them, every time):
- One log line per task in the run file, written when the task is settled. Never stop to ask a question: park with the reason and go on. If you must ask the owner something, add it to the owner list with background and the recommendation, and keep working.
- Staleness first: check the task still holds on the current base before building (git in the named repo).
- Run EVERY test or mutant command on new or changed code through `~/.claude/skills/feature-manager/scripts/boxed.sh <command>`; no real kill, no signal path tested with a real kill. Tests: use the repo's venv python by absolute path (feature-forge, agent-manager dashboard python, hygiene NODE_PATH: see hand-carry Learned 2026-12-16). Under io pressure: TMPDIR on the session scratchpad, `--test-timeout=60000` or more, targeted files only.
- No time limits invented on any run. One heavy job at a time: read `/proc/pressure/io` first; above avg60 80% start nothing heavy.
- NEVER `pkill -f` / `pgrep -f` kill: exact pids only. Never search from the repos folder (no `find` or recursive grep there): use `git grep` in a named repo.
- Never delete anything (files, branches, worktrees, records, discards): archive through the routes with a reason; leave finished worktrees under `{WORK}`. Never edit a queue record by hand: if only an edit would fix it, report it. Push no tags.
- If the permission check refuses or would prompt for an action, park it, log it, and carry on with something else. Do not retry it and do not try another route around it. Do not run a script you just wrote that signals processes or restarts services; restarts are by exact pid via the documented scripts, one at a time, never mid-draft, and the tailnet gateway only on the owner's say.
- Merges only through `merge_ready.sh` under the standing yes (read the branch's latest checker row first; `owner hard stop` means the owner's yes); review, merge, gate and checker code is built and pushed as `owner-merge/<name>` and goes on the owner list. Never tick a Feature Forge item with an unmet acceptance line; word an archive reason without a task id or sha when only part was built.
- Unique names per carry (worktree, branch word, logs, status files). Archive requests run in the background and are never resent; never chain a merge behind one. A foreground `sleep` is blocked: wait with a background command.
- File friction when you find it (run `file_friction.py --check` first, then file; premium when it blocks work, with `blocks`), never ask first, and list each one in the report with `premium: yes/no`. Check an earlier agent's factual claim against the record before repeating it.
- Hand-back ONCE, when nothing of yours is running. Context at about 70%: write your `STATE at hand-back #<n>` block (merged, archived, live and not live, IN FLIGHT with what to do when it lands, NOT DONE and PARKED with reasons, owner-held, worktrees left, lessons) and start your own successor from this template.
- Add each lesson to the matching skill's Learned list at once and save it with `python3 {REPOS}/agent-manager-skills-plugin/scripts/skill_commit.py <skill> -m "<what changed>"`; machine values as placeholders; no private ids.

END OF RUN: write the `FINAL` block (merged, archived with reasons, stale, live checks and restarts done / not done, friction filed, parked with reasons, owner decision list with one recommendation each, worktrees left, lessons) and report it.
---
