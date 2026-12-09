#!/usr/bin/env python3
"""State, timing and the friction log of /build-loop.  Writes ONLY under $BUILD_LOOP_DIR (default ~/.local/state/build-loop); never touches the pipeline.

  loop_state.py tick <fragment> [--project <label>]      read the task's phase (task_status.py), keep per-phase timestamps, print one JSON line
  loop_state.py set <fragment> <key> <value>             remember a note for the loop (scratch record path, worktree, repairs count ...)
  loop_state.py friction <fragment> --class <c> --minutes <n> --detail "<what>" [--prevented "<what would have stopped it>"]
  loop_state.py retro <fragment>                         at a terminal phase: phase times, repairs, friction, and the five retro questions with the evidence filled in
  loop_state.py report [--since YYYY-MM-DD]              across all tasks: median phase times, repairs, the false-alarm and NOT READY rates, top causes
  loop_state.py glance                                   one line per task: phase, time there, repairs, the last thing that went wrong in plain words, what to do next

A task is keyed by the id fragment you pass. Everything is plain JSON, one file per task (<slug>.state.json) plus friction.jsonl (append only).
"""
import json, os, re, statistics, sys, time
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

CLASSES = ['automated-hold-overlap', 'automated-hold-other', 'verifier-false-alarm', 'test-gap', 'record-error', 'base-moved', 'review-reject', 'apply-block',
           'check-not-ready', 'merge-failed', 'stale-lock', 'host-slow', 'owner-wait', 'tooling', 'other']
TERMINAL = {'merged', 'verdict-discard', 'done-nobranch'}
# history stage -> the phase it starts, used once to backfill the time a task spent before the loop started watching it
BACKFILL = {'approved': 'approved', 'applied': 'applied'}


def base_dir(env=None):
    env = os.environ if env is None else env
    return env.get('BUILD_LOOP_DIR') or os.path.join(env.get('HOME') or os.path.expanduser('~'), '.local', 'state', 'build-loop')


def slug(fragment):
    return re.sub(r'[^a-z0-9]+', '-', fragment.lower()).strip('-')[:80] or 'task'


