#!/usr/bin/env python3
"""Claude Code PreToolUse hook (matcher Edit|Write|Bash): stop a terminal's first hand build of source in a registered project.

An interactive Edit, Write or `git commit` that changes source in a project listed in projects.json (work copies included)
is denied, with the text: file it for a lane, or record the owner's words that allow direct work in that project.
Lanes (AM_LANE_RUN=1), helper agents, skills, notes and scratch folders are never stopped. A missing or malformed registry
lets the call through and prints one line to stderr. The hook never blocks on its own failure.

Input (stdin, JSON from Claude Code): tool_name, tool_input, cwd, session_id. Output (stdout): a PreToolUse deny decision, or nothing.
Record (run by the owner's session): python3 -I scripts/hand_build_guard.py record --root <project root> --words "<quote>" [--transcript <file>] [--session <id>]
Environment overrides: HAND_BUILD_REGISTRY, HAND_BUILD_STATE, HAND_BUILD_LOG. Each decision is appended to the history log. Standard library only.
"""
import json
import os
import subprocess
import sys
import time

EXEMPT_FOLDERS = {'skills', 'notes', 'scratch', 'helpers'}
SOURCE_EXTENSIONS = {'.py', '.js', '.mjs', '.cjs', '.jsx', '.ts', '.tsx', '.sh', '.go', '.rs', '.rb', '.java', '.c', '.h', '.cpp', '.hpp'}
DEFAULT_STATE = os.path.join('~', '.local', 'state', 'hand-build-guard')


def config_value(name):
    try:
        sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
        from skill_config import value
        return value(name, missing='')
    except Exception:
        return ''


def registry_path():
    env = os.environ.get('HAND_BUILD_REGISTRY')
    if env:
        return env
    am = config_value('AM_REPO')
    return os.path.join(os.path.expanduser(am), 'projects.json') if am else ''


def state_file():
    return os.path.expanduser(os.environ.get('HAND_BUILD_STATE') or os.path.join(DEFAULT_STATE, 'words.json'))


def log_file():
    return os.path.expanduser(os.environ.get('HAND_BUILD_LOG') or os.path.join(DEFAULT_STATE, 'history.jsonl'))


def log(decision, root, rel, session, reason):
    entry = {'time': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'decision': decision, 'root': root,
             'path': rel, 'session': session, 'reason': reason}
    try:
        path = log_file()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'a', encoding='utf-8') as fh:
            fh.write(json.dumps(entry) + '\n')
    except Exception:
        pass


def load_roots(path):
    with open(path, encoding='utf-8') as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError('projects.json is not a list')
    roots = set()
    for entry in data:
        root = entry.get('repoRoot') if isinstance(entry, dict) else None
        if not isinstance(root, str) or not root:
            raise ValueError('an entry has no repoRoot')
        roots.add(os.path.realpath(os.path.expanduser(root)))
    return sorted(roots)


def find_root(real, roots):
    """The longest registered root that contains real (a work copy inside another folder wins over that folder)."""
    best = ''
    for root in roots:
        inside = real == root or real.startswith(root.rstrip(os.sep) + os.sep)
        if inside and len(root) > len(best):
            best = root
    return best


def load_state(path):
    """-> the dict of recorded words, {} when there is no file, None when the file is unreadable."""
    if not os.path.exists(path):
        return {}
    try:
        with open(path, encoding='utf-8') as fh:
            data = json.load(fh)
    except Exception:
        return None
    return data if isinstance(data, dict) else None


def words_recorded(state, root):
    entries = state.get(root)
    return isinstance(entries, list) and any(isinstance(e, dict) and e.get('words') for e in entries)


def save_state(path, state):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = '%s.%d.tmp' % (path, os.getpid())
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(state, fh, indent=2)
    os.replace(tmp, path)


def staged_sources(cwd):
    try:
        top = subprocess.run(['git', '-C', cwd, 'rev-parse', '--show-toplevel'], capture_output=True, text=True, timeout=5)
        names = subprocess.run(['git', '-C', cwd, 'diff', '--cached', '--name-only', '-z'],
                               capture_output=True, text=True, timeout=5)
        if top.returncode or names.returncode:
            return []
        base = top.stdout.strip()
        return [os.path.join(base, n) for n in names.stdout.split('\0') if n]
    except Exception:
        return []


