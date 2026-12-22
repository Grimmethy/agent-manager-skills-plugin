#!/usr/bin/env python3
"""Claude Code PreToolUse hook (matcher Bash|Grep|Glob): refuse a search that would walk a broad root.

Owner 2026-12-21: no huge system-wide searches from any terminal; the wiki index makes finding context cheap (scripts/wiki_find.py).
Refused: grep -r/-R, rg, ugrep, ag, fd, find without a small -maxdepth, du, ls -R and tree (and the Grep and Glob tools) when the folder
they would walk is /, /home, the home folder, ~/.config, ~/.local, ~/.cache, the repos folder, the model cache, a mount folder under
/media, or any folder above one of these. `cd` inside the command is followed. A folder inside one of them (one repo) is not refused, and
neither is a bounded pattern such as */features/*/checklist.md or `git grep`.

It never blocks on its own failure: a command it cannot read, a variable it cannot resolve or any error here means "allow".

Input (stdin, JSON from Claude Code): tool_name, tool_input, cwd. Output (stdout, JSON): a PreToolUse deny decision, or nothing.
Machine folders come from the skills config (REPOS, MODEL_CACHE); $SEARCH_GUARD_ROOTS (colon separated) adds more. Standard library only.
"""
import glob
import itertools
import json
import os
import re
import sys

MAX_FIND_DEPTH = 3      # find -maxdepth / tree -L up to this is a bounded look
MAX_RG_DEPTH = 2        # rg, ag, fd --max-depth up to this
MAX_GLOB_DIRS = 10      # a wildcard naming more folders than this under a broad root is a broad search
MAX_GLOB_MATCHES = 500
MAX_NESTING = 5
HOME_BROAD = ('', '.config', '.local', '.local/share', '.local/state', '.cache', '.var', 'snap',
              '.config/BraveSoftware', '.config/google-chrome', '.config/chromium')
OPERATORS = ('&>>', '<<<', '<<-', '&&', '||', ';;', '|&', '<<', '>>', '&>', '>&', '<&', '>|', ';', '&', '|', '(', ')', '<', '>')
SEPARATORS = {';', ';;', '&', '&&', '||', '|', '|&', '(', ')', '\n'}
GLOB_CHARS = re.compile(r'[*?\[]')
VARIABLE = re.compile(r'\$(\{[A-Za-z_][A-Za-z0-9_]*\}|[A-Za-z_][A-Za-z0-9_]*)')
ASSIGNMENT = re.compile(r'^([A-Za-z_][A-Za-z0-9_]*)=(.*)$', re.DOTALL)
UNKNOWN = '\x00'


# ---- which folders are broad ----

def config_value(name):
    try:
        sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
        from skill_config import value
        return value(name, missing='')
    except Exception:
        return ''


def broad_roots(env=None):
    env = os.environ if env is None else env
    home = os.path.expanduser('~')
    roots = {'/', '/home', '/root', '/media', '/mnt', home}
    roots.update(os.path.join(home, sub) for sub in HOME_BROAD if sub)
    user = env.get('USER') or os.path.basename(home)
    roots.add(os.path.join('/media', user))
    repos, cache = config_value('REPOS'), config_value('MODEL_CACHE')
    if repos:
        roots.update((repos, os.path.join(repos, '_work'), os.path.join(repos, '.am-scratch')))
    if cache:
        roots.add(cache)
    roots.update(p for p in env.get('SEARCH_GUARD_ROOTS', '').split(':') if p)
    roots = {os.path.normpath(os.path.expanduser(p)) for p in roots}
    return roots | {os.path.realpath(p) for p in roots}


def is_broad(path, roots):
    """True when path is a broad root or a folder above one (a symlink to either counts)."""
    for candidate in {os.path.normpath(path), os.path.realpath(path)}:
        below = candidate.rstrip('/') + '/'
        if any(root == candidate or root.startswith(below) for root in roots):
            return True
    return False


def split_glob(path):
    """-> (the leading folder without wildcards, the remaining parts)."""
    parts = path.split('/')
    for i, part in enumerate(parts):
        if GLOB_CHARS.search(part):
            return '/'.join(parts[:i]) or '/', parts[i:]
    return path, []


def glob_is_broad(path, roots):
    prefix, rest = split_glob(path)
    if not is_broad(prefix, roots):
        return False
    rest = [part for part in rest if part]
    if not rest or '**' in rest or re.fullmatch(r'\.?\*+', rest[-1]):
        return True
    wildcards = [i for i, part in enumerate(rest) if GLOB_CHARS.search(part)]
    if len(rest) - 1 - wildcards[-1] >= 2:
        return False        # */queue/pending: the same small folder in each repo
    folders = 0
    for match in itertools.islice(glob.iglob(path), MAX_GLOB_MATCHES):
        if os.path.isdir(match):
            folders += 1
            if folders > MAX_GLOB_DIRS or is_broad(match, roots):
                return True     # stop listing as soon as the answer is known
    return False


