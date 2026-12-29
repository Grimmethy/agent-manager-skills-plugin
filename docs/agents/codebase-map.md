# Codebase Map

Where each file of agent-manager-skills-plugin is, and what it is for. Written once by the wiki index from git's file list; add or correct
rows by hand. The last column of each table, Context, holds wiki links only.

## Section 1 — root folder

| File | What it is for | Context |
|---|---|---|
| `.gitignore` | Excludes Python cache directories from version control. | [[doc/index/agent-manager-skills-plugin-root]] |
| `LICENSE` | It grants MIT license rights to use, copy, modify, merge, publish, distribute, sublicense, and sell the software. | [[doc/index/agent-manager-skills-plugin-root]] |
| `README.md` | It describes a plugin managing Claude Code skills with privacy checks, machine config placeholders, and cross-machine sync scripts. | [[doc/index/agent-manager-skills-plugin-root]] |
| `config.example.toml` | It defines machine-specific configuration placeholders and agent manager settings for a skill system. | [[doc/index/agent-manager-skills-plugin-root]] |
| `rules.example.toml` | It defines privacy rules with regex patterns and names to block emails, tokens, paths, and private IPs. | [[doc/index/agent-manager-skills-plugin-root]] |

## Section 2 — `claude-md/`

| File | What it is for | Context |
|---|---|---|
| `claude-md/CLAUDE.md` | Standing instructions for Claude Code sessions to use the phone UI and manage features through Feature Forge. | [[doc/index/agent-manager-skills-plugin-claude-md]] |

## Section 3 — `scripts/`

| File | What it is for | Context |
|---|---|---|
| `scripts/skill_commit.py` | It defines a Python script that commits and pushes small skill edits with privacy checks and registry recording. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/skill_config.py` | It defines a CLI tool and Python module for managing TOML-based placeholder configurations with install, render, and check commands. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/skill_reader.py` | A Python module parsing SKILL.md frontmatter and numbered steps with automated-by or stays-manual pointers. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/skill_usage_log.py` | An append-only JSONL log of skill update events with fields grill_id, skill, event, status, added_lines, dedup_of, and ts. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/compact_skill_update.py` | A Python script that injects a skill-update instruction after context compaction. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/install_push_check.sh` | Installs a pre-push git hook that executes push_check.py. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/move_skills.py` | A Python script with copy, link, and link-claude-md subcommands that manages skill folders and a CLAUDE.md symlink. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/precompact_skill_update.py` | A Python script that injects a skill update instruction before context compaction by monitoring transcript usage. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/netconsole_after_network.py` | Operator command for a node that already has netconsole: moves netconsole out of /etc/modules-load.d into a NetworkManager dispatcher hook that loads it on the 'up' event of the port named in the node's netconsole options. Dry run by default; --apply and --undo need administrator rights; run by the owner on the node. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/pipeline_pause_hook.py` | A UserPromptSubmit/PostToolUse hook that adds one line to a session when a picture run pauses the machine, and one line when the pause is over. Install in settings only with owner approval. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/push_check.py` | A Python script that scans git repositories for private information using rules from a TOML file. | [[doc/index/agent-manager-skills-plugin-scripts]] |
| `scripts/unlinked_skills.py` | It is a Python script that lists local Claude Code skill folders not linked to a repo and outputs an instruction to add them. | [[doc/index/agent-manager-skills-plugin-scripts]] |

## Section 4 — `skills/act-as-local-agent/`

| File | What it is for | Context |
|---|---|---|
| `skills/act-as-local-agent/SKILL.md` | A skill for manually walking one agent-manager task through its pipeline stages by performing the work directly. | [[doc/index/agent-manager-skills-plugin-skills-act-as-local-agent]] |

## Section 5 — `skills/act-as-local-agent/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/act-as-local-agent/scripts/carry_fill.py` | A Python script that fills a task record from a hand carry's committed worktree, pipeline queue, and notes. | [[doc/index/agent-manager-skills-plugin-skills-act-as-local-agent-scripts]] |
| `skills/act-as-local-agent/scripts/carry_review.sh` | Runs review-task.js on a task.json file and prints status, verdicts, blocked reason, and history details. | [[doc/index/agent-manager-skills-plugin-skills-act-as-local-agent-scripts]] |

## Section 6 — `skills/am-loop-builder/`

| File | What it is for | Context |
|---|---|---|
| `skills/am-loop-builder/SKILL.md` | A procedure for converting hand-run operator loops into reliable Agent Manager workers with dry-run validation. | [[doc/index/agent-manager-skills-plugin-skills-am-loop-builder]] |
| `skills/am-loop-builder/TEMPLATES.md` | Templates for an agent manager loop builder covering specs, evidence packs, ledgers, and task records. | [[doc/index/agent-manager-skills-plugin-skills-am-loop-builder]] |

## Section 7 — `skills/am-loop-builder/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/am-loop-builder/scripts/mutate.py` | A Python script that applies text mutations to a file, runs a test command, and reports which mutations the tests did not catch. | [[doc/index/agent-manager-skills-plugin-skills-am-loop-builder-scripts]] |
| `skills/am-loop-builder/scripts/post-verdict.sh` | Posts a branch verdict to a dashboard API and waits up to 900 seconds for it to be recorded. | [[doc/index/agent-manager-skills-plugin-skills-am-loop-builder-scripts]] |
| `skills/am-loop-builder/scripts/verify-branch.sh` | It is a bash script that compares changed files in a git branch against a local worktree and reports differences. | [[doc/index/agent-manager-skills-plugin-skills-am-loop-builder-scripts]] |

