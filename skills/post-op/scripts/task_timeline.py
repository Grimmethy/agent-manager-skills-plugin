#!/usr/bin/env python3
"""Compact stage history of task records, by the id's full trailing number.
Usage: task_timeline.py <number> [<number> ...]   (run with python3 -I; read-only)"""
import glob, json, re, subprocess, sys

def config(name):
    return subprocess.run(['skill-config', 'get', name], capture_output=True, text=True).stdout.strip()

repos = config('REPOS')
for num in sys.argv[1:]:
    paths = []
    # agent-manager keeps its own queue inside its checkout, every other repo in <repo>-pipeline
    for root in ('*-pipeline/queue', 'agent-manager/queue'):
        for depth in ('*', '*/*'):
            paths += glob.glob(f'{repos}/{root}/{depth}/*{num}.json')
    for path in sorted(p for p in set(paths) if '/worklogs/' not in p):
        d = json.load(open(path))
        print('=====', path[len(repos) + 1:], '| created', d.get('createdAt'), '| merged', d.get('mergedAt'))
        prev, more = None, 0
        for e in d.get('history', []):
            line = f"{e.get('stage')} | {str(e.get('detail') or e.get('reason') or '').replace(chr(10), ' ')[:150]}"
            key = re.sub(r'\d+', '', line)
            if key == prev:
                more += 1
                continue
            if more:
                print(f'     (+{more} similar)')
            prev, more = key, 0
            print(' ', str(e.get('at', ''))[5:16], line)
        if more:
            print(f'     (+{more} similar)')
