#!/usr/bin/env python3
"""hand_built_flag.py -- say whether a feature's checklist items were built by hand (carried by a person), not by the pipeline.

Usage: python3 -I skills/post-op/scripts/hand_built_flag.py <feature-folder>
Read-only: reads the checklist, the agent-manager ledger and the archive folder once each, writes nothing.

Settings come from the environment, or from the KEY=VALUE file named by FEEDER_ENV
(default ~/.config/feature-manager/feeder.env). Environment values win over the file.
  FEEDER_GH_ROOT  folder holding the repos (no default; an error if neither it nor FEEDER_AM_ROOT is set)
  FEEDER_AM_ROOT  agent-manager checkout (default <GH_ROOT>/agent-manager)
  FEEDER_FF_DIR   Feature Forge features folder (default <GH_ROOT>/feature-forge/features)

Output:
  EXCLUDED <task-id> hand-carry: no pipeline event in ledger and done/_archived_no_action
  HAND-BUILT: n of m items                every marked item is hand-carried and has no pipeline event
  PIPELINE: k of m items measured         at least one item is measured by the pipeline
  HAND-BUILT: UNKNOWN (<path> unreadable) a source is missing, unreadable or holds no records
"""
import os
import re
import sys

SOURCES = 'ledger and done/_archived_no_action'
ITEM = re.compile(r'^\s*- \[[ x]\].*?<!--.*?\btask:\s*([^\s>]+?)(?=\s|>|--|$)')
SUPERSEDED = re.compile(r'superseded:(.*)', re.I)


def load_env_file():
    p = os.environ.get('FEEDER_ENV', os.path.expanduser('~/.config/feature-manager/feeder.env'))
    if not os.path.exists(p):
        return
    for line in open(p, errors='replace'):
        line = line.strip()
        if not line or line.startswith('#') or '=' not in line:
            continue
        k, _, v = line.partition('=')
        os.environ.setdefault(k.strip(), v.strip())


load_env_file()
GH = os.environ.get('FEEDER_GH_ROOT', '')
AM = os.environ.get('FEEDER_AM_ROOT') or (f'{GH}/agent-manager' if GH else '')
FF = os.environ.get('FEEDER_FF_DIR') or (f'{GH}/feature-forge/features' if GH else '')


def is_hand(line):
    m = SUPERSEDED.search(line)
    return bool(m) and 'hand carry' in m.group(1).lower()


def read_text(path):
    with open(path, errors='replace') as f:
        return f.read()


def load_items(path):
    items = []
    for line in read_text(path).splitlines():
        m = ITEM.match(line)
        if m:
            items.append((m.group(1), is_hand(line)))
    return items


def load_sources(am):
    ledger_path = os.path.join(am, 'ledger.jsonl')
    archive = os.path.join(am, 'done', '_archived_no_action')
    try:
        ledger = read_text(ledger_path)
    except OSError:
        return None, f'HAND-BUILT: UNKNOWN ({ledger_path} unreadable)'
    if not ledger.strip():
        return None, f'HAND-BUILT: UNKNOWN ({ledger_path} unreadable: zero records)'
    try:
        names = sorted(os.listdir(archive))
    except OSError:
        return None, f'HAND-BUILT: UNKNOWN ({archive} unreadable)'
    texts = [ledger]
    for name in names:
        path = os.path.join(archive, name)
        if not os.path.isfile(path):
            continue
        try:
            texts.append(name + '\n' + read_text(path))
        except OSError:
            return None, f'HAND-BUILT: UNKNOWN ({path} unreadable)'
    if len(texts) == 1:
        return None, f'HAND-BUILT: UNKNOWN ({archive} unreadable: zero records)'
    return texts, None


def has_event(task_id, texts):
    pat = re.compile(r'(?<![\w-])' + re.escape(task_id) + r'(?![\w-])')
    return any(pat.search(t) for t in texts)


def main(argv):
    if len(argv) != 2:
        sys.exit('usage: python3 -I skills/post-op/scripts/hand_built_flag.py <feature-folder>')
    if not GH and not os.environ.get('FEEDER_AM_ROOT'):
        sys.exit('hand_built_flag: no root set: set FEEDER_GH_ROOT or FEEDER_AM_ROOT (env, or in FEEDER_ENV)')
    checklist = os.path.join(argv[1], 'checklist.md') if os.path.isdir(argv[1]) else argv[1]
    try:
        items = load_items(checklist)
    except OSError:
        print(f'HAND-BUILT: UNKNOWN ({checklist} unreadable)')
        return 0
    texts = None
    if any(hand for _, hand in items):
        texts, problem = load_sources(AM)
        if problem:
            print(problem)
            return 0
    measured, excluded = [], []
    for task_id, hand in items:
        if hand and not has_event(task_id, texts):
            excluded.append(task_id)
            print(f'EXCLUDED {task_id} hand-carry: no pipeline event in {SOURCES}')
        else:
            measured.append(task_id)
    if excluded and not measured:
        print(f'HAND-BUILT: {len(excluded)} of {len(items)} items')
    else:
        print(f'PIPELINE: {len(measured)} of {len(items)} items measured')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