## Section 8 — `skills/backlog-processor/`

| File | What it is for | Context |
|---|---|---|
| `skills/backlog-processor/REFERENCE.md` | The file defines eight fields for backlog processing buckets and describes three buckets: unmerged branches, blocked tasks, and needs-clarification tasks. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor]] |
| `skills/backlog-processor/SKILL.md` | A procedure for a long-running backlog processor with file access that drains an agent-manager backlog bucket using git and test verification. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor]] |

## Section 9 — `skills/backlog-processor-chat-only/`

| File | What it is for | Context |
|---|---|---|
| `skills/backlog-processor-chat-only/SKILL.md` | A long-running backlog processor without file access that uses a chat plugin to drain branches and produce a friction list. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-chat-only]] |

## Section 10 — `skills/backlog-processor-chat-only/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/backlog-processor-chat-only/scripts/ask.mjs` | It automates sending chat messages via Playwright and saving responses to text files. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-chat-only-scripts]] |
| `skills/backlog-processor-chat-only/scripts/poll.sh` | Sleeps then runs node scripts to click Unmerged Branches, Unverified, and Workers, printing counts and heartbeats. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-chat-only-scripts]] |
| `skills/backlog-processor-chat-only/scripts/ui.mjs` | A Node.js script using Playwright to perform browser automation steps like screenshots, clicks, and text extraction against a dashboard. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-chat-only-scripts]] |

## Section 11 — `skills/backlog-processor/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/backlog-processor/scripts/ask.mjs` | It is a Node.js script that uses Playwright to send messages to a local chat API and save responses. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-scripts]] |
| `skills/backlog-processor/scripts/poll.sh` | Sleeps for a given number of minutes then prints unmerged branches counts, unverified list and lane heartbeats. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-scripts]] |
| `skills/backlog-processor/scripts/ui.mjs` | A Node.js script using Playwright to perform browser actions like screenshots, clicks, and text extraction against a dashboard. | [[doc/index/agent-manager-skills-plugin-skills-backlog-processor-scripts]] |

## Section 12 — `skills/build-loop/`

| File | What it is for | Context |
|---|---|---|
| `skills/build-loop/IMPROVEMENTS.md` | A running list of build-loop frictions with fixes, filed tasks, and tooling updates from 2026-11-04. | [[doc/index/agent-manager-skills-plugin-skills-build-loop]] |
| `skills/build-loop/SKILL.md` | A 1-minute loop that monitors a task, repairs it up to three times, and merges its branch once a verifier confirms it is ready. | [[doc/index/agent-manager-skills-plugin-skills-build-loop]] |

## Section 13 — `skills/build-loop/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/build-loop/scripts/test_loop_state.py` | A Python unittest file testing loop_state.py functions including slug, tick, backfill, and durations. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/test_merge_branch.py` | A Python test file defining unittest cases for a merge branch script. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/test_pidrun.py` | Tests pidrun start, stop, and stop with reused or missing pid files. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/test_task_status.py` | Tests remote_contains and hub_last_piece using real git repos and mock dashboard records. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/loop_state.py` | A Python module defining CLI commands and helpers for tracking build-loop task state, timing, and friction in JSON files. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/merge_branch.py` | A Python script that merges a branch via a dashboard API with locking, verification, and logging. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/mutate_strict.py` | A Python script that runs node tests against code mutations, counts rejections, and checks for state leaks. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/pidrun.py` | Manages background processes by exact PID with start, stop, and list commands using JSON pid files. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |
| `skills/build-loop/scripts/task_status.py` | A Python script that determines an agent-manager task's pipeline phase by searching queue directories and querying a dashboard API. | [[doc/index/agent-manager-skills-plugin-skills-build-loop-scripts]] |

## Section 14 — `skills/ceo/`

| File | What it is for | Context |
|---|---|---|
| `skills/ceo/SKILL.md` | A markdown file defining CEO goals G-1 through G-9 and weighing rules for automated feature prioritization. | [[doc/index/agent-manager-skills-plugin-skills-ceo]] |
| `skills/ceo/SKILL.md.bak-2026-12-18-before-g9` | A markdown file containing CEO goals and weighing rules for automated feature prioritization. | [[doc/index/agent-manager-skills-plugin-skills-ceo]] |
| `skills/ceo/layered-grill.md` | A protocol for eight roles to answer standing questions in rounds, with CEO approval, to produce a design document. | [[doc/index/agent-manager-skills-plugin-skills-ceo]] |

## Section 15 — `skills/ceo/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/ceo/scripts/rank_entries.py` | A Python script that gathers feature-forge entry facts and scores them by weighted criteria to produce a ranked proposal. | [[doc/index/agent-manager-skills-plugin-skills-ceo-scripts]] |

## Section 16 — `skills/character-forge/`

| File | What it is for | Context |
|---|---|---|
| `skills/character-forge/SKILL.md` | It describes an eight-step process for populating a character entry with images using CharacterForge and PromptForge. | [[doc/index/agent-manager-skills-plugin-skills-character-forge]] |

## Section 17 — `skills/character-forge/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/character-forge/scripts/forge_character.py` | A Python script with role definitions and functions to check, batch, and label character-forge entries. | [[doc/index/agent-manager-skills-plugin-skills-character-forge-scripts]] |

