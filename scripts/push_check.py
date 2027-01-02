#!/usr/bin/env python3
"""push_check.py: block a push that would publish private information (emails, tokens, local paths, names).

Usable on any repo (owner 2026-12-08 Q29: the privacy check is system-wide). Rules come from ONE file outside every repo:
--rules, else $PRIVACY_RULES_FILE, else ~/.config/privacy-rules/rules.toml (format: rules.example.toml in this repo).

Modes (exactly one):
  --tree REV     every file at REV, plus the path names
  --history      every blob reachable from any ref and every commit message and author line (the one-off scan before a first public push)
  --pre-push     git's pre-push hook: reads "<local ref> <local sha> <remote ref> <remote sha>" lines on stdin; for each pushed ref scans the
                 whole tree at the pushed tip plus the message and author/committer lines of every commit being pushed
Each hit prints "<where>:<line>: [<category>] <match>" (a token is shown masked). Exit 0 clean, 1 hits (the push is blocked),
2 cannot check (rules file missing or invalid, a git command failed): never a silent pass. No per-line override.
Installed as a hook by scripts/install_push_check.sh. Standard library only.
"""
import argparse
import os
import re
import subprocess
import sys
import time
import tomllib

ZERO = re.compile(r'^0+$')
DEFAULT_RULES = os.path.join('~', '.config', 'privacy-rules', 'rules.toml')

# Long alphanumeric runs (including base64 data), 2000+ consecutive chars
B64_RUN = re.compile(r'[A-Za-z0-9_+/]{2000,}')
SCAN_BUDGET = 30  # seconds per file


def blank_base64(text):
    """Replace runs of 2000+ base64 characters with spaces to prevent slow regex matching."""
    return B64_RUN.sub(' ' * 2000, text)


class CheckError(Exception):
    """The check could not run (exit 2)."""


def rules_path(cli_path=None, env=None):
    env = os.environ if env is None else env
    return os.path.expanduser(cli_path or env.get('PRIVACY_RULES_FILE') or DEFAULT_RULES)


def load_rules(path):
    """-> (patterns: [(category, compiled)], allow: [compiled]). Raises CheckError when the file is missing or invalid."""
    try:
        with open(path, 'rb') as fh:
            data = tomllib.load(fh)
    except FileNotFoundError:
        raise CheckError(f'rules file not found: {path} (copy rules.example.toml there and fill [names])')
    except (OSError, tomllib.TOMLDecodeError) as e:
        raise CheckError(f'rules file {path} is not readable TOML: {e}')
    patterns = []
    try:
        for category, items in (data.get('rules') or {}).items():
            for item in items:
                patterns.append((category, re.compile(item)))
        for category, names in (data.get('names') or {}).items():
            for name in names:
                if str(name).strip():
                    patterns.append((category, re.compile(r'(?<!\w)' + re.escape(str(name).strip()) + r'(?!\w)', re.IGNORECASE)))
        allow = [re.compile(p) for p in ((data.get('allow') or {}).get('patterns') or [])]
    except (re.error, TypeError, AttributeError) as e:
        raise CheckError(f'rules file {path} has a bad entry: {e}')
    if not patterns:
        raise CheckError(f'rules file {path} has no rules')
    return patterns, allow


def show(category, text):
    return text[:6] + '...' if category == 'token' else text


def scan_text(text, rules, where):
    """-> [(where, line number, category, match)] for every hit not covered by the allow list.
    
    Long lines (>10KB) have base64 runs blanked first to prevent slow regex matching.
    Raises CheckError if the scan exceeds SCAN_BUDGET seconds.
    """
    patterns, allow = rules
    hits = []
    start = time.time()
    for number, line in enumerate(text.splitlines(), 1):
        # Blank base64 runs to prevent slow regex matching and false hits
        line = blank_base64(line)
        for category, rx in patterns:
            for m in rx.finditer(line):
                if any(a.fullmatch(m.group(0)) for a in allow):
                    continue
                hits.append((where, number, category, m.group(0)))
        # Check time budget after each line
        if time.time() - start > SCAN_BUDGET:
            raise CheckError(f'{where} could not be scanned within {SCAN_BUDGET:g} s')
    return hits


