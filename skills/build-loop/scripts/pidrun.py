#!/usr/bin/env python3
"""Start and stop background processes by EXACT PID, never by a pattern (friction 2026-11-04: a pgrep -f pattern matched my own shell, exit 144).
  pidrun.py start <name> -- <command...>   runs it detached, writes the pid file, prints the pid
  pidrun.py stop <name>                    kills ONLY the recorded pid, and only if /proc/<pid>/cmdline still matches what was started
  pidrun.py list
Pid files: $BUILD_LOOP_DIR/pids/<name>.json (default ~/.local/state/build-loop)."""
import os, sys, json, signal, subprocess
D = os.path.join(os.environ.get('BUILD_LOOP_DIR') or os.path.expanduser('~/.local/state/build-loop'), 'pids')
def cmdline(pid):
    try: return open(f'/proc/{pid}/cmdline','rb').read().replace(b'\0', b' ').decode().strip()
    except OSError: return None
def start(name, cmd):
    os.makedirs(D, exist_ok=True)
    p = subprocess.Popen(cmd, start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    json.dump({'pid': p.pid, 'cmdline': ' '.join(cmd)}, open(os.path.join(D, name + '.json'), 'w'))
    return p.pid
def stop(name):
    f = os.path.join(D, name + '.json')
    try: rec = json.load(open(f))
    except OSError: return 'no pid file for ' + name
    cur = cmdline(rec['pid'])
    if cur is None: os.remove(f); return 'already gone'
    if cur != rec['cmdline']: return f"NOT KILLED: pid {rec['pid']} now runs a different command ({cur[:80]})"
    os.kill(rec['pid'], signal.SIGTERM); os.remove(f); return 'stopped ' + str(rec['pid'])
def main(argv):
    if argv[:1] == ['start'] and len(argv) > 3 and argv[2] == '--': print(start(argv[1], argv[3:])); return 0
    if argv[:1] == ['stop'] and len(argv) == 2: print(stop(argv[1])); return 0
    if argv[:1] == ['list']:
        for fn in sorted(os.listdir(D)) if os.path.isdir(D) else []:
            r = json.load(open(os.path.join(D, fn))); print(fn[:-5], r['pid'], 'alive' if cmdline(r['pid']) else 'gone')
        return 0
    print(__doc__); return 1
if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