## Section 18 — `skills/chat-handler/`

| File | What it is for | Context |
|---|---|---|
| `skills/chat-handler/SKILL.md` | The file describes a chat handler process for a bot named Cletus, including steps, scripts, and learned rules. | [[doc/index/agent-manager-skills-plugin-skills-chat-handler]] |

## Section 19 — `skills/chat-handler/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/chat-handler/scripts/channel_overwrites.py` | The script prints Discord channel permission overwrites and optionally lists a member's roles. | [[doc/index/agent-manager-skills-plugin-skills-chat-handler-scripts]] |
| `skills/chat-handler/scripts/handler.py` | A Python script with functions to read Discord messages, post filtered replies, and record outcomes, plus a CLI. | [[doc/index/agent-manager-skills-plugin-skills-chat-handler-scripts]] |

## Section 20 — `skills/check-merge-ready-task/`

| File | What it is for | Context |
|---|---|---|
| `skills/check-merge-ready-task/SKILL.md` | A skill that checks if a task branch is safe to merge by verifying tests, mutations, and diff correctness. | [[doc/index/agent-manager-skills-plugin-skills-check-merge-ready-task]] |

## Section 21 — `skills/check-merge-ready-task/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/check-merge-ready-task/scripts/gather.py` | A Python script that fetches task status and prints check results as PASS, FAIL, or NOTE lines. | [[doc/index/agent-manager-skills-plugin-skills-check-merge-ready-task-scripts]] |
| `skills/check-merge-ready-task/scripts/hubcheck.py` | A Python module that checks HUB branch commits against their reviewed records by comparing diffs commit by commit. | [[doc/index/agent-manager-skills-plugin-skills-check-merge-ready-task-scripts]] |
| `skills/check-merge-ready-task/scripts/record_merge_review.py` | It stores reviewed merge commit evidence as JSON in a state directory after validating approval status and diff integrity. | [[doc/index/agent-manager-skills-plugin-skills-check-merge-ready-task-scripts]] |
| `skills/check-merge-ready-task/scripts/test_hubcheck.py` | A Python test file defining a Hub helper class and unittest cases for hubcheck.py. | [[doc/index/agent-manager-skills-plugin-skills-check-merge-ready-task-scripts]] |

## Section 22 — `skills/chrome-ui-session/`

| File | What it is for | Context |
|---|---|---|
| `skills/chrome-ui-session/SKILL.md` | A guide for driving a Brave browser via a Claude extension to verify or walkthrough web UIs. | [[doc/index/agent-manager-skills-plugin-skills-chrome-ui-session]] |

## Section 23 — `skills/chrome-ui-session/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/chrome-ui-session/scripts/dialog_audit.sh` | It searches for prompt, confirm, or alert calls in HTML and JavaScript files to identify native browser dialogs that would block extension commands. | [[doc/index/agent-manager-skills-plugin-skills-chrome-ui-session-scripts]] |
| `skills/chrome-ui-session/scripts/ensure_brave.sh` | It starts the Brave browser if not running and prints the process count or a startup message. | [[doc/index/agent-manager-skills-plugin-skills-chrome-ui-session-scripts]] |

## Section 24 — `skills/clear-reds/`

| File | What it is for | Context |
|---|---|---|
| `skills/clear-reds/SKILL.md` | The file defines a skill to triage and resolve stalled features on a Feature Forge board using specific commands and scripts. | [[doc/index/agent-manager-skills-plugin-skills-clear-reds]] |

## Section 25 — `skills/community-posts/`

| File | What it is for | Context |
|---|---|---|
| `skills/community-posts/SKILL.md` | It describes a skill for writing and posting daily Discord build logs to two channels. | [[doc/index/agent-manager-skills-plugin-skills-community-posts]] |

## Section 26 — `skills/customer-thank-you-insert/`

| File | What it is for | Context |
|---|---|---|
| `skills/customer-thank-you-insert/SKILL.md` | A skill document defining steps to create branded thank-you inserts with Square coupons for eBay buyers. | [[doc/index/agent-manager-skills-plugin-skills-customer-thank-you-insert]] |

## Section 27 — `skills/customer-thank-you-insert/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/customer-thank-you-insert/scripts/make_insert.py` | It is a Python script that generates a branded half-letter PDF thank-you insert with a coupon. | [[doc/index/agent-manager-skills-plugin-skills-customer-thank-you-insert-scripts]] |

## Section 28 — `skills/dev-manager/`

| File | What it is for | Context |
|---|---|---|
| `skills/dev-manager/SKILL.md` | The file defines a Dev Manager role that answers developer questions and escalates unresolved issues to the CEO. | [[doc/index/agent-manager-skills-plugin-skills-dev-manager]] |

## Section 29 — `skills/developer/`

| File | What it is for | Context |
|---|---|---|
| `skills/developer/SKILL.md` | A draft document defining the Developer role's purpose, duties, workflow, decision rights, and evidence rules. | [[doc/index/agent-manager-skills-plugin-skills-developer]] |

## Section 30 — `skills/email-handling/`

| File | What it is for | Context |
|---|---|---|
| `skills/email-handling/SKILL.md` | A markdown document defining email handling rules, steps, and safety guidelines for an agent. | [[doc/index/agent-manager-skills-plugin-skills-email-handling]] |

