#!/usr/bin/env python3
"""move_skills.py: bring a machine's skills into this repo, then point the machine at the repo copy.

Two steps, run at different times (the copy goes through review before anything is linked):
  copy  [NAME...]  copy each skill folder from --from (default ~/.claude/skills) into <repo>/skills/<NAME>. A skill is copied only
                   when every text file in it passes the privacy rules (scripts/push_check.py, the machine's rules file): a skill with
                   hits is skipped and its hits are listed, so nothing private enters the repo. An existing repo copy is replaced.
  link  [NAME...]  replace ~/.claude/skills/<NAME> with a symlink to <repo>/skills/<NAME>. Only when the two hold the same files
                   (after the exclusions below); the old folder is kept under ~/.claude/skills-backup/<date>/<NAME>. A skill that is
                   already a link to the repo copy is left alone; one that differs from the repo copy is refused with the files that differ.
  link-claude-md   replace ~/.claude/CLAUDE.md with a symlink to <repo>/claude-md/CLAUDE.md (the same standing instructions on every
                   node, owner 2026-12-09); the old file is kept under ~/.claude/skills-backup/<date>/CLAUDE.md; an existing link to it is left alone.
No NAME: every skill folder in --from. Never taken: names starting with '.', 'synced' (claude.ai's own synced skills), and inside a
skill any '*.bak*' file or folder and '__pycache__'. --dry-run prints what would happen and changes nothing.
Exit 0 when every named skill was handled, 1 when any was skipped or refused, 2 when the privacy rules cannot be read.
Standard library only.
"""
import argparse
import datetime
import filecmp
import os
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import push_check  # noqa: E402

SKIP_SKILLS = {'synced'}


def skill_names(src, names):
    if names:
        return list(names)
    return sorted(p.name for p in Path(src).iterdir() if p.is_dir() and not p.name.startswith('.') and p.name not in SKIP_SKILLS and '.bak' not in p.name)


def files_of(folder):
    """Relative paths of the files a skill brings (exclusions applied), sorted."""
    out = []
    for root, dirs, files in os.walk(folder, followlinks=False):
        dirs[:] = sorted(d for d in dirs if not ('.bak' in d or d == '__pycache__'))
        for f in sorted(files):
            if '.bak' in f:
                continue
            out.append(os.path.relpath(os.path.join(root, f), folder))
    return out


def privacy_hits(folder, rules):
    hits = []
    for rel in files_of(folder):
        data = (Path(folder) / rel).read_bytes()
        hits += [(rel, n, c, m) for (_, n, c, m) in push_check.scan_text(rel, rules, rel)]
        if b'\0' not in data:
            hits += [(rel, n, c, m) for (_, n, c, m) in push_check.scan_text(data.decode('utf-8', 'replace'), rules, rel)]
    return hits