def git(repo, *args, data=None):
    try:
        res = subprocess.run(['git', '-C', repo, *args], input=data, capture_output=True, timeout=120)
    except (OSError, subprocess.TimeoutExpired) as e:
        raise CheckError(f'git {" ".join(args)} failed: {e}')
    if res.returncode != 0:
        raise CheckError(f'git {" ".join(args)} failed: {res.stderr.decode("utf-8", "replace").strip()}')
    return res.stdout


def decode(blob):
    """Text of a blob, or None for a binary one (a NUL byte)."""
    return None if b'\0' in blob else blob.decode('utf-8', 'replace')


def scan_tree(repo, rev, rules):
    hits = []
    for path in [p for p in git(repo, 'ls-tree', '-r', '-z', '--name-only', rev).decode('utf-8', 'replace').split('\0') if p]:
        hits += [(f'{rev[:12]}:{path}', 0, c, m) for (_, _, c, m) in scan_text(path, rules, path)]
        text = decode(git(repo, 'cat-file', 'blob', f'{rev}:{path}'))
        if text is not None:
            hits += scan_text(text, rules, f'{rev[:12]}:{path}')
    return hits


def scan_commits(repo, rev_args, rules):
    """Message, author and committer lines of every commit rev_args selects."""
    out = git(repo, 'log', '--format=%H%x00%an <%ae>%x00%cn <%ce>%x00%B%x1e', *rev_args).decode('utf-8', 'replace')
    hits = []
    for record in [r.strip('\n') for r in out.split('\x1e') if r.strip()]:
        sha, author, committer, body = (record.split('\0') + ['', '', ''])[:4]
        where = f'commit {sha[:12]}'
        hits += scan_text(f'author {author}\ncommitter {committer}', rules, where + ' (identity)')
        hits += scan_text(body, rules, where + ' (message)')
    return hits


def scan_history(repo, rules):
    hits = scan_commits(repo, ['--all'], rules)
    listing = git(repo, 'rev-list', '--objects', '--all').decode('utf-8', 'replace').splitlines()
    names = {}
    for line in listing:
        sha, _, path = line.partition(' ')
        if path:
            names.setdefault(sha, path)
    if not names:
        return hits
    types = git(repo, 'cat-file', '--batch-check=%(objectname) %(objecttype)', data='\n'.join(names).encode()).decode().splitlines()
    for line in types:
        sha, _, kind = line.partition(' ')
        if kind != 'blob':
            continue
        path = names[sha]
        hits += [(f'{path} (blob {sha[:12]})', 0, c, m) for (_, _, c, m) in scan_text(path, rules, path)]
        text = decode(git(repo, 'cat-file', 'blob', sha))
        if text is not None:
            hits += scan_text(text, rules, f'{path} (blob {sha[:12]})')
    return hits


def scan_pre_push(repo, lines, rules):
    hits = []
    for line in lines:
        parts = line.split()
        if len(parts) != 4:
            continue
        _, local_sha, _, remote_sha = parts
        if ZERO.match(local_sha):
            continue  # a branch deletion publishes nothing
        hits += scan_tree(repo, local_sha, rules)
        rev_args = [local_sha, '--not', '--remotes'] if ZERO.match(remote_sha) else [f'{remote_sha}..{local_sha}']
        hits += scan_commits(repo, rev_args, rules)
    return hits


def main(argv=None, stdin=None, env=None):
    ap = argparse.ArgumentParser(description='Block a push that would publish private information.')
    ap.add_argument('--repo', default='.')
    ap.add_argument('--rules')
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument('--tree', metavar='REV')
    mode.add_argument('--history', action='store_true')
    mode.add_argument('--pre-push', action='store_true')
    ap.add_argument('hook_args', nargs='*', help='the remote name and url git passes to a pre-push hook (unused)')
    args = ap.parse_args(argv)
    try:
        rules = load_rules(rules_path(args.rules, env))
        if args.tree:
            hits = scan_tree(args.repo, args.tree, rules)
        elif args.history:
            hits = scan_history(args.repo, rules)
        else:
            hits = scan_pre_push(args.repo, (stdin or sys.stdin).read().splitlines(), rules)
    except CheckError as e:
        print(f'push_check: cannot check: {e}', file=sys.stderr)
        return 2
    for where, number, category, match in hits:
        print(f'{where}:{number}: [{category}] {show(category, match)}', file=sys.stderr)
    if hits:
        print(f'push_check: {len(hits)} hit(s): the push is blocked. Replace the values with placeholders; there is no override.', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