## Section 31 — `skills/feature-manager/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/PORTING.md` | It documents porting a feature-manager skill to another machine, including configuration and owner rules. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager]] |
| `skills/feature-manager/SKILL.md` | The file defines a feature-manager skill with rules, permissions, and a ghost-in-the-machine protocol. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager]] |

## Section 32 — `skills/feature-manager/archive/2026-12-04/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/archive/2026-12-04/SKILL.md.before-trim` | A markdown document containing rules and permissions for managing features in Feature Forge. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04]] |

## Section 33 — `skills/feature-manager/archive/2026-12-04/config/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/archive/2026-12-04/config/feeder.env.example` | It defines default environment variables for a feeder system including paths, URLs, and configuration values. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-config]] |

## Section 34 — `skills/feature-manager/archive/2026-12-04/references/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/archive/2026-12-04/references/handoff-2026-12-01.md` | A handoff document listing automated and manual tasks, file locations, and standing decisions for a feature manager skill. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-references]] |
| `skills/feature-manager/archive/2026-12-04/references/lane-feeder.md` | It describes a Python script that manages cloud lanes to work on pinned tasks for a configurable list of managed features. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-references]] |
| `skills/feature-manager/archive/2026-12-04/references/unattended-loop.md` | A guide for unattended loops managing many features in priority order on a timer when the owner cannot be asked. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-references]] |

## Section 35 — `skills/feature-manager/archive/2026-12-04/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/archive/2026-12-04/scripts/lane_feeder.py` | A Python script that assigns pinned tasks to idle cloud lanes from managed features, with configuration via environment variables. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-scripts]] |
| `skills/feature-manager/archive/2026-12-04/scripts/merge_carry.sh` | A bash script that waits for a branch, checks readiness, records a verdict, and attempts a fast-forward merge. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-scripts]] |
| `skills/feature-manager/archive/2026-12-04/scripts/wake_status.py` | A Python script that reads queue folders, dashboard routes, systemctl, git, a ledger and carry logs to print status sections. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-04-scripts]] |

## Section 36 — `skills/feature-manager/archive/2026-12-06/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/archive/2026-12-06/SKILL.md.before-standard-shape` | A skill document for a feature manager agent with rules, permissions, and operational procedures. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-archive-2026-12-06]] |

## Section 37 — `skills/feature-manager/config/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/config/managed-features.txt.example` | It lists one feature folder name for cloud lane management. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-config]] |

## Section 38 — `skills/feature-manager/references/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/references/dashboard-health.md` | It describes dashboard health checks, high-load incident fixes, restart procedures, and profiling guidance. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/facts.md` | The file lists repos, web addresses, queue states, dashboard routes, workers, logs, and disk rules. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/feature-forge-ui.md` | The file describes filing feature requests through a Feature Forge UI with search, interview, and lane steps. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/friction.md` | A guide for filing friction tasks with rules, a filing script, a task template, and seven known open frictions. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/hand-carry.md` | A hand-carry procedure for building a single change in a scratch worktree, writing a spec, and submitting it for review. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/history.md` | A dated log of findings about a feature manager role, merge loop, and dashboard issues from November 2026. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/lanes-and-projects.md` | The file describes lane assignment, project switching, and task processing for a feature management system. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/merging.md` | It describes a merge pipeline, troubleshooting unmerged branches, a merge_ready script, verdicts, and manual git merging. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/peer-standing-queue.md` | A standing queue and answers for a peer terminal to reduce idle time between manager check-ins. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |
| `skills/feature-manager/references/unblocking.md` | A reference document listing procedures for unblocking managed work, handling idle lanes, and lessons from specific incidents. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-references]] |

## Section 39 — `skills/feature-manager/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/feature-manager/scripts/restart_drain.sh` | A bash script that SIGTERMs a pipeline-ops drain process and waits for its replacement. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/restart_watchdog.py` | A Python script that restarts a queue watchdog process by sending signals to its PID and launching a new instance. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/boxed.sh` | It defines a shell script that runs commands inside a PID namespace using unshare and setsid. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/carry.sh` | It is a bash script that runs a single hand-carried change through the real review pipeline and places it in the approved queue if approved. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/checkin.sh` | A bash script that prints system pressure, health, port status, watchdog status, checker ledger, friction IDs, and top processes. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/checkoff_candidates.py` | Reads Feature Forge checklist items and categorizes them by task archive status into tick, lost work, or cannot tell piles. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/dash.sh` | A bash script managing an Agent Manager dashboard with health, stop, start, restart, and watch commands. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/event_watch.py` | It tails queue-event journals and an overseer log, filtering by watched IDs and emitting matching events every five seconds. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/feature_status.py` | Prints one line per feature showing its queue state, dependencies, branch status, and items needing attention. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/file_friction.py` | It imports runpy and executes a file_friction.py script from the friction-report skill directory. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/fill_record.py` | A Python script that validates a spec and writes a task record with orient, plan, criteria, diff, and summary. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/kill_orphan.sh` | A bash script that stops one orphaned test child process owned by the current user. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/merge_ready.sh` | A bash script that checks if a branch is ready to merge by verifying its diff, testing a trial merge, and submitting a merge request. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/overview.py` | It prints a table of Feature Forge features showing merged counts, repositories, and stalled or unclaimed items. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/record_verdict.py` | It is a Python script that posts a branch verdict to a local API endpoint. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |
| `skills/feature-manager/scripts/review_reason.py` | Prints why a review did not approve using a record and review log. | [[doc/index/agent-manager-skills-plugin-skills-feature-manager-scripts]] |