# ---- reading a shell command ----

def closing(text, start):
    """Index of the ')' that closes a '$(' whose body starts at start (quotes skipped); len(text) when there is none."""
    depth, i, quote = 1, start, ''
    while i < len(text):
        c = text[i]
        if c == '\\' and quote != "'":
            i += 2
            continue
        if quote:
            quote = '' if c == quote else quote
        elif c in '\'"':
            quote = c
        elif c == '(':
            depth += 1
        elif c == ')':
            depth -= 1
            if not depth:
                return i
        i += 1
    return len(text)


def tokenize(text):
    """-> (tokens, substitutions). A token is ('op', text) or ('word', [(kind, text)]), kind 'u' unquoted, 'q' quoted
    (no variables), 'd' double quoted. substitutions holds the body of each $( ) and backtick. Raises ValueError on an
    unterminated quote."""
    tokens, subs, word, heredocs = [], [], None, []
    i, n = 0, len(text)

    def add(kind, chunk):
        nonlocal word
        if word is None:
            word = []
        if word and word[-1][0] == kind:
            word[-1] = (kind, word[-1][1] + chunk)
        else:
            word.append((kind, chunk))

    def flush():
        nonlocal word
        if word is not None:
            tokens.append(('word', word))
            word = None

    def substitution(i, kind):
        """At a $( or backtick: record its body, add an unknown part; -> the next index, or None."""
        if text.startswith('$(', i):
            end = closing(text, i + 2)
            subs.append(text[i + 2:end])
        elif text[i] == '`':
            end = text.find('`', i + 1)
            if end < 0:
                raise ValueError('unterminated backtick')
            subs.append(text[i + 1:end])
        else:
            return None
        add(kind, UNKNOWN)
        return end + 1

    while i < n:
        after = substitution(i, 'u')
        if after is not None:
            i = after
            continue
        c = text[i]
        if c == '\\':
            if i + 1 < n and text[i + 1] != '\n':
                add('q', text[i + 1])
            i += 2
        elif c == "'":
            end = text.index("'", i + 1)
            add('q', text[i + 1:end])
            i = end + 1
        elif c == '"':
            i += 1
            add('d', '')
            while i < n and text[i] != '"':
                after = substitution(i, 'd')
                if after is not None:
                    i = after
                elif text[i] == '\\' and i + 1 < n and text[i + 1] in '"\\$`\n':
                    add('q', text[i + 1].replace('\n', ''))
                    i += 2
                else:
                    add('d', text[i])
                    i += 1
            if i >= n:
                raise ValueError('unterminated quote')
            i += 1
        elif c == '#' and word is None:
            while i < n and text[i] != '\n':
                i += 1
        elif c in ' \t\r':
            flush()
            i += 1
        elif c == '\n':
            flush()
            tokens.append(('op', '\n'))
            i += 1
            for delimiter in heredocs:      # skip each heredoc body: it is data, not commands
                while i < n:
                    end = text.find('\n', i)
                    end = n if end < 0 else end
                    line, i = text[i:end], end + 1
                    if line.strip() == delimiter:
                        break
            heredocs = []
        else:
            op = next((o for o in OPERATORS if text.startswith(o, i)), None)
            if op is None:
                add('u', c)
                i += 1
                continue
            if op[0] in '<>' and word and len(word) == 1 and word[0][0] == 'u' and word[0][1].isdigit():
                word = None     # the 2 of 2>
            flush()
            i += len(op)
            if op in ('<<', '<<-'):
                match = re.compile(r'[ \t]*(["\']?)\\?([A-Za-z0-9_.-]+)\1').match(text, i)
                if match:
                    heredocs.append(match.group(2))
                    i = match.end()
                tokens.append(('op', '<'))
                tokens.append(('word', [('q', '')]))
            else:
                tokens.append(('op', op))
    flush()
    return tokens, subs


