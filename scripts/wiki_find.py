#!/usr/bin/env python3
"""Find files by words in the generated wiki index, without walking any repo (owner 2026-12-21: no system-wide searches).

  wiki_find.py WORD...            files whose repo, path or description holds every word: absolute path -- description
  wiki_find.py --repo NAME WORD...   only that repo
  wiki_find.py --any WORD...      any of the words is enough
  wiki_find.py --pages WORD...    also search the lines of the index pages (done anyway when nothing else matches)
  -n N                            show at most N files (default 30)

The index is <AM_STATE>/wiki-index ($WIKI_INDEX_DIR overrides): system-index.md, <repo>/descriptions.json and <repo>/pages/. Only those
are read, never the other folders there. It is written by Agent Manager on the primary node.
Exit 0: something found. 1: nothing found. 2: no index on this machine. Standard library only.
"""
import argparse
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from skill_config import value  # noqa: E402


def index_dir():
    state = value('AM_STATE', missing='') or '~/.local/state/agent-manager'
    return os.path.expanduser(os.environ.get('WIKI_INDEX_DIR') or os.path.join(state, 'wiki-index'))


def repo_roots():
    """{repo folder name: its path} from Agent Manager's project list; a repo not listed is taken to be under REPOS."""
    out = {}
    try:
        with open(os.path.join(os.path.expanduser(value('AM_REPO', missing='')), 'projects.json'), encoding='utf-8') as fh:
            for project in json.load(fh):
                root = project['repoRoot']
                out.setdefault(os.path.basename(root.rstrip('/')), root)
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return out


def root_of(repo, roots):
    if repo in roots:
        return roots[repo]
    repos = value('REPOS', missing='')
    return os.path.join(os.path.expanduser(repos), repo) if repos else repo


def repo_names(index, only=None):
    """The folders of the index that describe a repo."""
    with os.scandir(index) as entries:
        names = sorted(e.name for e in entries if e.is_dir() and os.path.isfile(os.path.join(e.path, 'descriptions.json')))
    return [n for n in names if only is None or n == only]


def file_matches(index, words, match, only=None):
    """-> [(score, repo, path, description)], best first."""
    found = []
    for repo in repo_names(index, only):
        try:
            with open(os.path.join(index, repo, 'descriptions.json'), encoding='utf-8') as fh:
                entries = json.load(fh)
            items = entries.items()
        except (OSError, ValueError, AttributeError):
            continue
        for path, entry in items:
            line = entry.get('line', '') if isinstance(entry, dict) else ''
            text = f'{repo} {path} {line}'.lower()
            if match(word in text for word in words):
                name, low = os.path.basename(path).lower(), path.lower()
                score = sum(4 * (w in name) + 2 * (w in low) + (w in text) for w in words) - ('.test.' in name)
                found.append((score, repo, path, line))
    found.sort(key=lambda f: (-f[0], f[1], f[2]))
    return found


def page_files(index, only=None):
    if only is None:
        yield os.path.join(index, 'system-index.md')
    folders = [os.path.join(index, repo, 'pages') for repo in repo_names(index, only)]
    if only is None:
        folders.append(os.path.join(index, 'feature-status'))
    for folder in folders:
        for here, _, files in os.walk(folder):
            yield from (os.path.join(here, f) for f in sorted(files) if f.endswith('.md'))


def machine_files(index=None):
    """-> (files, found): the machine-page .md files directly under <index>/machines/, sorted. A missing folder gives ([], False)."""
    folder = os.path.join(index or index_dir(), 'machines')
    try:
        with os.scandir(folder) as entries:
            files = sorted(e.path for e in entries if e.is_file() and e.name.endswith('.md'))
    except OSError:
        return [], False
    return files, True


def machine_rows(page):
    """Yield (path, description) from a machine page; the machine is the file name without .md.

    ASSUMED row format (FF-29's writer output could not be read here): a list line `- <path> -- <description>`,
    the path optionally in backticks. Any other line is skipped.
    """
    try:
        with open(page, encoding='utf-8', errors='replace') as fh:
            lines = fh.read().splitlines()
    except OSError:
        return
    for raw in lines:
        row = raw.strip()
        if not row.startswith(('- ', '* ')):
            continue
        path, sep, line = row[2:].partition(' -- ')
        path = path.strip().strip('`').strip()
        if not sep or not path:
            continue
        yield path, re.sub(r'\s+', ' ', line).strip()


def machine_matches(term, limit, index=None):
    """-> [(score, machine, path, line)], best first, at most limit; every word of term must be in the row."""
    words = [w for w in str(term).lower().split() if w]
    if not words:
        return []
    found = []
    for page in machine_files(index)[0]:
        machine = os.path.basename(page)[:-3]
        for path, line in machine_rows(page):
            text = f'{machine} {path} {line}'.lower()
            if all(w in text for w in words):
                name, low = os.path.basename(path).lower(), path.lower()
                score = sum(4 * (w in name) + 2 * (w in low) + (w in text) for w in words) - ('.test.' in name)
                found.append((score, machine, path, line))
    found.sort(key=lambda f: (-f[0], f[1], f[2]))
    return found[:max(limit, 0)]


def page_matches(index, words, match, limit, only=None):
    found = []
    for page in page_files(index, only):
        try:
            with open(page, encoding='utf-8', errors='replace') as fh:
                for line in fh:
                    low = line.lower()
                    if match(word in low for word in words):
                        found.append((page, re.sub(r'\s+', ' ', line).strip()))
                        if len(found) >= limit:
                            return found
        except OSError:
            continue
    return found


def main(argv=None, out=sys.stdout, err=sys.stderr):
    parser = argparse.ArgumentParser(prog='wiki_find.py', description='Find files by words in the wiki index.')
    parser.add_argument('words', nargs='+')
    parser.add_argument('--repo')
    parser.add_argument('--any', action='store_true')
    parser.add_argument('--pages', action='store_true')
    parser.add_argument('-n', type=int, default=30)
    args = parser.parse_args(argv)
    index, words = index_dir(), [w.lower() for w in args.words]
    match = any if args.any else all
    if not os.path.isdir(index):
        err.write(f'no wiki index at {index}: it is written on the primary node; run this there\n')
        return 2
    files = file_matches(index, words, match, args.repo)
    roots = repo_roots()
    for _, repo, path, line in files[:args.n]:
        out.write(f'{os.path.join(root_of(repo, roots), path)} -- {line}\n')
    if len(files) > args.n:
        out.write(f'({len(files) - args.n} more: add a word, --repo NAME, or -n)\n')
    machines = []
    if not args.repo:
        _, machines_found = machine_files(index)
        if not machines_found:
            out.write(f'no machine pages under {index}\n')
        machines = machine_matches(' '.join(words), args.n, index)
    for _, machine, path, line in machines:
        out.write(f'machine: {path} -- {line}\n')
    pages = page_matches(index, words, match, args.n, args.repo) if args.pages or not (files or machines) else []
    for page, line in pages:
        out.write(f'{page}: {line}\n')
    if files or machines or pages:
        return 0
    err.write('nothing in the index: try fewer words or --any, then git grep inside the one repo it should be in\n')
    return 1


if __name__ == '__main__':
    sys.exit(main())
