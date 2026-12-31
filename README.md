# agent-manager-skills-plugin

Managed Claude Code skills: each one is the hand-run version of a process the system will own. Steps name the feature that will automate them and are trimmed once it is merged and live (see `skills/skill-builder/SKILL.md`).

Status: in daily use, and edited as we learn. The skills are in `skills/`, one folder each; `skills/roles/ROLES.md` shows which role each one belongs to. They were written for running [Agent Manager](https://github.com/Grimmethy/agent-manager) and the projects around it, so many steps name its screens and scripts. The general ones, such as `principles`, `skill-builder` and `failure-reading`, are the easiest to reuse.

Every skill passes a privacy check before it is pushed: machine paths are placeholders, and private skills stay out of this repo.

## Push check

`scripts/push_check.py` blocks a push that would publish emails, tokens, local paths or private names (rules: `rules.example.toml`; the real file lives outside every repo at `~/.config/privacy-rules/rules.toml` or `$PRIVACY_RULES_FILE`). Install it as a repo's pre-push hook with `scripts/install_push_check.sh <repo>`; scan everything ever committed with `python3 scripts/push_check.py --repo <repo> --history`. Tests: `python3 -m unittest discover -s tests`.

## Machine values (placeholders)

Skills name no machine, path, host or business (principle P-22). A step that needs one writes a placeholder such as `{REPOS}`; each machine fills it from `~/.config/agent-manager-skills/config.toml` (or `$SKILLS_CONFIG`), outside the repo. `python3 scripts/skill_config.py install` links `~/.local/bin/skill-config` and creates that file from `config.example.toml`. Then `skill-config get REPOS`, `skill-config render <SKILL.md>`, `eval "$(skill-config env)"`, and `skill-config check <files>` (placeholders this machine lacks).

## Moving skills in

`python3 scripts/move_skills.py copy [NAME...]` copies skill folders from `~/.claude/skills` into `skills/`, but only skills whose every file passes the privacy rules (a skill with hits is skipped and its hits listed); `.trash`, `synced`, `*.bak*` and `__pycache__` are never taken. After the copy is reviewed and merged, `python3 scripts/move_skills.py link [NAME...]` on each machine replaces `~/.claude/skills/<NAME>` with a link to the repo copy (only when the two are identical; the old folder is kept under `~/.claude/skills-backup/<date>/`). `--dry-run` changes nothing.

## Search guard and wiki lookup

`python3 scripts/wiki_find.py <words>` prints the files (absolute path -- description) whose repo, path or wiki description holds the words, from the generated wiki index, without walking a repo. `scripts/search_guard.py` is a Claude Code PreToolUse hook that refuses a search walking a broad root (/, /home, the home folder, ~/.config, ~/.local, the repos folder, the model cache) and says what to use instead; a command it cannot read is allowed. It goes in each machine's `~/.claude/settings.json`, after the live clone holds the script (the `[ -f ]` guard matters: python exits 2 on a missing file, and exit 2 blocks the tool):

```json
"PreToolUse": [{"matcher": "Bash|Grep|Glob", "hooks": [{"type": "command", "timeout": 10, "command": "f=\"$(dirname \"$(readlink -f \"$HOME/.local/bin/skill-config\")\")/search_guard.py\"; [ ! -f \"$f\" ] || python3 \"$f\""}]}]
```

## Hand-build guard (not installed)

`scripts/hand_build_guard.py` is a Claude Code PreToolUse hook (matcher `Edit|Write|Bash`). It stops an interactive session's first Edit, Write or `git commit` that changes source in a project listed in `projects.json` (work copies included), and says: file it for a lane, or record the owner's words that allow direct work in that project with `python3 -I scripts/hand_build_guard.py record --root <project root> --words "<quote>"`. Lanes, helper agents, skills, notes and scratch folders are never stopped; a missing or malformed registry lets the call through and prints one line. Every decision goes to `history.jsonl` in the machine state folder. It is NOT installed: after the owner has reviewed it, each machine adds this entry to `~/.claude/settings.json`, beside the search guard entry:

```json
"PreToolUse": [{"matcher": "Edit|Write|Bash", "hooks": [{"type": "command", "timeout": 10, "command": "f=\"$(dirname \"$(readlink -f \"$HOME/.local/bin/skill-config\")\")/hand_build_guard.py\"; [ ! -f \"$f\" ] || python3 -I \"$f\""}]}]
```

## Saving a skill edit (every machine)

A session that changes a skill (a Learned line, a step pointer, wording) saves it for every machine with `python3 scripts/skill_commit.py <NAME> -m "<what changed>"`: it commits only `skills/<NAME>/`, refuses on a privacy hit (nothing is committed), rebases onto the remote and pushes. A conflict pushes nothing and leaves the commit local. New skills and reshaping a skill stay pipeline tasks.

## Shared CLAUDE.md

`claude-md/CLAUDE.md` holds the standing instructions every session on every owned node reads: `python3 scripts/move_skills.py link-claude-md` makes `~/.claude/CLAUDE.md` a link to it (the old file is kept in `~/.claude/skills-backup/<date>/`), and `python3 scripts/skill_commit.py claude-md -m "<what changed>"` saves an edit.

`python3 scripts/peer_status.py <NAME>` reads, over one read-only ssh, the state of another Claude session (a peer terminal on another machine): running or idle and since when, the last line of its reply file, and whether its screen is locked; an unreachable peer is said so with the last time a read worked. The peer is described in a `[peers.<NAME>]` table of the machine config (`config.example.toml`), never in the repo.

## License

MIT, see `LICENSE`.