def touched(payload):
    """Absolute paths this call changes, or [] when the hook does not read the call."""
    tool = payload.get('tool_name')
    tool_input = payload.get('tool_input') if isinstance(payload.get('tool_input'), dict) else {}
    cwd = payload.get('cwd') or os.getcwd()
    if tool in ('Edit', 'Write'):
        path = tool_input.get('file_path') or ''
        if not path:
            return []
        return [path if os.path.isabs(path) else os.path.join(cwd, path)]
    if tool == 'Bash' and 'git commit' in str(tool_input.get('command') or ''):
        return staged_sources(cwd)
    return []


def stop_text(root, rel):
    return ('Hand build stopped: %s is source in the registered project %s, and no owner words are recorded for that project. '
            'Either file it for a lane so the pipeline builds it, or, if the owner has said in words that direct work is allowed '
            'in this project, record those words once: python3 -I scripts/hand_build_guard.py record --root %s --words "<the owner words, quoted>"'
            ) % (rel, root, root)


def emit_deny(text):
    sys.stdout.write(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse',
                                                        'permissionDecision': 'deny',
                                                        'permissionDecisionReason': text}}))


def decide(payload):
    session = str(payload.get('session_id') or '')
    targets = touched(payload)
    if not targets:
        return 0
    reg = registry_path()
    try:
        if not reg or not os.path.isfile(reg):
            raise OSError('registry not found: %s' % (reg or 'AM_REPO not set'))
        roots = load_roots(reg)
    except Exception as exc:
        print('hand_build_guard: projects.json unreadable (%s); call allowed' % exc, file=sys.stderr)
        log('fail-open', '', targets[0], session, 'registry: %s' % exc)
        return 0
    for target in targets:
        real = os.path.realpath(os.path.expanduser(target))
        root = find_root(real, roots)
        if not root:
            continue
        rel = os.path.relpath(real, root)
        if os.environ.get('AM_LANE_RUN') == '1':
            log('lane-pass', root, rel, session, 'lane run')
            continue
        if rel.split(os.sep)[0] in EXEMPT_FOLDERS:
            log('exempt-pass', root, rel, session, 'exempt folder')
            continue
        if os.path.splitext(real)[1].lower() not in SOURCE_EXTENSIONS:
            log('not-source-pass', root, rel, session, 'not a source file')
            continue
        state = load_state(state_file())
        if state is not None and words_recorded(state, root):
            log('words-pass', root, rel, session, 'owner words recorded for this project')
            continue
        reason = 'state unreadable' if state is None else 'no owner words recorded'
        log('stop', root, rel, session, reason)
        emit_deny(stop_text(root, rel))
        return 0
    return 0


def record(argv):
    opts = {}
    for i in range(0, len(argv) - 1, 2):
        opts[argv[i]] = argv[i + 1]
    if not opts.get('--root') or not (opts.get('--words') or '').strip():
        print('usage: hand_build_guard.py record --root <project root> --words "<the owner words>" [--transcript <file>] [--session <id>]',
              file=sys.stderr)
        return 2
    root = os.path.realpath(os.path.expanduser(opts['--root']))
    words = opts['--words'].strip()
    transcript = opts.get('--transcript')
    if transcript:
        try:
            with open(os.path.expanduser(transcript), encoding='utf-8') as fh:
                text = fh.read()
        except Exception as exc:
            print('cannot read transcript (%s); nothing recorded' % exc, file=sys.stderr)
            return 1
        if words not in text:
            print('those words are not in the transcript; nothing recorded', file=sys.stderr)
            return 1
    path = state_file()
    state = load_state(path)
    if state is None:
        os.replace(path, path + '.corrupt-' + time.strftime('%Y%m%d%H%M%S'))
        state = {}
    session = opts.get('--session', '')
    entries = state.get(root) if isinstance(state.get(root), list) else []
    entries.append({'words': words, 'time': time.strftime('%Y-%m-%dT%H:%M:%S%z'), 'session': session})
    state[root] = entries
    save_state(path, state)
    log('words-recorded', root, '', session, 'owner words recorded (the quote is kept in the state file only)')
    print('recorded owner words for %s' % root)
    return 0


def main(argv):
    if argv[:1] == ['record']:
        return record(argv[1:])
    try:
        payload = json.load(sys.stdin)
        if not isinstance(payload, dict):
            return 0
        return decide(payload)
    except Exception as exc:
        log('fail-open', '', '', '', 'hook error: %s' % type(exc).__name__)
        print('hand_build_guard: error (%s); call allowed' % type(exc).__name__, file=sys.stderr)
        return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
