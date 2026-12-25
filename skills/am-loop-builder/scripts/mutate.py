#!/usr/bin/env python3
"""Mutation check: apply each (old -> new) edit to ONE file, run a test command, and report which edits the tests did NOT notice.

usage: mutate.py --dir <worktree> --file <path relative to dir> --cmd "<test command, run in dir>" --muts <muts.json>
muts.json: [["exact old text", "replacement"], ...]   (old text must occur in the file; the first occurrence is replaced)

A SURVIVED line is a finding: either add a test that fails without the behaviour, or delete the code if the mutation is equivalent (a guard that
something else already covers). The file is restored after every mutation and at exit, even on error. Bytecode caching is disabled for the test run (a stale .pyc made equal-length mutations look like survivors). Exit 0 = no survivors, 1 = survivors, 2 = bad input.
Why a script and not sed: multi-line edits, backslashes and quotes survive; a pattern that no longer matches is reported as MISSING instead of silently
passing (a mutation that did not apply looks exactly like a survivor).
"""
import argparse, json, os, signal, subprocess, sys

ap = argparse.ArgumentParser()
ap.add_argument("--dir", required=True); ap.add_argument("--file", required=True); ap.add_argument("--cmd", required=True); ap.add_argument("--muts", required=True)
ap.add_argument("--timeout", type=int, default=300)
a = ap.parse_args()
# Python reuses a compiled .pyc when the source's mtime SECOND and size match: two mutations of equal length would then run the PREVIOUS mutation's code and report a
# false survivor (found by this script's own self-test). Never write bytecode while mutating.
ENV = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
BOX = os.path.expanduser('~/.claude/skills/feature-manager/scripts/boxed.sh')   # tests and mutants run in their own PID namespace
path = os.path.join(a.dir, a.file)
with open(path) as fh:
    orig = fh.read()
with open(a.muts) as fh:
    muts = json.load(fh)
survivors = missing = applied = 0
try:
    for old, new in muts:
        if old not in orig:
            print("MISSING  ", repr(old[:80])); missing += 1; continue
        with open(path, "w") as fh:
            fh.write(orig.replace(old, new, 1))
        applied += 1
        # Own process group, and on a timeout kill the WHOLE group: subprocess.run(timeout=) kills only the shell, and a mutant that loops forever left its test runner and
        # the child it spawned running for hours (2026-11-02: five stuck runners, one at 2.2 GB, pushed the machine into swap and slowed every build).
        p = subprocess.Popen([BOX, "sh", "-c", a.cmd], cwd=a.dir, stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=ENV, start_new_session=True)
        try:
            p.communicate(timeout=a.timeout)
            ok = p.returncode == 0
        except subprocess.TimeoutExpired:
            try:
                os.killpg(p.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            p.communicate()
            ok = False           # a hang is a failure: the tests noticed
        if ok:
            survivors += 1; print("SURVIVED ", repr(old[:80]))
        else:
            print("caught   ", repr(old[:80]))
finally:
    with open(path, "w") as fh:
        fh.write(orig)
print(f"mutations applied={applied} survivors={survivors} missing={missing}")
sys.exit(2 if missing and not applied else (1 if survivors else 0))
