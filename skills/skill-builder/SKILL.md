---
name: skill-builder
description: The rules for the owner's managed skills - how a skill is shaped, how sessions add what they learn, how every manual step names the feature that will automate it, and how steps are trimmed once that feature is merged and live. Use when creating a new skill, adding a lesson to a skill, trimming a skill, moving an old skill to the standard shape, or when the owner says "make this a skill", "add that to the skill", "trim the skill", "skill builder". Also read it whenever a loaded skill opens with "trim due", and whenever the answer to the standing CLAUDE.md check "is there a skill for this? if not, should there be one?" is "there should be one": any repeated or multi-step piece of work with no skill yet.
---

# Skill builder

Owner, 2026-12-05: "we add to the skill as we learn and trim from it as we automate." Building the process is the point: a skill is the hand-run version of a process the system will own. Decisions K1-K15: {WORK}/design-skill-builder-2026-12-05.md.

## 1. The standard shape (K2)
Every managed skill's SKILL.md has, in this order:
1. Frontmatter: `name`, `description` (what it does + the owner's trigger phrases), and `parents: [<Role or skill>, ...]` (owner grill 2026-12-08, Q4/Q10: every skill sits under one or more role skills or parent skills; several allowed). Optional `rare: true` for a skill that is rightly rare (session-startup, machine-onboarding): it is exempt from the 60-day unused review.
2. **Purpose**: one paragraph, the owner's words where possible, links to the design doc.
3. **Steps**: numbered. Each step ends with exactly one pointer (K4):
   - `[automated by: <feature-forge slug> FF-n]` - a filed item will do this step, or
   - `[stays manual: <reason>]` - an owner decision or a judgement no item should take.
   A step with neither is a gap: file a Feature Forge item for it (dedupe first, CLAUDE.md 1a), then add the pointer.
4. **Scripts**: what lives in `scripts/` and how to run it.
5. **Learned**: dated lessons, newest last: `- 2026-12-05 (session <id>): <lesson>`.
6. **Automated**: steps that were trimmed: `- 2026-12-06: step 3 -> <slug> FF-4 (merged <sha>, verified live by session <id>)`.

**Role skills** (owner grill 2026-12-08, Q4/Q9/Q16): the top level is a set of role skills, today CEO, Operator, Developer, Creative, Shopkeeper, Security, CustomerService, Accountant; roles are meant to grow and suggest new work. A role skill has frontmatter with no `parents`, a description naming the kinds of work it covers (so a broad request loads the role first), and a **Duties** section instead of Steps: one line per duty, `- <duty>: <skill>, <skill>` or `- <duty>: no skill yet` (an open slot). An agent looking for a skill checks the roles first and works down their indexes. A new skill is added to the duty it covers in each parent role.

**Agent-agnostic** (Q26): SKILL.md is the one format every agent uses (Claude, local-model lanes, cloud lanes, the app). Write steps any agent can follow; a step that needs a Claude-only tool (Skill, Agent, Chrome extension, AskUserQuestion) says so with `[claude-only: <tool>; fallback: <what another agent does>]` after its pointer.

**Use is recorded** (Q12/Q13): every load of a skill is logged as an event once the skills system's usage hook exists; a skill unused for 60 days (owner-settable) goes to the CEO review as justify-or-retire, the owner decides, and a retired skill is archived, never deleted. A skill earns its place by being used: do not make a skill for a one-off.

## 2. Adding as we learn (K3)
When a session learns something a future run needs (a trap, a better order, a command that works), it adds it at once to **Learned**, dated, with its session id. No asking. If the lesson changes a step, edit the step too. A lesson that is really a missing feature gets filed as an item and becomes a step pointer, not prose.
Then save it for every machine (owner 2026-12-09: "if something is learned it should be pushed there instead"): `python3 {REPOS}/agent-manager-skills-plugin/scripts/skill_commit.py <skill> -m "<what changed>"` commits only that skill, refuses on a privacy hit, rebases and pushes. Write machine values as placeholders (`{REPOS}`, `{WORK}`, see `skill-config show`; principle P-22), never as literal paths, hosts or names. A skill still a plain folder (not a link) is not saved anywhere else: add it to the repo (section 4, step 3).

## 2a. After a context compaction (and before one)
Owner, 2026-12-10: "every time a context compaction occurs ... it triggers a skill update first", and the same day: "The compaction hook needs to happen before compaction happens otherwise you lose the very data we're trying to preserve." A compaction keeps a summary and drops the detail, so the update is done BEFORE it, while the detail is still in context:
- **Before (the main trigger):** a `PostToolUse` + `UserPromptSubmit` hook (`scripts/precompact_skill_update.py`) reads how full the context is from the transcript (the last assistant usage) and, at 70%, again at 85% and a final time at 95% (owner 2026-12-10) of the point where this model's session compacts (learned from the transcript's compact_boundary records, counting only compactions of a full context: not ones typed by hand, not ones of an idle session; 160000 assumed until a model has compacted that way once). An idle session is compacted by Claude Code itself with no hook before it, so idle compaction is prevented with `"idleCompaction": false` in that machine's settings, injects "do the skill update NOW, before the compaction". Do the steps below for the work since the last skill update, then continue the task.
- **After (the backstop):** a `SessionStart` hook with matcher `compact` (`scripts/compact_skill_update.py`) puts the same instruction into the new context with the path of the full transcript, for anything the earlier update missed. Do it before resuming the task.
A PreCompact hook cannot do this: it runs a command at compaction time but cannot make the model act on the context that is about to be summarised.
1. List what the summarised work taught: owner decisions and corrections, traps that cost a retry, a command or order that worked, a workaround (also a friction task, CLAUDE.md rule 2), a root cause found. Read the summary first; open the transcript only for what the summary leaves vague (search it, do not reread it whole). [stays manual: judgement of what is a lesson]
2. Put each lesson where the next run will look: the **Learned** list of the skill it belongs to (edit the step too when it changes how the step is done), a new skill when the work will repeat and has none (section 4), or memory for a fact about this project that is not a how-to. [stays manual: judgement]
3. Save every changed skill with `python3 {REPOS}/agent-manager-skills-plugin/scripts/skill_commit.py <skill> -m "<what changed>"` (section 2). [stays manual: the commit is the session's]
4. One line to the owner: the skills updated (or "no new lessons"), then resume where the summary says the work was. [stays manual: report]
Install on a node (once per machine): add to `~/.claude/settings.json` under `hooks.PostToolUse` and under `hooks.UserPromptSubmit` an entry `{"hooks": [{"type": "command", "command": "python3 \"$(dirname \"$(readlink -f \"$HOME/.local/bin/skill-config\")\")/precompact_skill_update.py\"", "timeout": 10}]}` (PostToolUse also takes `"matcher": "*"`), and under `hooks.SessionStart` an entry `{"matcher": "compact", "hooks": [{"type": "command", "command": "python3 \"$(dirname \"$(readlink -f \"$HOME/.local/bin/skill-config\")\")/compact_skill_update.py\"", "timeout": 10}]}` beside any existing entries (it finds the script through the skill-config link, so the command is the same on every node). [claude-only: SessionStart hook; fallback: another agent runs this section at the start of any run that resumes from a summary]

## 3. Trimming as we automate (K5, K7, K10)
- A step is trimmed only when its pointed item is **merged and verified live** (not on filing, not on draft).
- The session that verified the merge trims: replace the step's body with `Done by <slug> FF-n (since <date>).`, add a line to **Automated**, and say so in its report.
- Backstop for missed trims: loading a skill runs its check (`scripts/check_skill.py <skill dir>`, from the claude-skills repo once built [automated by: claude-skills entry]); until it exists, when you load a managed skill read its pointers and check each item's task state (queue folder / merged) before following a step whose item is merged - if merged, trim it first.
- Trimming never deletes history: the old step text goes to `archive/<date>/SKILL.md.before-trim` (feature-manager's habit).

## 4. Making a new skill
1. Grill the owner (grilling skill) on purpose, steps and limits; record the decisions in {WORK}/design-<topic>-<date>.md.
2. Write SKILL.md in the shape above. Every step gets its pointer; file the missing items.
3. **Required for every new skill (owner 2026-12-14): it goes into the skills repo before the work is called done.** A skill that is only a folder under `~/.claude/skills` exists on one machine, and nothing it learns reaches the others. Put it on a branch as `skills/<name>/` (machine values as placeholders), pass the privacy check (`python3 {REPOS}/agent-manager-skills-plugin/scripts/push_check.py`, run by `tests/test_skills_tree.py`), and carry it through review and the merge loop. After the merge, on each machine that runs Claude Code: `python3 {REPOS}/agent-manager-skills-plugin/scripts/move_skills.py link <name>` (or `ln -s` the repo folder where no local folder exists). Done means `ls -ld ~/.claude/skills/<name>` shows a link. A skill that must stay private (client or business data, section 5) is the one exception: say so in the report. [stays manual: judgement of what is private]
4. Add a line to the skill's design doc and the session report, saying the skill is in the repo (or why it is private).

## 5. The skills repo (K1, K8, K9, K12; renamed and merged 2026-12-08) [automated by: feature-forge skills-tab-on-the-dashboard-skills-nested-under-parents-each-step-marked-by-its-automation-state-dense-and-collapsible M1 item 1 (repo rename + move) and the merged claude-skills FF-1..FF-7 tasks]
Owner 2026-12-08: one skill system, repo `agent-manager-skills-plugin` (today still Grimmethy/claude-skills; its rename is that entry's first item), with the skills tab, roles, the skills event log and, later, skills run in the app on any agent. Design: {WORK}/design-skills-system-2026-12-08.md. The claude-skills entry is merged into it; add new skill-system items to the skills entry, not the old one.
Target: skills live in the open repo Grimmethy/claude-skills (MIT, noreply identity), symlinked into ~/.claude/skills. Private details become placeholders filled from a machine-local config not in the repo; client and business skills (read-project-feedback, fill-forge-slots and any naming clients) stay in a private folder; a push check (Cletus C1/C2 rules) blocks emails, tokens, client names and local paths. The owner reviews the cleaned repo once before the first push; pushes stay the owner's. Until the repo exists, edit skills in place and keep backups as `SKILL.md.bak-<date>-<why>`.

## Learned
- 2026-12-05 (session 445aea1f): created from the owner's skill-builder grill (K1-K15).
- 2026-12-05: never put personal names in tags, configs or a public skill; use roles.
- 2026-12-06 (session 5a0da114): A rule the owner states in chat (a standing yes, a retry limit) goes into the skill AND a memory note in the same turn. The memory names the skill line and the condition that retires the rule (usually a feature item merging). A scheduled or looping prompt cannot carry an approval: the permission check refuses prompts that pre-approve gated actions, so the prompt should point to the owner's words and the memory note instead.
- 2026-12-06: A lesson that names a filed fix gets a pointer to that task id, even when it is not a numbered step, so the trim backstop can find it once the fix merges.

- 2026-12-06 (session 9b2b0589): helper scripts written in a session scratchpad die with it. When a script gets used more than twice in a session, move it into the matching skill's scripts/ the same day; and ask the skill question again each time the work changes kind (owner had to prompt it after 13 FF entry updates and a new investigation workflow).

- 2026-12-08 (session 5a0da114): owner grill on the skills system (Q1-Q30): added `parents:` and `rare:` to the shape, role skills with Duties, the claude-only step marker, recorded use and the 60-day review; section 5 now points at the skills entry and the agent-manager-skills-plugin repo. Existing skills have no `parents:` line yet: the skills entry's M1 item 3 drafts the eight roles and every parents line (owner reviews the draft).
- 2026-12-10: the before-compaction hook fired for real at 479k tokens (70% of the learned 683k) in session 7c2da030 and the update was done with the detail still in context.
- 2026-12-10: precompact_skill_update.py bug: the transcript's last assistant record can carry model '<synthetic>' (a system-made message); the hook then misses the learned point, uses 160000 and fires all reminders at once (338%). Fix pending (ignore model names in angle brackets).
- 2026-12-14 (session cb40d18d): a skill made in a session is a plain local folder until a move task puts it in the repo, and nothing tells the owner: say so in the report and file the move. Move = stage the folder, `move_skills.py --from <stage> copy <name>` in a worktree (it runs the privacy check), test, review, merge, then keep the old folder under skills-backup and `move_skills.py link <name>`. Right before linking, diff the live folder against what was staged: another session may have added to it meanwhile (it had: a script and a line).

## Automated
(none yet)
- 2026-12-13 (session 42bb24e0): two gaps in the before-compaction update. (1) precompact_skill_update.py takes the smallest preTokens ever seen per model, manual /compact included: one hand compaction at 87936 made all three reminders fire near 62k-84k and then stay silent until the real point (~368k). (2) An idle session is compacted about 55 min after its last reply (idleCompaction, seen at 200k-260k); no hook event happens while idle and the SessionStart hook only adds text, so no update runs until the owner returns, after the detail is gone. Until the fix is merged, run section 2a at the end of a long stretch of work without waiting for a reminder.
- 2026-12-14 (session 42bb24e0): idle compaction is switched off ("idleCompaction": false in ~/.claude/settings.json) on the primary node and the second node, both on the owner's yes. A new machine that runs Claude Code needs the same line when its hooks are installed.
