#!/usr/bin/env python3
"""Run Feature Forge's size check on item drafts BEFORE typing them into Feature Forge.

usage: size_check.py <drafts.json>   drafts.json = [{"title":..., "body":..., "repo": "<repo folder name>"}]
Prints the warnings per draft, plus what the lint cannot see: a body that names no source file or more than one.
Exit 1 when any draft has a finding. A clean result is necessary, not enough: see SKILL.md "Sizing before filing".
"""
import json, os, re, subprocess, sys
from pathlib import Path


def cfg(name):
    return subprocess.run([os.path.expanduser("~/.local/bin/skill-config"), "get", name], capture_output=True, text=True, check=True).stdout.strip()


def main():
    repos = Path(cfg("REPOS"))
    sys.path.insert(0, str(repos / "feature-forge"))
    from server.core.piece_size_lint import lint_sizes
    drafts = json.loads(Path(sys.argv[1]).read_text())
    rows = [{"title": d["title"], "body": d["body"], "repoRoot": str(repos / d["repo"])} for d in drafts]
    bad = 0
    for d, warns in zip(drafts, lint_sizes(rows, repos / "agent-manager")):
        files = sorted(set(re.findall(r"\b(?:src|bin|scripts|server|python|web|lib)/[\w./-]+\.(?:js|py|sh|html|css)\b", d["body"])))
        files = [f for f in files if ".test." not in f and "/test" not in f]
        if len(files) != 1:
            warns = warns + [f"skill: names {len(files)} source files ({', '.join(files) or 'none'}); a piece names exactly one"]
        bad += bool(warns)
        print(("OK   " if not warns else "FIX  ") + d["title"])
        for w in warns:
            print("       " + w)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
