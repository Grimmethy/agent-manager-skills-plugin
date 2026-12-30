#!/usr/bin/env python3
"""unread.py <repos folder> <work folder> [--days N] [--list N]: stuck tasks no chat has looked at yet. Reads files only.

A task counts as looked at when its number, or its file name when it has none, stands in a case ledger or result file under the work folder. Prints one line per
project, then the newest unread tasks. The chats rest only when the total is 0."""
import argparse
import glob
import json
import os
import re
import time

SEEN = ('unblocker/*.jsonl', 'unblocker/*.md', 'unblocker/*.tsv', 'first-failures/*.jsonl', 'goal-checks/*.jsonl',
        'manager-chat/*.jsonl', 'manager-chat/*.md')
NUMBER = re.compile(r'\d{13}(?:-\d+)*|HUB\d+-\d+')


def seen(work):
    text = []
    for pattern in SEEN:
        for path in glob.glob(os.path.join(work, pattern)):
            with open(path, encoding='utf-8', errors='replace') as f:
                text.append(f.read())
    text = '\n'.join(text)
    return set(NUMBER.findall(text)), text


def unread(repos, known, text, days):
    since, rows = time.time() - days * 86400, []
    queues = [os.path.join(repos, 'agent-manager', 'queue')] + sorted(glob.glob(os.path.join(repos, '*-pipeline', 'queue')))
    done = set()
    for queue in queues:
        if os.path.realpath(queue) in done:
            continue
        done.add(os.path.realpath(queue))
        for state in ('blocked', 'needs-clarification'):
            for path in glob.glob(os.path.join(queue, state, '*.json')):
                number = NUMBER.findall(os.path.basename(path))
                try:
                    at = os.path.getmtime(path)
                except OSError:
                    continue
                if at >= since and not (number[-1] in known if number else os.path.basename(path)[:-5] in text):
                    rows.append((at, os.path.relpath(queue, repos).split(os.sep)[0], state, path))
    return sorted(rows, reverse=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('repos')
    parser.add_argument('work')
    parser.add_argument('--days', type=float, default=3)
    parser.add_argument('--list', type=int, default=20)
    args = parser.parse_args()
    rows, count = unread(args.repos, *seen(args.work), args.days), {}
    for _, project, state, _ in rows:
        count[(project, state)] = count.get((project, state), 0) + 1
    print(json.dumps({'unread': len(rows), 'days': args.days}))
    for (project, state), n in sorted(count.items(), key=lambda item: -item[1]):
        print(f'{n:5d} {project} {state}')
    for _, _, _, path in rows[:args.list]:
        print(path)


if __name__ == '__main__':
    main()
