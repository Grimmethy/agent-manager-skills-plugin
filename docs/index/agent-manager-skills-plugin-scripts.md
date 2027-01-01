# agent-manager-skills-plugin: scripts/

<!-- wiki-index:start -->
Back to the [[doc/index/agent-manager-skills-plugin|repo map]].

## skill

- `scripts/skill_commit.py` -- It defines a Python script that commits and pushes small skill edits with privacy checks and registry recording.
- `scripts/skill_config.py` -- It defines a CLI tool and Python module for managing TOML-based placeholder configurations with install, render, and check commands.
- `scripts/skill_reader.py` -- A Python module parsing SKILL.md frontmatter and numbered steps with automated-by or stays-manual pointers.
- `scripts/skill_usage_log.py` -- It defines a Python CLI that appends JSONL records and queries a skill usage log.

## other

- `scripts/compact_skill_update.py` -- A Python script that injects a skill-update instruction after context compaction.
- `scripts/hand_build_guard.py` -- A Python script that blocks source edits in registered projects unless owner words are recorded.
- `scripts/install_push_check.sh` -- Installs a pre-push git hook that executes push_check.py.
- `scripts/move_skills.py` -- A Python script with copy, link, and link-claude-md subcommands that manages skill folders and a CLAUDE.md symlink.
- `scripts/netconsole_after_network.py` -- A Python script that loads netconsole only after the wired network port is up via a NetworkManager dispatcher hook.
- `scripts/peer_status.py` -- A Python script that reads a peer Claude session's status over SSH and prints it as text or JSON.
- `scripts/pipeline_pause_hook.py` -- Python hook that prints a one-line notice to sessions when a pipeline pause marker appears or disappears.
- `scripts/precompact_skill_update.py` -- A Python script that injects a skill update instruction before context compaction by monitoring transcript usage.
- `scripts/push_check.py` -- A Python script that scans git repositories for private information using rules from a TOML file.
- `scripts/search_guard.py` -- A Python script that refuses broad filesystem search commands before they execute.
- `scripts/test_peer_status.py` -- Offline tests for peer_status.py using fake SSH and temp config and state directories.
- `scripts/unlinked_skills.py` -- Python script listing unlinked Claude Code skills and instructing the session to move them into the repo.
- `scripts/wiki_find.py` -- A Python script that searches a wiki index for files matching given words with various filtering options.
<!-- wiki-index:end -->
