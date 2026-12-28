#!/usr/bin/env python3
"""Restart the queue watchdog by its exact pid, with its own environment.

For use after a change to scripts/queue-watcher.sh has merged (bash reads a
running script incrementally), or to change a setting: restart_watchdog.py KEY=VALUE. Signals only the pid named in the pid file, after
checking its command line. TERM waits for the foreground child; KILL after 2 min.
"""
import os
import signal
import subprocess
import sys
import time

STATE = os.path.expanduser("~/.local/state/agent-manager")
PIDFILE = f"{STATE}/pids/queue-watchdog.pid"
LOG = f"{STATE}/logs/queue-watchdog.log"


def cmdline(pid):
    with open(f"/proc/{pid}/cmdline", "rb") as f:
        return [a.decode() for a in f.read().split(b"\0") if a]


def alive(pid):
    try:
        with open(f"/proc/{pid}/stat") as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except FileNotFoundError:
        return False


def in_settings_file(script, key, value):
    """True when agent-manager.env, beside the watchdog's own scripts folder, sets key to exactly this value (owner's yes 2026-12-24: a new setting may be added this way)."""
    path = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(script))), "agent-manager.env")
    found = None
    try:
        with open(path) as f:
            for line in f:
                name, sep, val = line.strip().partition("=")
                if sep and name.removeprefix("export ").strip() == key:
                    found = val.strip().strip("\"'")
    except (OSError, ValueError):
        return False
    return found == value


def main():
    with open(PIDFILE) as f:
        pid = int(f.read().strip())
    if pid <= 1:
        sys.exit(f"refused: bad pid {pid}")
    args = cmdline(pid)
    if len(args) != 3 or not args[1].endswith("/scripts/queue-watcher.sh") or args[2] != "watchdog":
        sys.exit(f"refused: {pid} is not the watchdog: {args}")
    with open(f"/proc/{pid}/environ", "rb") as f:
        env = dict(e.decode().split("=", 1) for e in f.read().split(b"\0") if b"=" in e)
    cwd = os.readlink(f"/proc/{pid}/cwd")
    # KEY=VALUE arguments replace settings: the watchdog keeps the environment it was started with, so an edit to agent-manager.env alone never reaches it.
    for pair in sys.argv[1:]:
        key, sep, value = pair.partition("=")
        if not sep or (key not in env and not in_settings_file(args[1], key, value)):
            sys.exit(f"refused: {pair!r} is not KEY=VALUE for a setting the watchdog has or that agent-manager.env holds with that value")
        env[key] = value

    os.kill(pid, signal.SIGTERM)
    deadline = time.time() + 120
    while alive(pid) and time.time() < deadline:
        time.sleep(5)
    how = "TERM"
    if alive(pid):
        os.kill(pid, signal.SIGKILL)
        how = "KILL"
        time.sleep(2)

    with open(LOG, "ab") as log:
        new = subprocess.Popen(args, env=env, cwd=cwd, stdin=subprocess.DEVNULL,
                               stdout=log, stderr=log, start_new_session=True)
    with open(PIDFILE, "w") as f:
        f.write(f"{new.pid}\n")
    time.sleep(10)
    print(f"old {pid} stopped by {how}; new {new.pid} alive={new.poll() is None}")


if __name__ == "__main__":
    main()
