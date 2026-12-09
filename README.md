# agent-manager-skills-plugin

Managed Claude Code skills: each one is the hand-run version of a process the system will own. Steps name the feature that will automate them and are trimmed once it is merged and live (see `skill-builder/SKILL.md`).

Status: being set up. Skills move in here after the privacy pass (placeholders for machine paths, private skills kept out, a push check). Nothing is pushed until the owner reviews it.

## Push check

`scripts/push_check.py` blocks a push that would publish emails, tokens, local paths or private names (rules: `rules.example.toml`; the real file lives outside every repo at `~/.config/privacy-rules/rules.toml` or `$PRIVACY_RULES_FILE`). Install it as a repo's pre-push hook with `scripts/install_push_check.sh <repo>`; scan everything ever committed with `python3 scripts/push_check.py --repo <repo> --history`. Tests: `python3 -m unittest discover -s tests`.

## Machine values (placeholders)

Skills name no machine, path, host or business (principle P-22). A step that needs one writes a placeholder such as `{REPOS}`; each machine fills it from `~/.config/agent-manager-skills/config.toml` (or `$SKILLS_CONFIG`), outside the repo. `python3 scripts/skill_config.py install` links `~/.local/bin/skill-config` and creates that file from `config.example.toml`. Then `skill-config get REPOS`, `skill-config render <SKILL.md>`, `eval "$(skill-config env)"`, and `skill-config check <files>` (placeholders this machine lacks).