def expand(word, variables):
    """-> (value, has an unquoted wildcard, has something unresolved)."""
    value, wild = '', False
    for index, (kind, chunk) in enumerate(word):
        if kind != 'q':
            def resolve(match):
                name = match.group(1).strip('{}')
                return variables.get(name, os.environ.get(name, UNKNOWN))
            chunk = VARIABLE.sub(resolve, chunk)
            if re.search(r'\$[{0-9@*#?]', chunk):
                chunk += UNKNOWN        # a form this hook does not resolve
        if kind == 'u':
            if index == 0 and chunk.startswith('~'):
                chunk = os.path.expanduser(chunk)
            wild = wild or bool(GLOB_CHARS.search(chunk))
        value += chunk
    return value, wild, UNKNOWN in value


def braces(value):
    """One level of {a,b} per step, a few steps: enough for ~/{.config,.local}."""
    match = re.search(r'\{([^{}]*,[^{}]*)\}', value)
    if not match or len(value) > 500:
        return [value]
    out = []
    for choice in match.group(1).split(',')[:20]:
        out.extend(braces(value[:match.start()] + choice + value[match.end():]))
    return out[:50]


# ---- what each search command walks ----

def parse_options(args, short_with_value='', long_with_value=()):
    """-> (options as [(name, value)], positional words). args are (value, wild, unknown) triples."""
    options, positional, i = [], [], 0
    while i < len(args):
        text = args[i][0]
        if text == '--':
            positional.extend(args[i + 1:])
            break
        if text.startswith('--'):
            name, eq, val = text.partition('=')
            if not eq and name in long_with_value and i + 1 < len(args):
                i += 1
                val = args[i][0]
            options.append((name, val))
        elif text.startswith('-') and len(text) > 1:
            for j, letter in enumerate(text[1:], 1):
                if letter in short_with_value:
                    val = text[j + 1:]
                    if not val and i + 1 < len(args):
                        i += 1
                        val = args[i][0]
                    options.append(('-' + letter, val))
                    break
                options.append(('-' + letter, ''))
        else:
            positional.append(args[i])
        i += 1
    return options, positional


def small_depth(options, names, limit):
    for name, val in options:
        if name in names and val.isdigit() and int(val) <= limit:
            return True
    return False


def has(options, *names):
    return any(name in names for name, _ in options)


def grep_targets(command, args, piped):
    options, positional = parse_options(args, 'efmABCdD', ('--regexp', '--file', '--max-count', '--directories', '--exclude',
                                                          '--include', '--exclude-dir', '--context', '--color-never'))
    recursive = command == 'rgrep' or has(options, '-r', '-R', '--recursive', '--dereference-recursive') \
        or any(name in ('-d', '--directories') and val == 'recurse' for name, val in options)
    if not recursive:
        return None
    if not has(options, '-e', '-f', '--regexp', '--file'):
        positional = positional[1:]
    return positional or ['.']


def rg_targets(command, args, piped):
    # -r is --replace (takes a value) only for rg; for the others it means recursive
    options, positional = parse_options(args, 'efgtTABCmMdEj' + ('r' if command == 'rg' else ''), (
        '--glob', '--iglob', '--type', '--type-not', '--type-add', '--max-depth', '--maxdepth', '--depth', '--max-count',
        '--regexp', '--file', '--replace', '--encoding', '--threads', '--max-filesize', '--sort', '--sortr', '--context',
        '--after-context', '--before-context', '--color', '--colors', '--ignore-file', '--max-columns'))
    if has(options, '--version', '--help', '--type-list') or small_depth(options, ('--max-depth', '--maxdepth', '--depth', '-d'), MAX_RG_DEPTH):
        return None
    if command in ('ugrep', 'ug') and has(options, '-1', '-2'):
        return None
    if not has(options, '-e', '-f', '--regexp', '--file', '--files'):
        if not positional:
            return None
        positional = positional[1:]
    return positional or (None if piped else ['.'])


def fd_targets(command, args, piped):
    options, positional = parse_options(args, 'deEtxXSoc', ('--max-depth', '--extension', '--exclude', '--type', '--base-directory',
                                                            '--search-path', '--size', '--owner', '--changed-within'))
    if has(options, '--version', '--help') or small_depth(options, ('--max-depth', '-d'), MAX_RG_DEPTH):
        return None
    named = [(val, False, UNKNOWN in val) for name, val in options if name in ('--base-directory', '--search-path')]
    return named + positional[1:] or ['.']


def find_targets(command, args, piped):
    i, starts = 0, []
    while i < len(args) and re.fullmatch(r'-[HLP]|-O\d|-D', args[i][0]):
        i += 2 if args[i][0] == '-D' else 1
    while i < len(args) and not (args[i][0].startswith('-') or args[i][0] in ('(', '!')):
        starts.append(args[i])
        i += 1
    rest = [a[0] for a in args[i:]]
    if '--help' in rest or '--version' in rest:
        return None
    for j, text in enumerate(rest[:-1]):
        if text == '-maxdepth' and rest[j + 1].isdigit() and int(rest[j + 1]) <= MAX_FIND_DEPTH:
            return None
    return starts or ['.']


