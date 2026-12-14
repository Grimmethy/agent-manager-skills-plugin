#!/usr/bin/env python3
"""Claude Code hook (PostToolUse and UserPromptSubmit): do the skill update BEFORE a context compaction, while the detail is still in context.

Owner 2026-12-10: "The compaction hook needs to happen before compaction happens otherwise you lose the very data we're trying to preserve."
The SessionStart (compact) hook (compact_skill_update.py) only runs after the summary is written. A PreCompact hook cannot make the model do
anything. So this hook watches how full the context is and, when it nears the point where the session compacts, injects one instruction:
do the skill-builder section 2a update now, then go on with the task.

How full: the usage of the last assistant message in the transcript (input + cache creation + cache read tokens). Where it compacts: learned
from the transcript's own compact_boundary records (compactMetadata.preTokens, the lowest seen), per model, kept in a small state file. Only a compaction
that happened because the context was full counts: not one typed by hand (trigger manual), and not one of an idle session (SKILL_UPDATE_IDLE_MINUTES or more
after the last reply, default 50; measured 2026-12-13 on 103 auto compactions: 73 within 20 minutes, 30 between 53 and 57, none between). Until a model has
compacted that way once, SKILL_UPDATE_COMPACT_AT (default 160000) is assumed. It fires once per level (default 0.70, 0.85 and 0.95 of that point,
owner 2026-12-10; override with SKILL_UPDATE_LEVELS="0.7,0.85,0.95") per context segment; a compaction starts a new segment.

The transcript is read incrementally (from the byte offset of the last run), so a long session costs only its new lines per call.
State: $SKILL_UPDATE_STATE_DIR (default ~/.local/state/skill-update-hook): <session>.json and compact-points-v2.json (the first file also learned from hand
typed and idle compactions, so it is no longer read).
It never fails the session: any error yields no output and exit code 0.
Installed in ~/.claude/settings.json on every owned node next to the compact hook (skill-builder section 2a says how).
"""
import json
import os
import sys
from datetime import datetime

DEFAULT_COMPACT_AT = 160000
DEFAULT_LEVELS = (0.70, 0.85, 0.95)
DEFAULT_IDLE_MINUTES = 50  # see the module text: the gap that tells an idle compaction from a full one


def state_dir():
    return os.environ.get('SKILL_UPDATE_STATE_DIR') or os.path.expanduser('~/.local/state/skill-update-hook')


def levels():
    raw = os.environ.get('SKILL_UPDATE_LEVELS', '')
    try:
        vals = sorted(float(x) for x in raw.split(',') if x.strip())
        vals = [v for v in vals if 0 < v < 1]
        return tuple(vals) or DEFAULT_LEVELS
    except ValueError:
        return DEFAULT_LEVELS


def default_compact_at():
    try:
        return int(os.environ.get('SKILL_UPDATE_COMPACT_AT') or DEFAULT_COMPACT_AT)
    except ValueError:
        return DEFAULT_COMPACT_AT


def idle_minutes():
    try:
        return float(os.environ.get('SKILL_UPDATE_IDLE_MINUTES') or DEFAULT_IDLE_MINUTES)
    except ValueError:
        return DEFAULT_IDLE_MINUTES


def minutes_between(a, b):
    """Minutes from timestamp a to timestamp b, or None when either is missing or unreadable."""
    try:
        x, y = (datetime.fromisoformat(str(t).replace('Z', '+00:00')) for t in (a, b))
        return (y - x).total_seconds() / 60
    except (ValueError, TypeError):
        return None


def filled_the_context(record, last_reply_at):
    """True when this compact_boundary tells where a full context compacts."""
    if (record.get('compactMetadata') or {}).get('trigger') != 'auto':
        return False
    gap = minutes_between(last_reply_at, record.get('timestamp'))
    return gap is None or gap < idle_minutes()


def load(path, empty):
    try:
        with open(path) as f:
            v = json.load(f)
        return v if isinstance(v, dict) else empty
    except Exception:
        return empty