def copy_skill(name, src, repo, rules, dry_run, log):
    folder = Path(src) / name
    if name in SKIP_SKILLS or name.startswith('.') or not folder.is_dir():
        log(f'{name}: SKIPPED (not a skill folder this script takes)')
        return False
    hits = privacy_hits(folder, rules)
    if hits:
        log(f'{name}: SKIPPED, {len(hits)} privacy hit(s); replace them with placeholders first:')
        for rel, n, c, m in hits:
            log(f'  {rel}:{n}: [{c}] {push_check.show(c, m)}')
        return False
    dest = Path(repo) / 'skills' / name
    files = files_of(folder)
    if dry_run:
        log(f'{name}: would copy {len(files)} file(s) to {dest}')
        return True
    if dest.exists():
        shutil.rmtree(dest)
    for rel in files:
        (dest / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(folder / rel, dest / rel)
    log(f'{name}: copied {len(files)} file(s) to {dest}')
    return True


def differences(a, b):
    fa, fb = files_of(a), files_of(b)
    diff = sorted(set(fa) ^ set(fb))
    diff += [rel for rel in sorted(set(fa) & set(fb)) if not filecmp.cmp(Path(a) / rel, Path(b) / rel, shallow=False)]
    return diff


def link_skill(name, src, repo, dry_run, log, today):
    live = Path(src) / name
    target = (Path(repo) / 'skills' / name).resolve()
    if not target.is_dir():
        log(f'{name}: REFUSED, the repo has no skills/{name} (copy it in and merge it first)')
        return False
    if live.is_symlink():
        if Path(os.path.realpath(live)) == target:
            log(f'{name}: already linked to {target}')
            return True
        log(f'{name}: REFUSED, {live} is a link to {os.readlink(live)}, not to the repo copy')
        return False
    if live.exists():
        diff = differences(live, target)
        if diff:
            log(f'{name}: REFUSED, the live folder and the repo copy differ: {", ".join(diff[:10])}')
            return False
    backup = Path(src).parent / 'skills-backup' / today / name
    if dry_run:
        log(f'{name}: would link {live} -> {target}' + (f' (old folder to {backup})' if live.exists() else ''))
        return True
    if live.exists():
        backup.parent.mkdir(parents=True, exist_ok=True)
        if backup.exists():
            log(f'{name}: REFUSED, backup {backup} already exists')
            return False
        shutil.move(str(live), str(backup))
    live.symlink_to(target)
    log(f'{name}: linked {live} -> {target}' + (f', old folder kept at {backup}' if backup.exists() else ''))
    return True


def link_claude_md(src, repo, dry_run, log, today):
    """~/.claude/CLAUDE.md (the parent of --from) becomes a link to <repo>/claude-md/CLAUDE.md; the old file is backed up once."""
    live = Path(src).parent / 'CLAUDE.md'
    target = (Path(repo) / 'claude-md' / 'CLAUDE.md').resolve()
    if not target.is_file():
        log('CLAUDE.md: REFUSED, the repo has no claude-md/CLAUDE.md')
        return False
    if live.is_symlink() and Path(os.path.realpath(live)) == target:
        log(f'CLAUDE.md: already linked to {target}')
        return True
    backup = Path(src).parent / 'skills-backup' / today / 'CLAUDE.md'
    if live.exists() or live.is_symlink():
        if backup.exists():
            log(f'CLAUDE.md: REFUSED, backup {backup} already exists')
            return False
    if dry_run:
        log(f'CLAUDE.md: would link {live} -> {target}' + (f' (old file to {backup})' if live.exists() else ''))
        return True
    if live.exists() or live.is_symlink():
        backup.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(live), str(backup))
    live.symlink_to(target)
    log(f'CLAUDE.md: linked {live} -> {target}' + (f', old file kept at {backup}' if backup.exists() else ''))
    return True


def main(argv=None, log=print, today=None):
    ap = argparse.ArgumentParser(description='Copy skills into the repo, then link the machine to the repo copy.')
    ap.add_argument('step', choices=['copy', 'link', 'link-claude-md'])
    ap.add_argument('names', nargs='*')
    ap.add_argument('--from', dest='src', default=os.path.expanduser(os.path.join('~', '.claude', 'skills')))
    ap.add_argument('--repo', default=str(HERE.parent))
    ap.add_argument('--rules')
    ap.add_argument('--dry-run', action='store_true')
    args = ap.parse_intermixed_args(argv)
    names = skill_names(args.src, args.names)
    ok = True
    if args.step == 'copy':
        try:
            rules = push_check.load_rules(push_check.rules_path(args.rules))
        except push_check.CheckError as e:
            log(f'move_skills: cannot check privacy: {e}')
            return 2
        for n in names:
            ok = copy_skill(n, args.src, args.repo, rules, args.dry_run, log) and ok
    elif args.step == 'link-claude-md':
        ok = link_claude_md(args.src, args.repo, args.dry_run, log, today or datetime.date.today().isoformat())
    else:
        day = today or datetime.date.today().isoformat()
        for n in names:
            ok = link_skill(n, args.src, args.repo, args.dry_run, log, day) and ok
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
