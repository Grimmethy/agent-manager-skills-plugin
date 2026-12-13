#!/bin/sh
# Run a test or mutant command where it can only signal its own processes: a new PID namespace with its own /proc.
# Why: 2026-12-13 a mutant removed a 'pid <= 1' guard, a test called the kill helper with 1, and kill(-1) ended the whole login
# session twice. Inside the box kill(-1) reaches only the box, and --kill-child stops any leftover child when the command ends.
# Never falls back to an unboxed run: if the box cannot be made, the command does not run (exit 99).
# Usage: boxed.sh <command> [args...]
BOX="unshare --user --map-current-user --pid --fork --mount-proc --kill-child"
$BOX true 2>/dev/null || { echo "boxed.sh: cannot create a PID namespace on this machine; NOT running the command" >&2; exit 99; }
# setsid: a new session, so a signal to "my process group" (pid 0) stays in the box too.
exec $BOX setsid --wait "$@"