## Section 40 — `skills/ff-entry-update/`

| File | What it is for | Context |
|---|---|---|
| `skills/ff-entry-update/SKILL.md` | A manual procedure for updating Feature Forge entries through the dashboard Grill, including steps, rules, and automation references. | [[doc/index/agent-manager-skills-plugin-skills-ff-entry-update]] |

## Section 41 — `skills/ff-entry-update/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/ff-entry-update/scripts/diff_check.py` | Prints a summary of the last Grill reply's checklist-diff including operations, IDs, titles, dependencies, and piece titles. | [[doc/index/agent-manager-skills-plugin-skills-ff-entry-update-scripts]] |
| `skills/ff-entry-update/scripts/filed_count.py` | Prints per item: filed pieces over all pieces, whether the item body has a Milestone line, and the item ID and title. | [[doc/index/agent-manager-skills-plugin-skills-ff-entry-update-scripts]] |
| `skills/ff-entry-update/scripts/grill_wait.py` | Waits for a settled Grill assistant reply and prints proposed checklist-diff operations or the reply text. | [[doc/index/agent-manager-skills-plugin-skills-ff-entry-update-scripts]] |

## Section 42 — `skills/fill-forge-slots/`

| File | What it is for | Context |
|---|---|---|
| `skills/fill-forge-slots/SKILL.md` | A manual for scripts that batch-generate images for library forge entries via PromptForge and CharacterForge APIs. | [[doc/index/agent-manager-skills-plugin-skills-fill-forge-slots]] |

## Section 43 — `skills/first-pass-success/`

| File | What it is for | Context |
|---|---|---|
| `skills/first-pass-success/SKILL.md` | The file describes a skill for improving first-pass success rates by identifying and fixing source causes of build failures. | [[doc/index/agent-manager-skills-plugin-skills-first-pass-success]] |

## Section 44 — `skills/friction-report/`

| File | What it is for | Context |
|---|---|---|
| `skills/friction-report/SKILL.md` | A skill defining how to file friction reports as Agent Manager tasks after searching for existing requests. | [[doc/index/agent-manager-skills-plugin-skills-friction-report]] |

## Section 45 — `skills/friction-report/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/friction-report/scripts/file_friction.py` | It is a Python script that files friction tasks and checks for duplicates. | [[doc/index/agent-manager-skills-plugin-skills-friction-report-scripts]] |

## Section 46 — `skills/friction-run/`

| File | What it is for | Context |
|---|---|---|
| `skills/friction-run/SKILL.md` | A procedure for unattended execution of a task list with snapshotting, logging, staleness checks, and handoff. | [[doc/index/agent-manager-skills-plugin-skills-friction-run]] |

## Section 47 — `skills/friction-run/references/`

| File | What it is for | Context |
|---|---|---|
| `skills/friction-run/references/successor-brief.md` | A successor agent brief template with standing rules for a long unattended clear-down of fix tasks. | [[doc/index/agent-manager-skills-plugin-skills-friction-run-references]] |

## Section 48 — `skills/grill-topic/`

| File | What it is for | Context |
|---|---|---|
| `skills/grill-topic/SKILL.md` | A skill that grills owners on plans with numbered questions, layered roles, and saved decisions. | [[doc/index/agent-manager-skills-plugin-skills-grill-topic]] |

## Section 49 — `skills/image-generation-handler/`

| File | What it is for | Context |
|---|---|---|
| `skills/image-generation-handler/SKILL.md` | A skill describing how to run a queued picture batch from preflight through report using PromptForge scripts. | [[doc/index/agent-manager-skills-plugin-skills-image-generation-handler]] |

## Section 50 — `skills/image-generation-handler/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/image-generation-handler/scripts/batch_run.py` | A Python script that runs a queued PromptForge picture batch with preflight checks, test pictures, and reporting. | [[doc/index/agent-manager-skills-plugin-skills-image-generation-handler-scripts]] |

## Section 51 — `skills/investigate-discard/`

| File | What it is for | Context |
|---|---|---|
| `skills/investigate-discard/SKILL.md` | A read-only skill to investigate discarded branches, classify root causes, and append cases to a grill-bot ledger. | [[doc/index/agent-manager-skills-plugin-skills-investigate-discard]] |

## Section 52 — `skills/investigate-discard/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/investigate-discard/scripts/append_case.py` | It is a Python script that appends one investigated discard case to a JSON Lines ledger file. | [[doc/index/agent-manager-skills-plugin-skills-investigate-discard-scripts]] |
| `skills/investigate-discard/scripts/covering_diff.py` | A Python script that finds tests referencing changed files and reports new failures on a branch. | [[doc/index/agent-manager-skills-plugin-skills-investigate-discard-scripts]] |
| `skills/investigate-discard/scripts/gather_discard.py` | A Python script that gathers read-only evidence about a discarded agent branch via git and pipeline queue files. | [[doc/index/agent-manager-skills-plugin-skills-investigate-discard-scripts]] |

## Section 53 — `skills/lot-matching/`

| File | What it is for | Context |
|---|---|---|
| `skills/lot-matching/SKILL.md` | A skill for matching loose inventory items to their purchase lots using eBay history and a Books database. | [[doc/index/agent-manager-skills-plugin-skills-lot-matching]] |

## Section 54 — `skills/machine-onboarding/`

