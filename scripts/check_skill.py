#!/usr/bin/env python3
"""check_skill.py <skill dir>: check one managed skill's SKILL.md against the standard shape (skill-builder section 1).

  - sections Purpose, Steps (Duties for a role skill), Scripts, Learned, Automated must appear in that order;
  - each numbered step ends with [automated by: <feature-forge slug> FF-n] or [stays manual: <reason>]
    (a trailing [claude-only: ...] marker is allowed after the pointer); otherwise it is listed as a gap;
  - for each automated pointer the item's task id is read from <forge root>/features/<slug>/checklist.md, the task is
    looked up in the queue folders, and a merged one prints 'trim due: step N (<task> merged)'.

Exit 0 clean, 1 gaps or trims due. Nothing is guessed: a missing root, checklist, item or task is a reported gap.

No machine default (principle P-22). Each root comes from, in order: the flag, the environment variable, skill-config.
  --forge-root / SKILL_CHECK_FORGE_ROOT   folder holding features/<slug>/checklist.md
                                          (else skill-config REPOS + /feature-forge)
  --queues-root / SKILL_CHECK_QUEUES_ROOT folder holding queue/ or <project>/queue/ folders
                                          (else skill-config REPOS)
Standard library only.
"""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

SECTIONS = ['purpose', 'steps', 'scripts', 'learned', 'automated']
HEADING = re.compile(r'^#{1,6}\s*(?:\d+[.)]?\s*)?(purpose|steps|duties|scripts|learned|automated)\b', re.I)
STEP = re.compile(r'^(\d+)[.)]\s')
CLAUDE_ONLY = re.compile(r'\s*\[claude-only:[^\]]*\]\s*$')
POINTER = re.compile(r'\[(automated by|stays manual):\s*([^\]]*)\]\s*$')
AUTOMATED = re.compile(r'^(\S+)\s+(FF-\d+)$')
ITEM = re.compile(r'^\s*- \[[ x]\] (FF-\d+)\b.*$')
SKIP_DIRS = {'worklogs', 'node-packages'}


def resolve_roots(forge, queues, env):
    """-> (forge root or None, queues root or None). Flag, then env var, then skill-config; no default."""
    forge = forge or env.get('SKILL_CHECK_FORGE_ROOT')
    queues = queues or env.get('SKILL_CHECK_QUEUES_ROOT')
    if not (forge and queues):
        try:
            from skill_config import value
            repos = value('REPOS', env=env, missing=None)
        except Exception:
            repos = None
        if repos:
            forge = forge or os.path.join(repos, 'feature-forge')
            queues = queues or repos
    return forge, queues


def split_body(text):
    lines = text.splitlines()
    if lines and lines[0].strip() == '---':
        for i in range(1, len(lines)):
            if lines[i].strip() == '---':
                return lines[i + 1:]
    return lines


def parse(text):
    """-> (section names in order, [(step number, step text)])."""
    names, steps, current, in_steps = [], [], None, False
    for line in split_body(text):
        h = HEADING.match(line)
        if h:
            name = h.group(1).lower()
            name = 'steps' if name == 'duties' else name
            names.append(name)
            in_steps = name == 'steps'
            current = None
            continue
        if line.startswith('#'):
            in_steps, current = False, None
            continue
        if not in_steps:
            continue
        m = STEP.match(line)
        if m:
            current = [int(m.group(1)), line]
            steps.append(current)
        elif current is not None and line.strip():
            current[1] += ' ' + line.strip()
        else:
            current = None
    return names, [(n, t.strip()) for n, t in steps]


def pointer_of(step_text):
    """-> (kind, detail) or None."""
    m = POINTER.search(CLAUDE_ONLY.sub('', step_text))
    return (m.group(1), m.group(2).strip()) if m else None


def checklist_task(forge, slug, item):
    """-> (task id or None, problem or None)."""
    path = os.path.join(forge, 'features', slug, 'checklist.md')
    try:
        text = Path(path).read_text()
    except OSError:
        return None, f'checklist for {slug} not found'
    for line in text.splitlines():
        m = ITEM.match(line)
        if m and m.group(1) == item:
            t = re.search(r'task: ?(\S+?)(?:\s|-->|$)', line)
            return (t.group(1), None) if t else (None, f'{slug} {item} has no task id yet')
    return None, f'{slug} has no item {item}'


def find_task(queues, task):
    """-> (state folder, record) or (None, None). Looks in <queues>/queue and <queues>/*/queue."""
    bases = [os.path.join(queues, 'queue')]
    try:
        bases += [os.path.join(queues, d, 'queue') for d in sorted(os.listdir(queues))]
    except OSError:
        pass
    for base in bases:
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            if task + '.json' in files:
                state = os.path.relpath(root, base)
                try:
                    with open(os.path.join(root, task + '.json')) as fh:
                        rec = json.load(fh)
                except (OSError, ValueError):
                    rec = {}
                if not isinstance(rec, dict):
                    rec = {}
                return state, rec
    return None, None


def check(skill_dir, forge, queues):
    """-> (gaps, trims): lists of message strings."""
    gaps, trims = [], []
    try:
        text = (Path(skill_dir) / 'SKILL.md').read_text()
    except OSError:
        return [f'no SKILL.md in {skill_dir}'], []
    names, steps = parse(text)
    seen = [n for n in names if n in SECTIONS]
    for n in SECTIONS:
        if n not in seen:
            gaps.append(f'section {n.capitalize()} missing')
    expected = [n for n in SECTIONS if n in seen]
    if seen != expected:
        gaps.append('sections out of order (expected Purpose, Steps, Scripts, Learned, Automated)')
    for number, step in steps:
        ptr = pointer_of(step)
        if not ptr:
            gaps.append(f'step {number} unpointered')
            continue
        if ptr[0] == 'stays manual':
            if not ptr[1]:
                gaps.append(f'step {number}: stays manual without a reason')
            continue
        m = AUTOMATED.match(ptr[1])
        if not m:
            gaps.append(f'step {number}: pointer has no slug and FF-n')
            continue
        slug, item = m.groups()
        if not forge or not queues:
            gaps.append(f'cannot resolve pointer for step {number}: feature-forge root not configured '
                        '(--forge-root/--queues-root, SKILL_CHECK_FORGE_ROOT/SKILL_CHECK_QUEUES_ROOT or skill-config REPOS)')
            continue
        task, problem = checklist_task(forge, slug, item)
        if problem:
            gaps.append(f'step {number}: {problem}')
            continue
        state, rec = find_task(queues, task)
        if state is None:
            gaps.append(f'step {number}: task {task} not found in the queue folders')
        elif state.split(os.sep)[0] == 'done' and rec.get('mergedAt'):
            trims.append(f'trim due: step {number} ({task} merged)')
    return gaps, trims


def main(argv=None, env=None):
    env = os.environ if env is None else env
    ap = argparse.ArgumentParser(description='Check a skill against the standard shape and list trims due.')
    ap.add_argument('skill_dir')
    ap.add_argument('--forge-root')
    ap.add_argument('--queues-root')
    args = ap.parse_args(argv)
    forge, queues = resolve_roots(args.forge_root, args.queues_root, env)
    gaps, trims = check(args.skill_dir, forge, queues)
    for g in gaps:
        print(f'gap: {g}')
    for t in trims:
        print(t)
    return 1 if gaps or trims else 0


if __name__ == '__main__':
    sys.exit(main())