def du_targets(command, args, piped):
    options, positional = parse_options(args, 'dBtX', ('--max-depth', '--block-size', '--threshold', '--exclude', '--exclude-from'))
    if has(options, '--help', '--version'):
        return None
    return positional or ['.']


def ls_targets(command, args, piped):
    options, positional = parse_options(args, 'ITw', ('--ignore', '--hide', '--width', '--tabsize'))
    if not has(options, '-R', '--recursive'):
        return None
    return positional or ['.']


def tree_targets(command, args, piped):
    options, positional = parse_options(args, 'LPIoH')
    if has(options, '--help', '--version') or small_depth(options, ('-L',), MAX_FIND_DEPTH):
        return None
    return positional or ['.']


SEARCHERS = {'grep': grep_targets, 'egrep': grep_targets, 'fgrep': grep_targets, 'rgrep': grep_targets,
             'rg': rg_targets, 'ugrep': rg_targets, 'ug': rg_targets, 'ag': rg_targets,
             'fd': fd_targets, 'fdfind': fd_targets, 'find': find_targets, 'bfs': find_targets,
             'du': du_targets, 'ls': ls_targets, 'tree': tree_targets}
# wrapper -> (options that take a value, plain arguments to skip before the real command)
WRAPPERS = {'sudo': ('ugCDhprtU', 0), 'doas': ('uC', 0), 'pkexec': ('', 0), 'env': ('uC', 0), 'nice': ('n', 0),
            'ionice': ('cnp', 0), 'nohup': ('', 0), 'timeout': ('sk', 1), 'stdbuf': ('ioe', 0), 'setsid': ('', 0),
            'command': ('', 0), 'builtin': ('', 0), 'exec': ('a', 0), 'time': ('fo', 0), 'xargs': ('InPLsdEa', 0),
            'boxed.sh': ('', 0), 'then': ('', 0), 'do': ('', 0), 'else': ('', 0), 'elif': ('', 0), 'if': ('', 0),
            'while': ('', 0), 'until': ('', 0), '!': ('', 0), '{': ('', 0), '}': ('', 0)}


