#!/usr/bin/env python3
"""Claude Code SessionStart hook (matcher "compact"): after every context compaction, the session first updates the skills with what it learned.

Owner 2026-12-10: "every time a context compaction occurs ... it triggers a skill update first". A compaction keeps a summary and drops the detail, so the
lessons of the part that was just summarised are at risk. This hook runs right after the compaction (a PreCompact hook cannot ask the model to do anything),
and injects one instruction into the new context: do the skill-builder "After a context compaction" step before resuming, with the path of the full
transcript so nothing that was summarised away is out of reach.

Input (stdin, JSON from Claude Code): session_id, transcript_path, source ("compact"). Output (stdout, JSON): hookSpecificOutput.additionalContext.
It never fails the session: bad or missing input still yields the instruction (without a transcript path), and the exit code is always 0.
Installed in ~/.claude/settings.json on every owned node (skill-builder section 2a says how); the command finds this file through the skill-config link.
"""
import json
import sys


def instruction(payload):
    p = payload if isinstance(payload, dict) else {}
    transcript = str(p.get('transcript_path') or '').strip()
    session = str(p.get('session_id') or '').strip()
    where = f' The full transcript from before the compaction is at {transcript} (JSONL; read only what you need).' if transcript else ''
    return (
        'A context compaction just happened' + (f' (session {session})' if session else '') + '. '
        'Before you resume the task, do the skill update first: load the skill-builder skill and follow its section '
        '"2a. After a context compaction" (record every lesson from the work that was just summarised into the skill it belongs to and save it with '
        'skill_commit.py; update memory for facts that are not skill material). Then say in one line which skills you updated, or that there were no new '
        'lessons, and resume where the summary says you were.' + where
    )


def main(stdin=sys.stdin, stdout=sys.stdout):
    try:
        payload = json.loads(stdin.read() or '{}')
    except Exception:
        payload = {}
    if isinstance(payload, dict) and payload.get('source') not in (None, '', 'compact'):
        return 0  # registered for compactions only; a startup, resume or clear gets nothing from this hook
    stdout.write(json.dumps({'hookSpecificOutput': {'hookEventName': 'SessionStart', 'additionalContext': instruction(payload)}}))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
