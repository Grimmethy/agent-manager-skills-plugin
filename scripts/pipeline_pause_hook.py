#!/usr/bin/env python3
"""Pipeline pause notice for open Claude Code sessions.

Hook events: UserPromptSubmit and PostToolUse.

Pause sources: the Forge mode marker at $HOME/.local/state/agent-manager/pipeline-paused,
and the node-pause marker named by PIPELINE_NODE_PAUSE_MARKER when that is set.

The first time a session sees a pause it gets one line (additionalContext) saying a
picture run is on and to hold heavy work. When the pause is gone it gets one line
saying the run is over. Nothing is printed in between. Helper-agent payloads (those
with agent_id) get nothing. An unreadable marker gives nothing and changes no state.

The only file written is this hook's own per-session record under
PIPELINE_PAUSE_STATE_DIR (default ~/.local/state/agent-manager/pause-hook). The pause
markers are only read, never written or removed. Any error gives no output and exit 0.
"""
import datetime
import json
import os
import re
import sys

EVENTS = ("UserPromptSubmit", "PostToolUse")
HOLD_TEXT = "Picture run on since {since}: hold builds, tests and merges."
OVER_TEXT = "Picture run is over: builds, tests and merges may resume."

PRESENT, ABSENT, UNREADABLE = "present", "absent", "unreadable"


def home():
    return os.environ.get("HOME") or os.path.expanduser("~")


def state_dir():
    return os.environ.get("PIPELINE_PAUSE_STATE_DIR") or os.path.join(
        home(), ".local", "state", "agent-manager", "pause-hook")


def pause_sources():
    sources = [os.path.join(home(), ".local", "state", "agent-manager", "pipeline-paused")]
    node = os.environ.get("PIPELINE_NODE_PAUSE_MARKER")
    if node:
        sources.append(node)
    return sources


def check_source(path):
    """Return (status, start_time). Unreadable is neither a pause nor an end."""
    try:
        with open(path, "rb"):
            pass
    except FileNotFoundError:
        return ABSENT, None
    except OSError:
        return UNREADABLE, None
    return PRESENT, os.stat(path).st_mtime


def pause_state():
    since = None
    for path in pause_sources():
        status, mtime = check_source(path)
        if status == UNREADABLE:
            return UNREADABLE, None
        if status == PRESENT:
            since = mtime if since is None else min(since, mtime)
    if since is None:
        return ABSENT, None
    return PRESENT, since


def record_path(session_id):
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", session_id)[:200]
    return os.path.join(state_dir(), safe + ".json")


def load_record(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except FileNotFoundError:
        return None
    return data if isinstance(data, dict) else None


def save_record(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f)
    os.replace(tmp, path)


def run(payload):
    """Return (event, message) to print, or None for no output."""
    if not isinstance(payload, dict):
        return None
    event = payload.get("hook_event_name")
    if event not in EVENTS:
        return None
    if payload.get("agent_id"):
        return None
    session_id = payload.get("session_id")
    if not isinstance(session_id, str) or not session_id:
        return None

    status, since = pause_state()
    if status == UNREADABLE:
        return None

    path = record_path(session_id)
    record = load_record(path)
    announced = bool(record and record.get("announced"))

    if status == PRESENT:
        if announced:
            return None
        since_text = datetime.datetime.fromtimestamp(since).strftime("%H:%M on %Y-%m-%d")
        save_record(path, {"announced": True, "since": since})
        return event, HOLD_TEXT.format(since=since_text)

    if not announced:
        return None
    os.remove(path)
    return event, OVER_TEXT


def main():
    try:
        payload = json.load(sys.stdin)
        result = run(payload)
        if result:
            event, message = result
            out = {"hookSpecificOutput": {"hookEventName": event, "additionalContext": message}}
            print(json.dumps(out))
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