def save(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + '.tmp'
    with open(tmp, 'w') as f:
        json.dump(value, f)
    os.replace(tmp, path)


def usage_tokens(u):
    if not isinstance(u, dict):
        return None
    return int(u.get('input_tokens') or 0) + int(u.get('cache_creation_input_tokens') or 0) + int(u.get('cache_read_input_tokens') or 0)


def scan(transcript, st, points):
    """Read the transcript from st['offset'] on; update tokens, model, segment and the learned compaction points."""
    size = os.path.getsize(transcript)
    if size < st.get('offset', 0):
        st.update(offset=0, tokens=0, fired=[])  # a rewritten transcript: start over
    with open(transcript, 'rb') as f:
        f.seek(st.get('offset', 0))
        data = f.read()
    end = data.rfind(b'\n')
    if end < 0:
        return
    st['offset'] = st.get('offset', 0) + end + 1
    for line in data[:end].split(b'\n'):
        try:
            r = json.loads(line)
        except Exception:
            continue
        if not isinstance(r, dict):
            continue
        if r.get('type') == 'system' and r.get('subtype') == 'compact_boundary':
            pre = (r.get('compactMetadata') or {}).get('preTokens')
            model = st.get('model')
            if model and isinstance(pre, int) and pre > 0 and filled_the_context(r, st.get('replyAt')):
                points[model] = min(int(points.get(model) or pre), pre)  # the earliest compaction seen: warn in time for the worst case
            st['tokens'] = 0
            st['fired'] = []
            continue
        msg = r.get('message')
        if r.get('type') == 'assistant' and isinstance(msg, dict):
            st['replyAt'] = r.get('timestamp')
            t = usage_tokens(msg.get('usage'))
            if t:
                st['tokens'] = t
            if msg.get('model'):
                st['model'] = msg['model']


REMINDER_LABELS = ('', 'SECOND REMINDER: ', 'FINAL REMINDER: ')


def instruction(tokens, compact_at, index, count):
    """index: which level fired (0 = first); count: how many levels there are. The last level of several says the compaction is close."""
    pct = round(100 * tokens / compact_at) if compact_at else 0
    head = ('Context is at about %d tokens, %d%% of where this session compacts (about %d). ' % (tokens, pct, compact_at))
    if index > 0:
        label = 'FINAL REMINDER: ' if index == count - 1 else (REMINDER_LABELS[index] if index < len(REMINDER_LABELS) - 1 else 'REMINDER %d: ' % (index + 1))
        head = label + head + ('A compaction is imminent. ' if index == count - 1 else 'A compaction is getting close. ')
    return (head + 'Do the skill update NOW, before the compaction, while the detail is still in context: load the skill-builder skill and follow '
            'section "2a. After a context compaction" for the work since the last skill update (record each lesson in the skill it belongs to, '
            'save with skill_commit.py, memory for facts that are not skill material). If everything is already recorded, say so in one line. '
            'Then continue the task where you were.')


def run(payload):
    if not isinstance(payload, dict):
        return None
    transcript = str(payload.get('transcript_path') or '')
    session = str(payload.get('session_id') or '')
    event = str(payload.get('hook_event_name') or 'PostToolUse')
    if not transcript or not session or not os.path.isfile(transcript):
        return None
    sdir = state_dir()
    spath = os.path.join(sdir, ''.join(c for c in session if c.isalnum() or c in '-_') + '.json')
    ppath = os.path.join(sdir, 'compact-points-v2.json')
    st = load(spath, {})
    st.setdefault('fired', [])
    points = load(ppath, {})
    before = dict(points)
    scan(transcript, st, points)
    out = None
    tokens = int(st.get('tokens') or 0)
    compact_at = int(points.get(st.get('model') or '') or default_compact_at())
    lv = levels()
    due = [x for x in lv if tokens >= x * compact_at and x not in st['fired']]
    if due:
        st['fired'] = sorted(set(st['fired']) | set(due))  # due holds every unfired level up to the highest one reached
        out = {'hookSpecificOutput': {'hookEventName': event, 'additionalContext': instruction(tokens, compact_at, lv.index(max(due)), len(lv))}}
    save(spath, st)
    if points != before:
        save(ppath, points)
    return out


def main(stdin=sys.stdin, stdout=sys.stdout):
    try:
        payload = json.loads(stdin.read() or '{}')
        out = run(payload)
        if out:
            stdout.write(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except Exception:
        sys.exit(0)
