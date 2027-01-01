# agent-manager-skills-plugin: tests/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## test

- `tests/test_answer_rule.py` -- It defines a unittest class verifying that two SKILL.md files contain specific answer-and-cite instructions.
- `tests/test_batch_run.py` -- Tests for batch_run.py using a fake PromptForge to verify job holding, releasing, and starting logic.
- `tests/test_cad_kit.py` -- Tests for cad_kit functions including overlaps, outside, sweep, write_package, and hit.
- `tests/test_chat_handler.py` -- Tests for the chat handler script covering new messages, done, reply, and show functions.
- `tests/test_chat_manager_chats.py` -- A Python unittest file testing the chats module's reply_after, wait, and list_chats functions with mock session data.
- `tests/test_collect_send_compact.py` -- A Python unittest file verifying a JavaScript snippet's path checks, dry-run behavior, and page logic.
- `tests/test_compact_skill_update.py` -- Tests for compact_skill_update.py covering compaction injection, bad input handling, non-compaction filtering, subprocess execution, and skill builder content.
- `tests/test_developer_skill_section.py` -- A Python unittest file that asserts a markdown page contains a Per-Entry Work section with specific phrases.
- `tests/test_feature_request_handler.py` -- A Python unittest file verifying the Feature Request Handler skill document contains required content and references.
- `tests/test_file_friction.py` -- Tests filing friction tasks via file_friction.py scripts and verifying the resulting records in a temp pipeline.
- `tests/test_file_friction_gate.py` -- Tests that file_friction.py --check reports entries when the dedupe gate hangs or exits without answering.
- `tests/test_forge_character.py` -- Tests for the character fill script using unittest with mocked API calls.
- `tests/test_goal_checker_unused_files.py` -- Python unittest file testing the unused_files script by creating temporary git repos and verifying its output.
- `tests/test_grill_topic_update.py` -- The file contains Python unittest tests for a skill usage log script with helper functions and test cases.
- `tests/test_hand_build_guard.py` -- Tests for hand_build_guard.py running the hook and record command as subprocesses in temp folders.
- `tests/test_hand_built_flag.py` -- A Python unittest file testing hand_built_flag.py by creating temp directories with checklists, ledgers, and archive files.
- `tests/test_move_skills.py` -- The file contains Python unittest cases for a move_skills script, testing copy and link operations with privacy checks.
- `tests/test_netconsole_after_network.py` -- The file contains Python unit tests for a netconsole script's parsing, dry-run, apply, and undo operations.
- `tests/test_peer_status_cli.py` -- The file contains unit tests for a peer_status script, including fake SSH and clock mocks.
- `tests/test_pipeline_pause_hook.py` -- Tests for pipeline_pause_hook.py covering pause detection, state management, and script output.
- `tests/test_plan_split_scripts.py` -- Tests three plan-split-patterns scripts on a fake Agent Manager checkout using unittest.
- `tests/test_precompact_skill_update.py` -- It contains Python unit tests for a script that triggers skill updates before context compaction.
- `tests/test_principles_headings.py` -- A Python test file that validates SKILL.md has ordered P-1 to P-24 headings with summary lines and Plan and Review check bullets.
- `tests/test_prior_art_facts.py` -- A Python unittest file testing the facts script with mocked fetches and assertions on output fields.
- `tests/test_push_check.py` -- A Python unittest file testing push_check.py and install_push_check.sh with rules, scanning, and git integration tests.
- `tests/test_review_reason.py` -- A Python unit test file for the review_reason module's reason function.
- `tests/test_roles_validator.py` -- It contains six test methods and one incomplete test method for a roles validator.
- `tests/test_search_guard.py` -- It contains Python unit tests asserting that search_guard refuses broad searches and allows bounded ones.
- `tests/test_shop_label_scripts.py` -- Python test file verifying that label and finish scripts use environment or skill-config values instead of literals.
- `tests/test_skill_commit.py` -- A Python unittest file testing scripts/skill_commit.py with a bare remote, two clones, git identity, and a rules file.
- `tests/test_skill_config.py` -- Tests for skill_config.py using temporary files and HOME, covering loading, commands, and installation.
- `tests/test_skill_reader.py` -- A Python unittest file testing a skill reader script with fixtures and malformed input cases.
- `tests/test_skill_usage_log.py` -- Tests for log path resolution in scripts/skill_usage_log.py using subprocess and temp directories.
- `tests/test_skills_tree.py` -- The file contains Python unit tests that validate skills directory contents including privacy, config, scripts, and SKILL.md frontmatter.
- `tests/test_student_teacher_skills.py` -- A Python test file checking Student and Teacher skill structure, duties, rules, and ROLES.md entries.
- `tests/test_unlinked_skills.py` -- Unit tests for scripts/unlinked_skills.py covering session start checks, private skills, and resume sources.
- `tests/test_wiki_find.py` -- A Python unittest file testing the wiki_find script with mock wiki index data.
<!-- wiki-index:end -->
