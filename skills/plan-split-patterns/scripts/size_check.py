#!/usr/bin/env python3
"""Run Feature Forge's size check on item drafts BEFORE typing them into Feature Forge.

usage: size_check.py <drafts.json>   drafts.json = [{"title":..., "body":..., "repo": "<repo folder name>"}]
Prints the warnings per draft, plus what the lint cannot see: a body that names no source file or more than one.
A named file counts when that repo tracks it (git ls-files), or when it sits in a folder the repo tracks.
Exit 1 when any draft has a finding. A clean result is necessary, not enough: see SKILL.md "Sizing before filing".
"""
import json, os, re, subprocess, sys
from pathlib import Path

PATH_RE = re.compile(r"\b((?:[\w-]+/)+[\w.-]+\.(?:js|py|sh|html|css))\b")


def cfg(name):
    return subprocess.run([os.path.expanduser("~/.local/bin/skill-config"), "get", name], capture_output=True, text=True, check=True).stdout.strip()


def ls_files(root):
    done = subprocess.run(["git", "-C", str(root), "ls-files"], capture_output=True, text=True)
    if done.returncode != 0:
        raise RuntimeError(done.stderr.strip() or f"git ls-files exited {done.returncode}")
    return done.stdout.splitlines()


def named_files(body, tracked_paths):
    """Source files the body names that the repo tracks: the file itself, or any file in a tracked folder."""
    tracked = set(tracked_paths)
    folders = set()
    for p in tracked:
        parts = p.split("/")[:-1]
        folders.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    names = set(PATH_RE.findall(body))
    keep = [f for f in names if (f in tracked or os.path.dirname(f) in folders) and ".test." not in f and "/test" not in f]
    return sorted(keep)


def main():
    repos = Path(cfg("REPOS"))
    sys.path.insert(0, str(repos / "feature-forge"))
    from server.core.piece_size_lint import lint_sizes
    drafts = json.loads(Path(sys.argv[1]).read_text())
    rows = [{"title": d["title"], "body": d["body"], "repoRoot": str(repos / d["repo"])} for d in drafts]
    bad = 0
    for d, warns in zip(drafts, lint_sizes(rows, repos / "agent-manager")):
        try:
            files = named_files(d["body"], ls_files(repos / d["repo"]))
        except (OSError, RuntimeError) as err:
            files = None
            warns = warns + [f"skill: repo not readable: {err}"]
        if files is not None and len(files) != 1:
            warns = warns + [f"skill: names {len(files)} source files ({', '.join(files) or 'none'}); a piece names exactly one"]
        bad += bool(warns)
        print(("OK   " if not warns else "FIX  ") + d["title"])
        for w in warns:
            print("       " + w)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