| File | What it is for | Context |
|---|---|---|
| `skills/machine-onboarding/SKILL.md` | A skill document describing machine onboarding steps for Agent Manager, covering access, model servers, tunnels, lanes, and teardown. | [[doc/index/agent-manager-skills-plugin-skills-machine-onboarding]] |

## Section 55 — `skills/machine-onboarding/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/machine-onboarding/scripts/machine-lanes.py` | A Python script managing agent-manager lanes.json entries for Ollama machines with check, export, on, off, remove, and status commands. | [[doc/index/agent-manager-skills-plugin-skills-machine-onboarding-scripts]] |
| `skills/machine-onboarding/scripts/ollama-servers.sh` | It installs Ollama, pulls a model, and starts N servers on sequential ports with verification. | [[doc/index/agent-manager-skills-plugin-skills-machine-onboarding-scripts]] |
| `skills/machine-onboarding/scripts/tunnel.sh` | It is a bash script that maintains an SSH tunnel with automatic reconnection. | [[doc/index/agent-manager-skills-plugin-skills-machine-onboarding-scripts]] |

## Section 56 — `skills/marketing/`

| File | What it is for | Context |
|---|---|---|
| `skills/marketing/SKILL.md` | The file defines a Marketing role with duties, rules, and neighbors for social media and campaigns. | [[doc/index/agent-manager-skills-plugin-skills-marketing]] |

## Section 57 — `skills/modding-investigation/`

| File | What it is for | Context |
|---|---|---|
| `skills/modding-investigation/SKILL.md` | A skill for investigating game and firmware structure using Ghidra, with steps for source analysis and private reporting. | [[doc/index/agent-manager-skills-plugin-skills-modding-investigation]] |

## Section 58 — `skills/node-ops/`

| File | What it is for | Context |
|---|---|---|
| `skills/node-ops/SKILL.md` | The file describes SSH-based node operations including read-only checks, staging, service restarts, and remote terminal setup. | [[doc/index/agent-manager-skills-plugin-skills-node-ops]] |

## Section 59 — `skills/node-ops/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/node-ops/scripts/peer_nudge.sh` | Nudges a peer Claude terminal via SSH when idle or quiet, printing NUDGED, OK-ACTIVE, or ERROR. | [[doc/index/agent-manager-skills-plugin-skills-node-ops-scripts]] |

## Section 60 — `skills/pf-client-feedback/`

| File | What it is for | Context |
|---|---|---|
| `skills/pf-client-feedback/SKILL.md` | The file describes a skill for handling Property Forager client feedback from support tickets and Cletus conversations. | [[doc/index/agent-manager-skills-plugin-skills-pf-client-feedback]] |

## Section 61 — `skills/pf-client-feedback/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/pf-client-feedback/scripts/cletus_gateway_harness.py` | A Python script that runs a Cletus adversarial harness through a signed gateway and writes a report. | [[doc/index/agent-manager-skills-plugin-skills-pf-client-feedback-scripts]] |
| `skills/pf-client-feedback/scripts/pf-cletus-chats.mjs` | A Node.js script that fetches Ask Cletus conversation sessions from an internal admin API and prints them. | [[doc/index/agent-manager-skills-plugin-skills-pf-client-feedback-scripts]] |

## Section 62 — `skills/plan-split-patterns/`

| File | What it is for | Context |
|---|---|---|
| `skills/plan-split-patterns/SKILL.md` | The file describes patterns for decomposing tasks to reduce hub splits during builds. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns]] |

## Section 63 — `skills/plan-split-patterns/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/plan-split-patterns/scripts/analyze.py` | It is a Python script that analyzes split records and writes one row per record to SPLIT_OUT/rows.json. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts]] |
| `skills/plan-split-patterns/scripts/hub_cost.py` | It prints a table of piece names, stages, approval times, wait times, and counts of drafts, blocks, and requeues. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts]] |
| `skills/plan-split-patterns/scripts/probe.py` | It reads JSON task records from a queue directory, deduplicates by id, counts keys, and saves them to a pickle file. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts]] |
| `skills/plan-split-patterns/scripts/size_check.py` | A Python script that checks draft sizes and validates that each draft body names exactly one source file. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts]] |
| `skills/plan-split-patterns/scripts/tables.py` | It is a Python script that processes JSON data to generate split rate statistics by feature and outputs them to a text file. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts]] |

## Section 64 — `skills/plan-split-patterns/scripts/replay/`

| File | What it is for | Context |
|---|---|---|
| `skills/plan-split-patterns/scripts/replay/index.py` | It reads hub files, filters them, counts properties, and writes hubs.json. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts-replay]] |
| `skills/plan-split-patterns/scripts/replay/replay.js` | A Node script that replays a size check on a hub's original request using an in-memory task copy. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts-replay]] |
| `skills/plan-split-patterns/scripts/replay/run.py` | Builds a sample of tasks and replays each one, appending results to results.jsonl. | [[doc/index/agent-manager-skills-plugin-skills-plan-split-patterns-scripts-replay]] |

## Section 65 — `skills/principles/`

| File | What it is for | Context |
|---|---|---|
| `skills/principles/SKILL.md` | A markdown file listing 21 numbered software principles with status, purpose, usage steps, and detailed descriptions. | [[doc/index/agent-manager-skills-plugin-skills-principles]] |
| `skills/principles/SKILL.md.bak-2026-12-11-labels` | A principles file with 21 numbered rules for building software, including triggers over polls and preferring Rust. | [[doc/index/agent-manager-skills-plugin-skills-principles]] |
| `skills/principles/SKILL.md.bak-2026-12-13-before-p24` | A principles file with 21 numbered rules for building software, including planning and review steps. | [[doc/index/agent-manager-skills-plugin-skills-principles]] |

