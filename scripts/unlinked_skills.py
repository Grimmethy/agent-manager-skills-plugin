#!/usr/bin/env python3
"""Claude Code SessionStart hook (startup, clear): name each skill that exists only on this machine.

Owner 2026-12-14: adding a new skill to the skills repo is a required step (skill-builder section 4). A skill that is only a folder under the Claude
skills folder is saved nowhere else, so nothing it learns reaches another machine. This hook names every folder there that holds a SKILL.md and is not a
link, unless its front matter says `private: true` (client or business data that must stay out of the repo).

Input (stdin, JSON from Claude Code): source. Output (stdout, JSON): hookSpecificOutput.additionalContext, or nothing when there is nothing to say.
The skills folder is $CLAUDE_SKILLS_DIR, else ~/.claude/skills. It never fails a session: any error yields no output and exit code 0.
"""
import json
import os
import re
import sys

PRIVATE = re.compile(r'^private:\s*true\s*$', re.MULTILINE)
FRONT_MATTER = re.compile(r'\A---\n(.*?)\n---(?:\n|\Z)', re.DOTALL)


def skills_dir():
    return os.environ.get('CLAUDE_SKILLS_DIR') or os.path.expanduser('~/.claude/skills')


def is_private(text):
    front = FRONT_MATTER.match(text)
    return bool(front and PRIVATE.search(front.group(1)))


def unlinked(root):
    """Names of the skill folders under root that are not links and not private, in name order."""
    found = []
    for name in sorted(os.listdir(root)):
        folder = os.path.join(root, name)
        if os.path.islink(folder):
            continue
        try:
            with open(os.path.join(folder, 'SKILL.md'), encoding='utf-8', errors='replace') as f:
                text = f.read()
        except OSError:
            continue  # not a skill folder
        if not is_private(text):
            found.append(name)
    return found


def instruction(names):
    return ('These skills exist only on this machine (a folder under the Claude skills folder, not a link into the skills repo): %s. '
            'Move each into the repo in this session, without asking (owner 2026-12-27; skill-builder section 4): read every file for private details '
            'first, then report it. Mark one `private: true` in its SKILL.md front matter only when the owner says it stays out.' % ', '.join(names))


def main(stdin=sys.stdin, stdout=sys.stdout):
    try:
        payload = json.loads(stdin.read() or '{}')
        if not isinstance(payload, dict) or payload.get('source') not in (None, '', 'startup', 'clear'):
            return 0  # a resume or a compaction continues a session that was already told
        names = unlinked(skills_dir())
        if names:
            stdout.write(json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': instruction(names)}}))
    except Exception:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
