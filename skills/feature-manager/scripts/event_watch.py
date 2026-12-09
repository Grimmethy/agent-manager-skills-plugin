#!/usr/bin/env python3
"""event_watch.py -- one wake-up stream for a feature-manager session (run it under a Monitor, re-arm on expiry).

Why (2026-12-03): the session only watched the overseer log, so it missed merges it was waiting on (held filings), parked
friction tasks and needs-work verdicts. This tails, from the end, the queue-events journals of the listed projects
(<pipelineDir>/queue-events/journal.jsonl, written by agent-manager src/queue-events.js: branch_merged, verdict_recorded,
task_stalled, branch_pushed) and the overseer drain log, and prints one line per event worth a look:
  - any journal event whose taskId (or branch) contains an id from the WATCH file (friction tasks, held dependencies, carries),
  - branch_merged of anything (short form), so held filings are never missed,
  - task_stalled / needs-work verdicts for watched ids,
  - overseer pins, refusals, errors and ANSWER-OR-REQUEUE rows.
Settings: WATCH_FILE (default ~/.config/feature-manager/watch-tasks.txt, one id or id prefix per line, # comments),
WATCH_PROJECTS (comma list of pipelineDirs; default: the four feature-manager repos), OVERSEER_LOG.
No model call, no write. Polls file sizes every 5 s (tail -F style)."""
import json, os, sys, time
# Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
# is the repo copy, else the installed ~/.local/bin/skill-config link. A machine without config gets the placeholder text back.
import os as _os, sys as _sys  # noqa: E401,E402
_SC = [_os.path.join(_os.path.dirname(_os.path.realpath(__file__)), '..', '..', '..', 'scripts'),
       _os.path.dirname(_os.path.realpath(_os.path.expanduser('~/.local/bin/skill-config')))]
_sys.path[:0] = [p for p in _SC if _os.path.isfile(_os.path.join(p, 'skill_config.py'))][:1]
from skill_config import value  # noqa: E402

HOME = os.path.expanduser('~')
WATCH_FILE = os.environ.get('WATCH_FILE', os.path.join(HOME, '.config/feature-manager/watch-tasks.txt'))
PROJECTS = [p for p in os.environ.get('WATCH_PROJECTS', ','.join([
    value('AM_REPO', missing='{AM_REPO}'),
    value('REPOS', missing='{REPOS}') + '/agent-manager-pipeline-ops-pipeline',
    value('REPOS', missing='{REPOS}') + '/grillbot-pipeline',
    value('REPOS', missing='{REPOS}') + '/feature-forge-pipeline',
    value('REPOS', missing='{REPOS}') + '/crypto-payments-pipeline',
    value('REPOS', missing='{REPOS}') + '/promethean-fire-pipeline',
])).split(',') if p]
OVERSEER_LOG = os.environ.get('OVERSEER_LOG', os.path.join(HOME, '.local/state/pipeline-ops/overseer-drain.log'))
OVERSEER_KEEP = ('overseer: pin', 'refused', 'Error', 'error', 'ANSWER-OR-REQUEUE')
OVERSEER_DROP = ('adhoc-ff-5-restart-long-running', 'inventory-plugin/HUB0026')


def watched():
    try:
        return [l.strip() for l in open(WATCH_FILE) if l.strip() and not l.lstrip().startswith('#')]
    except OSError:
        return []


def emit(line):
    sys.stdout.write(time.strftime('%H:%MZ ', time.gmtime()) + line + '\n')
    sys.stdout.flush()


class Tail:
    def __init__(self, path):
        self.path = path
        try:
            self.pos = os.path.getsize(path)
        except OSError:
            self.pos = 0

    def new_lines(self):
        try:
            size = os.path.getsize(self.path)
        except OSError:
            return []
        if size < self.pos:  # rotated
            self.pos = 0
        if size == self.pos:
            return []
        with open(self.path, 'rb') as fh:
            fh.seek(self.pos)
            data = fh.read()
        cut = data.rfind(b'\n')
        if cut < 0:
            return []
        self.pos += cut + 1
        return data[:cut].decode('utf-8', 'replace').splitlines()


def journal_line(project, raw, ids):
    try:
        ev = json.loads(raw)
    except ValueError:
        return None
    t = ev.get('type')
    task = str(ev.get('taskId') or '')
    branch = str(ev.get('branch') or '')
    hit = next((i for i in ids if i and (i in task or i in branch)), None)
    label = os.path.basename(project.rstrip('/')).replace('-pipeline', '')
    name = (task or branch)[:90]
    if t == 'branch_merged':
        return f"{'WATCHED ' if hit else ''}MERGED [{label}] {name}"
    if hit and t == 'task_stalled':
        return f"WATCHED STALLED [{label}] {name} ({ev.get('source') or ev.get('stage') or ''})"
    if hit and t == 'verdict_recorded':
        return f"WATCHED VERDICT [{label}] {name}: {ev.get('verdict')}"
    if hit and t == 'branch_pushed':
        return f"WATCHED PUSHED [{label}] {name}"
    return None


def main():
    tails = {p: Tail(os.path.join(p, 'queue-events', 'journal.jsonl')) for p in PROJECTS}
    over = Tail(OVERSEER_LOG)
    emit(f"event watch started: {len(PROJECTS)} journals, {len(watched())} watched ids, overseer log")
    while True:
        ids = watched()
        for p, t in tails.items():
            for raw in t.new_lines():
                line = journal_line(p, raw, ids)
                if line:
                    emit(line)
        for raw in over.new_lines():
            if any(k in raw for k in OVERSEER_KEEP) and not any(d in raw for d in OVERSEER_DROP):
                emit(raw.strip()[:220])
        time.sleep(5)


if __name__ == '__main__':
    main()