## Section 66 — `skills/read-project-feedback/`

| File | What it is for | Context |
|---|---|---|
| `skills/read-project-feedback/SKILL.md` | This SKILL.md describes a retired skill replaced on 2026-12-07 by pf-client-feedback. | [[doc/index/agent-manager-skills-plugin-skills-read-project-feedback]] |

## Section 67 — `skills/read-project-feedback/archive/2026-12-07/`

| File | What it is for | Context |
|---|---|---|
| `skills/read-project-feedback/archive/2026-12-07/SKILL.md.before-retire` | A retired skill for reading Property Forager client feedback tickets via an admin API. | [[doc/index/agent-manager-skills-plugin-skills-read-project-feedback-archive-2026-12-07]] |

## Section 68 — `skills/repo-examination/`

| File | What it is for | Context |
|---|---|---|
| `skills/repo-examination/SKILL.md` | It describes a nine-step process for examining GitHub repos to decide feature usage levels. | [[doc/index/agent-manager-skills-plugin-skills-repo-examination]] |

## Section 69 — `skills/review-holds/`

| File | What it is for | Context |
|---|---|---|
| `skills/review-holds/SKILL.md` | A skill to review hold pool items via a grill-bot review screen, pre-screening with signals, verifying, and sending merge or discard verdicts. | [[doc/index/agent-manager-skills-plugin-skills-review-holds]] |

## Section 70 — `skills/review-holds/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/review-holds/scripts/prescreen.py` | It is a Python script that pre-screens undecided holds by gathering discard signals and covering test differentials. | [[doc/index/agent-manager-skills-plugin-skills-review-holds-scripts]] |
| `skills/review-holds/scripts/send_verdicts.py` | Sends merge or discard verdicts from a review screen to a dashboard, recording attempts in a JSONL file. | [[doc/index/agent-manager-skills-plugin-skills-review-holds-scripts]] |
| `skills/review-holds/scripts/view.py` | It reads review hold data and prints project diffs between base and feature branches. | [[doc/index/agent-manager-skills-plugin-skills-review-holds-scripts]] |

## Section 71 — `skills/roles/`

| File | What it is for | Context |
|---|---|---|
| `skills/roles/README.md` | A markdown file documenting role definitions, validation scripts, and procedures for adding or modifying skills. | [[doc/index/agent-manager-skills-plugin-skills-roles]] |
| `skills/roles/ROLES.md` | It defines a YAML schema and entries for role skills with id, role, parents, and state fields. | [[doc/index/agent-manager-skills-plugin-skills-roles]] |
| `skills/roles/validate_roles.py` | A Python script that validates a skills/roles/ROLES.md file for missing directories, missing SKILL.md files, unknown parent references, and circular dependencies. | [[doc/index/agent-manager-skills-plugin-skills-roles]] |

## Section 72 — `skills/security/`

| File | What it is for | Context |
|---|---|---|
| `skills/security/SKILL.md` | A security oversight skill definition with purpose, duties, rules, and neighbor roles. | [[doc/index/agent-manager-skills-plugin-skills-security]] |

## Section 73 — `skills/session-startup/`

| File | What it is for | Context |
|---|---|---|
| `skills/session-startup/SKILL.md` | A skill documenting manual startup steps for a system after reboot, crash, or power cut. | [[doc/index/agent-manager-skills-plugin-skills-session-startup]] |

## Section 74 — `skills/session-startup/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/session-startup/scripts/startup_status.sh` | It prints one line per component showing dashboard, pipeline daemons, worker lanes, plugin servers, user services, and IO pressure status. | [[doc/index/agent-manager-skills-plugin-skills-session-startup-scripts]] |

## Section 75 — `skills/skill-builder/`

| File | What it is for | Context |
|---|---|---|
| `skills/skill-builder/SKILL.md` | The file describes rules for creating and managing skills, including their structure, automation, and context compaction handling. | [[doc/index/agent-manager-skills-plugin-skills-skill-builder]] |

## Section 76 — `skills/system-optimization/`

| File | What it is for | Context |
|---|---|---|
| `skills/system-optimization/SKILL.md` | The file describes a system optimization skill for investigating and streamlining CPU, disk IO, and memory issues across multiple machines. | [[doc/index/agent-manager-skills-plugin-skills-system-optimization]] |

## Section 77 — `skills/system-optimization/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/system-optimization/scripts/idle_drains.sh` | Moves background drain processes to idle IO class and nice 10, with a dry run option. | [[doc/index/agent-manager-skills-plugin-skills-system-optimization-scripts]] |
| `skills/system-optimization/scripts/io_snap.py` | A Python script that snapshots I/O pressure, per-disk load, and top processes by bytes, syscalls, and CPU seconds. | [[doc/index/agent-manager-skills-plugin-skills-system-optimization-scripts]] |

## Section 78 — `skills/uxforge-walkthrough/`

| File | What it is for | Context |
|---|---|---|
| `skills/uxforge-walkthrough/SKILL.md` | A skill for manually driving UI flows, recording friction points, and producing scenario files and fix tasks. | [[doc/index/agent-manager-skills-plugin-skills-uxforge-walkthrough]] |

