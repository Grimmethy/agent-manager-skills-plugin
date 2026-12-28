#!/usr/bin/env python3
"""List the chat plugin's live chats, or wait for the reply to one message. Reads the stored chat files only.

  chats.py list
  chats.py wait <chat id> --after "<words from the message>" [--minutes N]

wait ends with 0 and prints the reply, with 1 when none came in time, with 3 when the turn ended in an error.
"""
import argparse
import json
import sys
import time
from pathlib import Path

STORE = Path.home() / ".local/state/agent-manager-chat-plugin/sessions/.agent-manager-chat-sessions"


def load(path):
    try:
        data = json.loads(path.read_text())
    except (OSError, ValueError):
        return None  # being written this moment, or gone: the next look reads it
    return data if isinstance(data, dict) else None


def pending(chat):
    """True while the newest entry is an assistant entry with neither text nor error, or a user message with no entry after it."""
    log = chat.get("transcript") or []
    if not log:
        return False
    last = log[-1]
    if last.get("role") == "user":
        return True
    return last.get("role") == "assistant" and not (last.get("text") or "").strip() and not last.get("error")


def reply_after(chat, words):
    """The first finished assistant entry after the newest user message that holds `words`, or None."""
    log = chat.get("transcript") or []
    asked = [i for i, e in enumerate(log) if e.get("role") == "user" and words in (e.get("text") or "")]
    if not asked:
        return None
    done = [e for e in log[asked[-1] + 1:] if e.get("role") == "assistant" and ((e.get("text") or "").strip() or e.get("error"))]
    return done[-1] if done else None


def list_chats(store, out=print):
    chats = [c for c in (load(p) for p in store.glob("chat-*.json")) if c and c.get("status") == "active"]
    chats.sort(key=lambda c: c.get("lastActivityAt") or c.get("startedAt") or "", reverse=True)
    for c in chats:
        first = next((e.get("text") or "" for e in c.get("transcript") or [] if e.get("role") == "user"), "")
        edits = "read only" if c.get("readOnly") else "edits on"
        out(f"{c.get('id')} | {c.get('provider')} {c.get('model') or ''} | {edits} | {'BUSY' if pending(c) else 'idle'} | "
            f"{c.get('lastActivityAt') or '-'} | {' '.join(first.split())[:60]}")
    return chats


def wait(store, chat_id, words, minutes, out=print, sleep=time.sleep, clock=time.monotonic):
    path = store / f"{chat_id}.json"
    if not path.exists():
        out(f"no chat {chat_id}")
        return 2
    end = clock() + minutes * 60
    while True:
        chat = load(path)
        entry = reply_after(chat, words) if chat else None
        if entry:
            if entry.get("error"):
                out(f"ERROR: {str(entry['error'])[:1500]}")
            out((entry.get("text") or "").strip())
            return 3 if entry.get("error") else 0
        if clock() >= end:
            out(f"no reply in {minutes} minutes")
            return 1
        sleep(5)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    l = sub.add_parser("list")
    l.add_argument("--top", type=int, default=15, help="how many to print")
    w = sub.add_parser("wait")
    w.add_argument("chat")
    w.add_argument("--after", required=True)
    w.add_argument("--minutes", type=float, default=25)
    a = p.parse_args(argv)
    if a.cmd == "list":
        lines = []
        total = len(list_chats(STORE, lines.append))
        print("\n".join(lines[:a.top]))
        print(f"{min(a.top, total)} of {total} live chats")
        return 0
    return wait(STORE, a.chat, a.after, a.minutes)


if __name__ == "__main__":
    sys.exit(main())