def now_iso(now=None):
    return datetime.fromtimestamp(time.time() if now is None else now, timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')


def parse(ts):
    try:
        return datetime.fromisoformat(str(ts).replace('Z', '+00:00')).timestamp()
    except (ValueError, TypeError):
        return None


def state_path(fragment, env=None):
    return os.path.join(base_dir(env), slug(fragment) + '.state.json')


def load(fragment, env=None):
    try:
        with open(state_path(fragment, env)) as f:
            data = json.load(f)
        if isinstance(data, dict) and isinstance(data.get('phases'), list):
            return data
    except (OSError, ValueError):
        pass
    return {'fragment': fragment, 'startedAt': None, 'ticks': 0, 'phases': [], 'notes': {}, 'repairs': 0}


def save(state, fragment, env=None):
    path = state_path(fragment, env)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = f'{path}.{os.getpid()}.tmp'
    with open(tmp, 'w') as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


def durations(phases, now=None):
    """[(phase, seconds)] in order; the last phase runs to `now` unless the task is terminal."""
    now = time.time() if now is None else now
    out = []
    for i, p in enumerate(phases):
        a = parse(p['at'])
        b = parse(phases[i + 1]['at']) if i + 1 < len(phases) else (None if p['phase'] in TERMINAL else now)
        if a is not None:
            out.append((p['phase'], max(0, int((b if b is not None else a) - a))))
    return out


def iso_utc(at):
    """The record's time as '...Z' (the pipeline writes some with a Z, some without, some with microseconds), or None when it is not a time."""
    t = parse(str(at).replace('Z', '') + '+00:00') if at and not re.search(r'[+-]\d\d:\d\d$', str(at)) else parse(at)
    return None if t is None else now_iso(t)


def backfill(history):
    """Phases the task went through before the first tick, from the record's own history (approved, applied, branch-verdict). An entry without a usable time is skipped."""
    out = []
    for stage, at, detail in history or []:
        when = iso_utc(at)
        if when is None:
            continue
        if stage in BACKFILL:
            out.append({'phase': BACKFILL[stage], 'at': when, 'from': 'record history'})
        elif stage == 'branch-verdict':
            m = re.search(r'branch verdict:\s*([a-z-]+)', detail or '')
            if m:
                out.append({'phase': 'verdict-' + m.group(1), 'at': when, 'from': 'record history'})
    return out


def cmd_tick(fragment, label=None, env=None, now=None, compute=None):
    if compute is None:
        import task_status
        compute = task_status.compute
    phase, info = compute(fragment, label)
    state = load(fragment, env)
    t = now_iso(now)
    changed = False
    if state['startedAt'] is None:
        state['startedAt'] = t
        if info and info.get('history'):
            state['phases'] = [p for p in backfill(info['history']) if parse(p['at']) is not None]
            state['phases'].sort(key=lambda p: parse(p['at']))
    last = state['phases'][-1]['phase'] if state['phases'] else None
    if phase != last:
        state['phases'].append({'phase': phase, 'at': t})
        changed = True
    state['ticks'] += 1
    if info:
        state['taskId'] = info.get('id'); state['branch'] = info.get('branch'); state['project'] = info.get('project')
    state['lastTickAt'] = t
    save(state, fragment, env)
    cur = durations(state['phases'], now)[-1] if state['phases'] else (phase, 0)
    return {'phase': phase, 'changed': changed, 'previous': last, 'minutesInPhase': round(cur[1] / 60, 1), 'ticks': state['ticks'], 'repairs': state['repairs'], 'notes': state['notes'], 'terminal': phase in TERMINAL}


def cmd_set(fragment, key, value, env=None):
    state = load(fragment, env)
    if key == 'repairs':
        state['repairs'] = int(value)
    else:
        state['notes'][key] = value
    save(state, fragment, env)
    return {'ok': True, key: state['repairs'] if key == 'repairs' else value}


def friction_path(env=None):
    return os.path.join(base_dir(env), 'friction.jsonl')


def cmd_friction(fragment, cls, minutes, detail, prevented='', env=None, now=None):
    if cls not in CLASSES:
        raise ValueError(f'unknown class {cls!r}; use one of {", ".join(CLASSES)}')
    if not str(detail).strip():
        raise ValueError('--detail is required: say what happened')
    if cls == 'other' and not str(prevented).strip():
        raise ValueError("class 'other' needs --prevented, so it can become a real class")
    row = {'at': now_iso(now), 'task': slug(fragment), 'class': cls, 'minutes': float(minutes), 'detail': str(detail)[:400], 'prevented': str(prevented)[:300]}
    os.makedirs(base_dir(env), exist_ok=True)
    with open(friction_path(env), 'a') as f:
        f.write(json.dumps(row) + '\n')
    return row


def read_friction(env=None):
    out = []
    try:
        with open(friction_path(env)) as f:
            for line in f:
                try:
                    r = json.loads(line)
                except ValueError:
                    continue
                if isinstance(r, dict) and r.get('class') in CLASSES:
                    out.append(r)
    except OSError:
        pass
    return out


def fmt_min(sec):
    return f'{sec / 60:.1f} min'


def cmd_retro(fragment, env=None, now=None):
    state = load(fragment, env)
    ds = durations(state['phases'], now)
    mine = [r for r in read_friction(env) if r['task'] == slug(fragment)]
    total = sum(s for _, s in ds)
    lines = [f'RETRO {fragment}  (task {state.get("taskId", "?")})', f'cycle time {fmt_min(total)} over {state["ticks"]} ticks, {state["repairs"]} repair(s)', '']
    lines.append('1. Where did the time go?')
    for p, s in ds:
        lines.append(f'   {p:<22} {fmt_min(s):>10}  {"#" * min(40, int(40 * s / total)) if total else ""}')
    lines.append('2. What was repaired, and why?')
    lines += [f'   [{r["class"]}] {r["minutes"]:g} min: {r["detail"]}' for r in mine if r['class'] in ('check-not-ready', 'verifier-false-alarm', 'record-error', 'test-gap', 'base-moved', 'review-reject', 'apply-block')] or ['   (no repair logged)']
    lines.append('3. Which check caught each defect, and could an earlier one have? (answer from the entries above)')
    lines.append('4. Which step was manual and could be scripted? Entries that say so:')
    lines += [f'   [{r["class"]}] prevented by: {r["prevented"]}' for r in mine if r['prevented']] or ['   (none logged)']
    lines.append('5. What did automation get wrong?')
    lines += [f'   [{r["class"]}] {r["detail"]}' for r in mine if r['class'] in ('automated-hold-overlap', 'automated-hold-other', 'verifier-false-alarm')] or ['   (nothing logged)']
    text = '\n'.join(lines)
    row = {'at': now_iso(now), 'kind': 'retro', 'task': slug(fragment), 'cycleSeconds': total, 'repairs': state['repairs'], 'frictionMinutes': sum(r['minutes'] for r in mine)}
    os.makedirs(base_dir(env), exist_ok=True)
    with open(os.path.join(base_dir(env), 'retros.jsonl'), 'a') as f:
        f.write(json.dumps(row) + '\n')
    return text


def all_states(env=None):
    out = []
    try:
        names = sorted(os.listdir(base_dir(env)))
    except OSError:
        return out
    for n in names:
        if n.endswith('.state.json'):
            try:
                with open(os.path.join(base_dir(env), n)) as f:
                    d = json.load(f)
                if isinstance(d, dict) and isinstance(d.get('phases'), list):
                    out.append(d)
            except (OSError, ValueError):
                pass
    return out


def cmd_report(env=None, since=None, now=None):
    states = [s for s in all_states(env) if not since or (s.get('startedAt') or '')[:10] >= since]
    fr = [r for r in read_friction(env) if not since or r['at'][:10] >= since]
    lines = [f'BUILD-LOOP REPORT  tasks={len(states)}  friction entries={len(fr)}' + (f'  since {since}' if since else '')]
    per_phase = {}
    for s in states:
        for p, sec in durations(s['phases'], now):
            per_phase.setdefault(p, []).append(sec)
    lines.append('Median time per phase (minutes, n):')
    for p, v in sorted(per_phase.items(), key=lambda kv: -statistics.median(kv[1])):
        lines.append(f'   {p:<22} {statistics.median(v) / 60:>7.1f}  n={len(v)}')
    done = [s for s in states if s['phases'] and s['phases'][-1]['phase'] in TERMINAL]
    if done:
        cyc = [sum(sec for _, sec in durations(s['phases'], now)) for s in done]
        lines.append(f'Finished tasks: {len(done)}; median cycle {statistics.median(cyc) / 60:.1f} min; repairs per task {sum(s["repairs"] for s in done) / len(done):.2f}')
    holds = sum(1 for s in states for p in s['phases'] if p['phase'] == 'verdict-hold')
    fa = sum(1 for r in fr if r['class'] in ('automated-hold-overlap', 'automated-hold-other', 'verifier-false-alarm'))
    nr = sum(1 for r in fr if r['class'] == 'check-not-ready')
    lines.append(f'Tasks that hit an automated hold: {holds}; logged false alarms: {fa}; NOT READY checks: {nr}')
    by = {}
    for r in fr:
        e = by.setdefault(r['class'], [0, 0.0, set()])
        e[0] += 1; e[1] += r['minutes']; e[2].add(r['task'])
    lines.append('Top causes (entries, minutes lost, tasks):')
    for c, (n, m, tasks) in sorted(by.items(), key=lambda kv: -kv[1][1]):
        flag = '   <- seen in 2+ tasks: propose a mechanism fix' if len(tasks) >= 2 else ''
        lines.append(f'   {c:<24} {n:>3}  {m:>6.0f} min  {len(tasks)} task(s){flag}')
    return '\n'.join(lines)


NEXT = {'queued': 'wait for a lane', 'approved': 'wait for the apply loop', 'in-review': 'wait for the review', 'applied': 'wait for the verifier verdict', 'verdict-merge': 'run /check-merge-ready-task, then merge',
        'verdict-hold': 'run /check-merge-ready-task', 'verdict-needs-work': 'repair (re-apply or repair task)', 'blocked': 'repair the block', 'clarification': 'read the question', 'verdict-discard': 'ask the owner',
        'branch-gone': 'ask the owner', 'merged': 'done', 'done-nobranch': 'done', 'not-found': 'place the record, or look for the merge commit'}


def cmd_glance(env=None, now=None):
    """One line per task: what phase, how long, how many repairs, the last friction entry in plain words, and the next step."""
    states = all_states(env)
    if not states:
        return 'no tasks in ' + base_dir(env)
    fr = read_friction(env)
    rows = []
    for s in states:
        ph = s['phases'][-1]['phase'] if s['phases'] else '?'
        ds = durations(s['phases'], now)
        mins = (ds[-1][1] if ds else 0) / 60
        key = slug(s.get('fragment') or '')
        mine = [r for r in fr if r['task'] == key]
        last = mine[-1] if mine else None
        problem = f'[{last["class"]}] {last["detail"][:70]}' if last else '-'
        rows.append((s.get('fragment') or '?', ph, f'{mins:.0f} min', str(s.get('repairs', 0)), problem, NEXT.get(ph, 'look at it')))
    head = ('TASK', 'PHASE', 'IN PHASE', 'REPAIRS', 'LAST PROBLEM', 'NEXT')
    widths = [max(len(str(r[i])) for r in rows + [head]) for i in range(6)]
    widths[0] = min(widths[0], 34); widths[4] = min(widths[4], 80)
    fmt = lambda r: '  '.join(str(r[i])[:widths[i]].ljust(widths[i]) for i in range(6))  # noqa: E731
    return '\n'.join([fmt(head)] + [fmt(r) for r in rows])


def main(argv=None):
    a = sys.argv[1:] if argv is None else argv
    if not a:
        print(__doc__); return 2
    cmd = a[0]
    opt = lambda name, default=None: a[a.index(name) + 1] if name in a else default  # noqa: E731
    try:
        if cmd == 'tick':
            print(json.dumps(cmd_tick(a[1], opt('--project'))))
        elif cmd == 'set':
            print(json.dumps(cmd_set(a[1], a[2], a[3])))
        elif cmd == 'friction':
            print(json.dumps(cmd_friction(a[1], opt('--class'), opt('--minutes', 0), opt('--detail', ''), opt('--prevented', ''))))
        elif cmd == 'retro':
            print(cmd_retro(a[1]))
        elif cmd == 'report':
            print(cmd_report(since=opt('--since')))
        elif cmd == 'glance':
            print(cmd_glance())
        else:
            print(__doc__); return 2
    except (ValueError, IndexError) as e:
        print(f'ERROR: {e}'); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
