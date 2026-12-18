#!/usr/bin/env python3
"""peer_status.py (run as `python3 scripts/peer_status.py NAME`): one read-only status read of another Claude session (a peer terminal on another machine).

  peer_status.py NAME         print the peer's state as a short block that fits a phone screen (about 44 characters per line)
  peer_status.py NAME --json  the same facts as one JSON object (for another script)

The peer's address comes from ONE table of the machine-local skills config (the file skill-config reads, never this repo; principle P-22):

  [peers.NAME]
  ssh = "<ssh alias or host>"          # how to reach the peer
  session_dir = "<folder on the peer>"  # where the peer keeps one <pid>.json per Claude session (name, status, updatedAt in ms)
  reply_file = "<file on the peer>"     # the file the peer writes its replies to; its last line is shown
  session_name = "<name>"               # optional: the session's own name in its json (default: NAME)

It prints: running or idle (the session json's status: "idle" is idle, anything else is running) and since when (its updatedAt), the last
line of the reply file, and whether the peer's screen is locked (loginctl LockedHint of the active graphical session). Everything is read
over one ssh with read-only commands (loginctl show-session, cat of the session json files, tail of the reply file); nothing is written on
the peer. When the peer cannot be reached it says so, with the last time a read worked (kept in a small file on THIS machine, see
STATE_ENV), and exits 1. It runs once and exits: no timer, no polling loop. Exit 2: bad config or usage.
Standard library only.
"""
import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import textwrap
import time
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import skill_config  # noqa: E402

# ssh gives up connecting after this many seconds (the figure the node-ops skill already uses for its read-only checks).
CONNECT_TIMEOUT = 8
# Only the end of the reply file is read (tail -c, never the whole file): enough for the last line of a normal reply.
REPLY_TAIL_BYTES = 4096
# Output width: a phone at 375 px shows about this many characters of monospace text without scrolling sideways.
WIDTH = 44
STATE_ENV = 'PEER_STATUS_STATE_DIR'
DEFAULT_STATE_DIR = os.path.join('~', '.local', 'state', 'agent-manager-skills', 'peer-status')
NAME_OK = re.compile(r'[A-Za-z0-9._-]+')

# Runs on the peer as: sh -c SCRIPT _ SESSION_DIR REPLY_FILE. Read-only. Sections in a fixed order; the reply file comes last so its
# text can never be mistaken for a marker.
REMOTE_SCRIPT = r'''
d=$1; r=$2
case $d in "~/"*) d="$HOME/${d#"~/"}";; esac
case $r in "~/"*) r="$HOME/${r#"~/"}";; esac
echo @@LOCK
lock=unknown
for s in $(loginctl list-sessions --no-legend 2>/dev/null | awk '{print $1}'); do
  out=$(loginctl show-session "$s" -p Active -p LockedHint -p Type 2>/dev/null)
  case $out in *Active=yes*) case $out in *Type=x11*|*Type=wayland*)
    case $out in *LockedHint=yes*) lock=yes;; *) [ "$lock" = yes ] || lock=no;; esac;; esac;; esac
done
echo "$lock"
echo @@SESSIONS
for f in "$d"/*.json; do [ -f "$f" ] && { cat "$f"; echo; }; done
echo @@REPLY
[ -f "$r" ] && tail -c %d "$r"
exit 0
''' % REPLY_TAIL_BYTES


class Usage(Exception):
    """Bad config or usage (exit 2)."""


def state_dir(env=None):
    env = os.environ if env is None else env
    return Path(os.path.expanduser(env.get(STATE_ENV) or DEFAULT_STATE_DIR))


def load_peer(name, config=None, env=None):
    """-> the peer's settings from the machine config. Raises Usage naming what is missing."""
    if not NAME_OK.fullmatch(name):
        raise Usage(f'peer name {name!r}: letters, digits, . _ - only')
    try:
        peer = skill_config.table_value('peers', name, path=config, env=env)
    except KeyError:
        raise Usage(f'no [peers.{name}] table in {skill_config.config_path(config, env)} (keys: ssh, session_dir, reply_file)')
    if not isinstance(peer, dict):
        raise Usage(f'[peers.{name}] must be a table')
    for key in ('ssh', 'session_dir', 'reply_file'):
        if not isinstance(peer.get(key), str) or not peer[key]:
            raise Usage(f'[peers.{name}] needs a text value for {key}')
    return peer


def ssh_command(peer):
    remote = ' '.join(['sh', '-c', shlex.quote(REMOTE_SCRIPT), '_', shlex.quote(peer['session_dir']), shlex.quote(peer['reply_file'])])
    return ['ssh', '-o', f'ConnectTimeout={CONNECT_TIMEOUT}', '-o', 'BatchMode=yes', peer['ssh'], remote]


def run_ssh(cmd):
    """-> (exit code, stdout, stderr). The real transport; tests pass a fake with the same shape."""
    p = subprocess.run(cmd, capture_output=True, text=True, errors='replace')
    return p.returncode, p.stdout, p.stderr