## Section 79 — `skills/verify-unmerged-branches/`

| File | What it is for | Context |
|---|---|---|
| `skills/verify-unmerged-branches/SKILL.md` | A skill for verifying unmerged branches in agent-manager, producing merge/hold/fix/discard verdicts per branch. | [[doc/index/agent-manager-skills-plugin-skills-verify-unmerged-branches]] |

## Section 80 — `skills/verify-unmerged-branches/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/verify-unmerged-branches/scripts/candcheck.py` | A Python script that mechanically checks candidate sections added by a branch against a base document. | [[doc/index/agent-manager-skills-plugin-skills-verify-unmerged-branches-scripts]] |
| `skills/verify-unmerged-branches/scripts/discard_stats.py` | A Python script computing discard and merge rates per task family from branch-verdict stores and model call statistics. | [[doc/index/agent-manager-skills-plugin-skills-verify-unmerged-branches-scripts]] |
| `skills/verify-unmerged-branches/scripts/post_verdicts.py` | Records verdicts from a JSON file, posts them to a dashboard API, and lists unverified branches. | [[doc/index/agent-manager-skills-plugin-skills-verify-unmerged-branches-scripts]] |
| `skills/verify-unmerged-branches/scripts/todo.py` | Lists unmerged branches needing a verdict across all projects and writes them to a JSON file. | [[doc/index/agent-manager-skills-plugin-skills-verify-unmerged-branches-scripts]] |

## Section 81 — `skills/worker-tuning/`

| File | What it is for | Context |
|---|---|---|
| `skills/worker-tuning/SKILL.md` | A skill describing nine manual steps to tune a worker's model answers by writing judgements, checking evidence, and fixing faults. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning]] |

## Section 82 — `skills/worker-tuning/logs/`

| File | What it is for | Context |
|---|---|---|
| `skills/worker-tuning/logs/cletus-discord.md` | The file logs Cletus chat bot test cases, faults, and fixes for a Discord bot. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-logs]] |
| `skills/worker-tuning/logs/cletus.md` | Logs of assistant faults and fixes in a property app, with a harness directory and live runs. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-logs]] |
| `skills/worker-tuning/logs/grill-bot.md` | A table of faults and fixes for a grill bot, plus notes on which replay tools are usable. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-logs]] |
| `skills/worker-tuning/logs/hub-splits.md` | A log of hub split cause analysis runs with proposed fixes, results, and case answers. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-logs]] |
| `skills/worker-tuning/logs/yield.md` | The file lists faults, fixes, and case results for a yield worker's first build failures on 2026-12-14 and 2026-12-15. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-logs]] |

## Section 83 — `skills/worker-tuning/scripts/`

| File | What it is for | Context |
|---|---|---|
| `skills/worker-tuning/scripts/yield_packs.js` | A Node script that prints evidence packs for failed first builds or one-line summaries grouped by key. | [[doc/index/agent-manager-skills-plugin-skills-worker-tuning-scripts]] |

## Section 84 — `tests/`

| File | What it is for | Context |
|---|---|---|
| `tests/test_answer_rule.py` | It defines a unittest class verifying that two SKILL.md files contain specific answer-and-cite instructions. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_batch_run.py` | Tests for batch_run.py using a fake PromptForge to verify job holding, releasing, and starting logic. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_chat_handler.py` | Tests for a chat handler script, covering new messages, done, reply, and listed request behaviors. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_compact_skill_update.py` | Tests for compact_skill_update.py covering compaction injection, bad input handling, non-compaction filtering, subprocess execution, and skill builder content. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_file_friction.py` | Tests filing friction tasks via file_friction.py scripts and verifying the resulting records in a temp pipeline. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_file_friction_gate.py` | Tests that file_friction.py --check reports entries when the dedupe gate hangs or exits without answering. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_forge_character.py` | Tests for the character fill script using unittest with mocked API calls. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_grill_topic_update.py` | It contains Python unittest tests for a skill usage log script, covering append, pending, and summary commands. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_move_skills.py` | The file contains Python unittest cases for a move_skills script, testing copy and link operations with privacy checks. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_plan_split_scripts.py` | Tests three plan-split-patterns scripts on a fake Agent Manager checkout using unittest. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_precompact_skill_update.py` | It contains Python unit tests for a script that triggers skill updates before context compaction. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_push_check.py` | Tests for push_check.py and install_push_check.sh using unittest with temporary git repos. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_review_reason.py` | A Python unit test file for the review_reason module's reason function. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_roles_validator.py` | Tests for validate_roles.py covering valid roles, missing files, broken references, missing SKILL.md, and circular dependencies. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_skill_commit.py` | A Python unittest file testing scripts/skill_commit.py with a bare remote, two clones, git identity, and a rules file. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_skill_config.py` | Tests for skill_config.py using temporary files and HOME, covering loading, commands, and installation. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_skill_reader.py` | A Python unittest file testing a skill reader script with fixtures and malformed input cases. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_skills_tree.py` | A Python unittest file that checks skills for privacy, placeholder usage, script syntax, and SKILL.md frontmatter naming. | [[doc/index/agent-manager-skills-plugin-tests]] |
| `tests/test_unlinked_skills.py` | Unit tests for scripts/unlinked_skills.py covering session start checks, private skills, and resume sources. | [[doc/index/agent-manager-skills-plugin-tests]] |