class Walker:
    def __init__(self, roots):
        self.roots = roots

    def target_is_broad(self, target, cwd):
        value, wild, unknown = target
        if unknown or value == '-':
            return False
        for choice in braces(value) if value else []:
            if not os.path.isabs(choice):
                if cwd is None:
                    continue
                choice = os.path.join(cwd, choice)
            choice = os.path.normpath(choice)
            if choice.startswith('//'):
                choice = choice[1:]
            if glob_is_broad(choice, self.roots) if wild else is_broad(choice, self.roots):
                return True
        return False

    def script(self, text, cwd, depth=0):
        """-> a short description of the first broad search in this shell text, or None."""
        if depth > MAX_NESTING:
            return None
        tokens, subs = tokenize(text)
        variables, stack, segment, piped, stdin_file, skip = {'PWD': cwd or UNKNOWN}, [], [], False, False, False
        for kind, token in tokens + [('op', ';')]:
            if kind == 'word':
                if skip:
                    skip = False
                else:
                    segment.append(token)
                continue
            if token not in SEPARATORS:      # a redirection: its target is not an argument
                skip = True
                stdin_file = stdin_file or token.startswith('<')
                continue
            if segment:
                found, cwd = self.command(segment, cwd, variables, piped or stdin_file, depth)
                if found:
                    return found
            segment, stdin_file = [], False
            piped = token in ('|', '|&')
            if token == '(':
                stack.append(cwd)
            elif token == ')' and stack:
                cwd = stack.pop()
        for sub in subs:
            try:
                found = self.script(sub, cwd, depth + 1)
            except ValueError:
                continue        # an unreadable $( ) does not hide the rest of the command
            if found:
                return found
        return None

    def command(self, words, cwd, variables, piped, depth):
        """-> (found or None, cwd after this command)."""
        args = [expand(w, variables) for w in words]
        while args:
            match = ASSIGNMENT.match(args[0][0])
            if not match:
                break
            variables[match.group(1)] = match.group(2)
            args = args[1:]
        from_stdin = False
        while args and os.path.basename(args[0][0]) in WRAPPERS:
            name = os.path.basename(args[0][0])
            with_value, plain = WRAPPERS[name]
            from_stdin = from_stdin or name == 'xargs'
            args = args[1:]
            while args and (args[0][0].startswith('-') or (name == 'env' and ASSIGNMENT.match(args[0][0]))):
                option = args[0][0]
                args = args[1:]
                if len(option) == 2 and option[1] in with_value:
                    args = args[1:]
            args = args[plain:]
        if not args:
            return None, cwd
        command, args = os.path.basename(args[0][0]), args[1:]

        if command in ('cd', 'pushd'):
            targets = [a for a in args if a[0] == '-' or not a[0].startswith('-')]
            if not targets:
                return None, os.path.expanduser('~')
            value, wild, unknown = targets[0]
            if unknown or wild or value == '-' or (cwd is None and not os.path.isabs(value)):
                cwd = None
            else:
                cwd = os.path.normpath(os.path.join(cwd or '/', value))
            variables['PWD'] = cwd or UNKNOWN
            return None, cwd
        if command in ('export', 'local', 'declare', 'readonly'):
            for value, _, _ in args:
                match = ASSIGNMENT.match(value)
                if match:
                    variables[match.group(1)] = match.group(2)
            return None, cwd
        if command in ('bash', 'sh', 'zsh', 'dash'):
            for i, (value, _, _) in enumerate(args[:-1]):
                if re.fullmatch(r'-[a-z]*c', value):
                    return self.script(args[i + 1][0], cwd, depth + 1), cwd
            return None, cwd
        if command == 'eval':
            return self.script(' '.join(a[0] for a in args), cwd, depth + 1), cwd
        if command == 'ssh':
            i = 0
            while i < len(args) and args[i][0].startswith('-'):
                option = args[i][0]
                i += 2 if len(option) == 2 and option[1] in 'bcDEeFIiJLlmOopQRSWw' else 1
            if len(args) > i + 1:       # args[i] is the host; the other machine starts in its home folder
                remote = ' '.join(a[0] for a in args[i + 1:])
                return self.script(remote, os.path.expanduser('~'), depth + 1), cwd
            return None, cwd

        searcher = SEARCHERS.get(command)
        if not searcher:
            return None, cwd
        targets = searcher(command, args, piped)
        if targets is None:
            return None, cwd
        if from_stdin and targets == ['.']:
            return None, cwd        # xargs hands it the paths
        for target in targets:
            if isinstance(target, str):
                target = (target, False, False)
            if self.target_is_broad(target, cwd):
                where = target[0] if os.path.isabs(target[0]) else os.path.normpath(os.path.join(cwd, target[0]))
                return f'{command} would walk {where}', cwd
        return None, cwd


# ---- the hook ----

def check(payload, roots=None):
    """-> what is broad about this tool call, or None."""
    tool, data = payload.get('tool_name'), payload.get('tool_input') or {}
    if tool not in ('Bash', 'Grep', 'Glob'):
        return None
    roots = broad_roots() if roots is None else roots
    walker, cwd = Walker(roots), payload.get('cwd') or os.getcwd()
    if tool == 'Bash':
        return walker.script(data.get('command') or '', cwd)
    base = os.path.normpath(os.path.join(cwd, os.path.expanduser(data.get('path') or '.')))
    if tool == 'Grep':
        return f'the Grep tool would walk {base}' if is_broad(base, roots) else None
    pattern = os.path.expanduser(data.get('pattern') or '')
    full = os.path.join(base, pattern)
    prefix, rest = split_glob(full)
    if not rest or not is_broad(prefix, roots):
        return None
    # a pattern with no folder part matches at any depth, so it walks everything under the base
    if '/' not in pattern or glob_is_broad(full, roots):
        return f'the Glob tool would walk {prefix}'
    return None


def message(found):
    finder = os.path.join(os.path.dirname(os.path.realpath(__file__)), 'wiki_find.py')
    return (f'Broad search refused: {found}. It would read a whole disk area (repos, home or system folders) and stall every '
            f'other worker. Instead: (1) find the file in the wiki index: python3 {finder} <words>; (2) search inside ONE repo: '
            f'git -C <repo> grep -n <pattern>, or grep -r / rg with a folder inside one repo; (3) for names, a bounded pattern such as '
            f'*/features/*/checklist.md or find <folder> -maxdepth {MAX_FIND_DEPTH}. Do not work around this with another tool, and '
            f'stop any search of yours still running in the background.')


def main(stdin=sys.stdin, stdout=sys.stdout):
    try:
        found = check(json.loads(stdin.read() or '{}'))
        if found:
            stdout.write(json.dumps({'hookSpecificOutput': {'hookEventName': 'PreToolUse', 'permissionDecision': 'deny',
                                                            'permissionDecisionReason': message(found)}}))
    except Exception:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