def parse_remote(out):
    """-> (lock 'yes'|'no'|'unknown', [session dicts], reply text) from the remote script's output."""
    i = out.find('@@LOCK\n')
    j = out.find('@@SESSIONS\n', i)
    k = out.find('@@REPLY\n', j)
    if min(i, j, k) < 0:
        raise ValueError('the peer answered in an unexpected shape')
    lock = out[i + len('@@LOCK\n'):j].strip()
    sessions = []
    for line in out[j + len('@@SESSIONS\n'):k].splitlines():
        try:
            obj = json.loads(line)
        except ValueError:
            continue
        if isinstance(obj, dict):
            sessions.append(obj)
    return (lock if lock in ('yes', 'no') else 'unknown'), sessions, out[k + len('@@REPLY\n'):]


def pick_session(sessions, session_name):
    named = [s for s in sessions if s.get('name') == session_name]
    return max(named, key=lambda s: s.get('updatedAt') or 0) if named else None


def last_line(text):
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return lines[-1] if lines else ''


def age_text(seconds):
    seconds = max(0, int(seconds))
    if seconds < 60:
        return f'{seconds}s'
    minutes = seconds // 60
    if minutes < 60:
        return f'{minutes}m'
    hours, minutes = divmod(minutes, 60)
    if hours < 48:
        return f'{hours}h{minutes:02d}m'
    return f'{hours // 24}d{hours % 24:02d}h'


def stamp(epoch):
    return datetime.fromtimestamp(epoch, timezone.utc).strftime('%Y-%m-%d %H:%MZ')


def read_last_seen(name, env=None):
    try:
        return float(json.loads((state_dir(env) / f'{name}.json').read_text()).get('lastReachable'))
    except (OSError, ValueError, TypeError, AttributeError):
        return None


def write_last_seen(name, when, env=None):
    d = state_dir(env)
    d.mkdir(parents=True, exist_ok=True)
    (d / f'{name}.json').write_text(json.dumps({'lastReachable': when}))


def status(name, config=None, env=None, ssh=run_ssh, clock=time.time):
    """-> result dict: reachable, and when reachable: state, since, reply, locked. Never raises for an unreachable peer."""
    peer = load_peer(name, config, env)
    now = clock()
    code, out, err = ssh(ssh_command(peer))
    result = {'peer': name, 'checkedAt': now}
    parsed = None
    if code == 0:
        try:
            parsed = parse_remote(out)
        except ValueError as e:
            result['why'] = str(e)
    else:
        result['why'] = (err.strip().splitlines() or [f'ssh exit {code}'])[-1]
    if parsed is None:
        result['reachable'] = False
        result['lastReachable'] = read_last_seen(name, env)
        return result
    lock, sessions, reply = parsed
    session = pick_session(sessions, peer.get('session_name') or name)
    result.update(reachable=True, locked=lock, reply=last_line(reply))
    if session is None:
        result['state'] = 'unknown'
        result['why'] = 'no session of that name in the peer session folder'
    else:
        updated = (session.get('updatedAt') or 0) / 1000
        result.update(state='idle' if session.get('status') == 'idle' else 'running', rawStatus=session.get('status'), since=updated or None)
    write_last_seen(name, now, env)
    return result


def wrap(label, text):
    return textwrap.wrap(f'{label}{text}', WIDTH, subsequent_indent='  ', break_long_words=True) or [label.rstrip()]


def render(r):
    """-> the phone-width text block for a result."""
    name, now = r['peer'], r['checkedAt']
    if not r['reachable']:
        last = r.get('lastReachable')
        lines = wrap(f'{name}: ', 'UNREACHABLE')
        lines += wrap('  why: ', r.get('why', 'no answer'))
        lines += wrap('  last read worked: ', f'{stamp(last)} ({age_text(now - last)} ago)' if last else 'never from this machine')
        return '\n'.join(lines)
    if r['state'] == 'unknown':
        head = f'{name}: state unknown ({r["why"]})'
    else:
        head = f'{name}: {r["state"]}'
        if r.get('since'):
            head += f' since {stamp(r["since"])} ({age_text(now - r["since"])})'
    lines = wrap('', head)
    lines += wrap('  screen: ', {'yes': 'LOCKED', 'no': 'unlocked'}.get(r['locked'], 'unknown'))
    lines += wrap('  last: ', r['reply'] or '(reply file empty or missing)')
    return '\n'.join(lines)


def main(argv=None, env=None, ssh=run_ssh, clock=time.time, out=None):
    out = out or sys.stdout
    ap = argparse.ArgumentParser(prog='peer-status', description='Read-only status of one named peer Claude session.')
    ap.add_argument('peer')
    ap.add_argument('--config')
    ap.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)
    try:
        result = status(args.peer, args.config, env, ssh, clock)
    except Usage as e:
        print(f'peer-status: {e}', file=sys.stderr)
        return 2
    print(json.dumps(result, sort_keys=True) if args.json else render(result), file=out)
    return 0 if result['reachable'] else 1


if __name__ == '__main__':
    sys.exit(main())
