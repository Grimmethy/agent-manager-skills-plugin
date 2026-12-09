"""Tests of loop_state.py (the /build-loop state, timing and friction log). Run: python3 -m unittest test_loop_state  (from this directory).
Everything lives in a temp BUILD_LOOP_DIR; the pipeline is never read (task_status.compute is injected)."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import loop_state as ls  # noqa: E402

T0 = 1_800_000_000
MIN = 60


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='loop-state-')
        self.env = {'BUILD_LOOP_DIR': self.dir, 'HOME': self.dir}

    def compute(self, phase, history=None, **info):
        base = {'id': 'adhoc-x-1', 'project': 'proj', 'branch': 'agent/x', 'history': history or []}
        base.update(info)
        return lambda fragment, label=None: (phase, None if phase == 'not-found' else base)

    def tick(self, phase, at, fragment='x', **kw):
        return ls.cmd_tick(fragment, env=self.env, now=T0 + at * MIN, compute=self.compute(phase, **kw))


class Paths(Base):
    def test_slug_and_paths(self):
        self.assertEqual(ls.slug('Shared-Kernel/../x'), 'shared-kernel-x')
        self.assertEqual(ls.slug('///'), 'task')
        self.assertEqual(len(ls.slug('a' * 200)), 80)
        self.assertEqual(ls.state_path('Abc', self.env), os.path.join(self.dir, 'abc.state.json'))
        self.assertEqual(ls.base_dir({'HOME': '/h'}), '/h/.local/state/build-loop')
        self.assertEqual(ls.base_dir({'HOME': '/h', 'BUILD_LOOP_DIR': '/b'}), '/b')
        self.assertEqual(ls.friction_path(self.env), os.path.join(self.dir, 'friction.jsonl'))


class Tick(Base):
    def test_first_tick_records_the_phase_and_later_ticks_only_count(self):
        a = self.tick('queued', 0)
        self.assertEqual((a['phase'], a['changed'], a['previous'], a['ticks'], a['terminal']), ('queued', True, None, 1, False))
        b = self.tick('queued', 1)
        self.assertEqual((b['changed'], b['ticks'], b['minutesInPhase']), (False, 2, 1.0))
        c = self.tick('in-review', 5)
        self.assertEqual((c['changed'], c['previous'], c['minutesInPhase']), (True, 'queued', 0.0))
        phases = ls.load('x', self.env)['phases']
        self.assertEqual([p['phase'] for p in phases], ['queued', 'in-review'])

    def test_minutes_in_phase_counts_from_the_phase_change(self):
        self.tick('queued', 0)
        self.tick('approved', 10)
        d = self.tick('approved', 17)
        self.assertEqual(d['minutesInPhase'], 7.0)

    def test_a_terminal_phase_stops_the_clock_and_is_flagged(self):
        self.tick('applied', 0)
        t = self.tick('merged', 30)
        self.assertTrue(t['terminal'])
        ds = ls.durations(ls.load('x', self.env)['phases'], T0 + 999 * MIN)
        self.assertEqual(ds, [('applied', 30 * MIN), ('merged', 0)])

    def test_the_first_tick_backfills_phases_from_the_records_own_history(self):
        hist = [('review-started', '2026-11-04T07:00:00', ''), ('approved', '2026-11-04T07:43:12.684Z', 'votes'), ('applied', '2026-11-04T08:13:30', 'agent/x'),
                ('branch-verdict', '2026-11-04T08:17:47.055546Z', 'branch verdict: hold (worker) -- Automated check')]
        self.tick('verdict-hold', 0, history=hist)
        phases = ls.load('x', self.env)['phases']
        self.assertEqual([p['phase'] for p in phases], ['approved', 'applied', 'verdict-hold'])
        self.assertTrue(all(p.get('from') == 'record history' for p in phases))
        # the current phase equals the last backfilled one, so no duplicate is appended
        self.assertEqual(len(phases), 3)

    def test_backfill_skips_junk(self):
        got = ls.backfill([('approved', 'not a time', ''), ('applied', '2026-11-04T08:00:00', 'agent/x'), ('branch-verdict', '2026-11-04T08:00:00', 'no verdict word'), ('approved', '', ''), ('applied', '2026-11-04T08:00:01.5+00:00', 'z')])
        self.assertEqual(got, [{'phase': 'applied', 'at': '2026-11-04T08:00:00Z', 'from': 'record history'}, {'phase': 'applied', 'at': '2026-11-04T08:00:01Z', 'from': 'record history'}])
        self.assertEqual(ls.backfill(None), [])
        self.assertEqual(ls.iso_utc('2026-11-04T07:43:12.684Z'), '2026-11-04T07:43:12Z')
        self.assertEqual(ls.iso_utc('2026-11-04T07:43:12'), '2026-11-04T07:43:12Z')

    def test_not_found_is_a_phase_too_and_notes_survive(self):
        t = ls.cmd_tick('zzz', env=self.env, now=T0, compute=self.compute('not-found'))
        self.assertEqual(t['phase'], 'not-found')
        ls.cmd_set('zzz', 'worktree', '/w', self.env)
        self.assertEqual(self.tick('not-found', 1, fragment='zzz')['notes'], {'worktree': '/w'})

    def test_every_terminal_phase_stops_the_clock(self):
        for i, phase in enumerate(['merged', 'verdict-discard', 'done-nobranch']):
            frag = f'term{i}'
            self.tick('applied', 0, fragment=frag)
            t = self.tick(phase, 10, fragment=frag)
            self.assertTrue(t['terminal'], phase)
            self.assertEqual(ls.durations(ls.load(frag, self.env)['phases'], T0 + 500 * MIN)[-1], (phase, 0))
        self.assertFalse(self.tick('verdict-hold', 0, fragment='open')['terminal'])

    def test_a_later_tick_keeps_the_start_time_and_does_not_backfill_again(self):
        hist = [('approved', '2026-11-04T07:00:00', ''), ('applied', '2026-11-04T07:30:00', 'agent/x')]
        self.tick('applied', 0, history=hist)
        first = ls.load('x', self.env)
        self.tick('applied', 9, history=hist)
        second = ls.load('x', self.env)
        self.assertEqual(second['startedAt'], first['startedAt'])
        self.assertEqual(second['phases'], first['phases'])
        self.assertEqual(second['ticks'], 2)

    def test_backfilled_phases_are_put_in_time_order(self):
        hist = [('applied', '2026-11-04T08:00:00', 'agent/x'), ('approved', '2026-11-04T07:00:00', '')]
        self.tick('applied', 0, history=hist)
        self.assertEqual([p['phase'] for p in ls.load('x', self.env)['phases']], ['approved', 'applied'])

    def test_durations_never_go_negative_and_skip_a_phase_with_no_usable_time(self):
        phases = [{'phase': 'a', 'at': '2026-11-04T09:00:00Z'}, {'phase': 'b', 'at': '2026-11-04T08:00:00Z'}, {'phase': 'c', 'at': 'junk'}, {'phase': 'd', 'at': '2026-11-04T10:00:00Z'}]
        got = ls.durations(phases, ls.parse('2026-11-04T11:00:00Z'))
        self.assertEqual([p for p, _ in got], ['a', 'b', 'd'])
        self.assertEqual(got[0][1], 0)
        self.assertTrue(all(s >= 0 for _, s in got))

    def test_a_torn_state_file_starts_over(self):
        with open(ls.state_path('x', self.env), 'w') as f:
            f.write('{not json')
        self.assertEqual(self.tick('queued', 0)['ticks'], 1)
        with open(ls.state_path('x', self.env), 'w') as f:
            json.dump({'phases': 'wrong'}, f)
        self.assertEqual(self.tick('queued', 0)['ticks'], 1)

    def test_state_remembers_the_task_identity(self):
        self.tick('queued', 0, id='adhoc-real-9', branch='agent/real', project='p2')
        s = ls.load('x', self.env)
        self.assertEqual((s['taskId'], s['branch'], s['project']), ('adhoc-real-9', 'agent/real', 'p2'))
        self.assertFalse([n for n in os.listdir(self.dir) if n.endswith('.tmp')])


class SetAndFriction(Base):
    def test_set_stores_notes_and_the_repair_count_as_a_number(self):
        self.assertEqual(ls.cmd_set('x', 'repairs', '2', self.env), {'ok': True, 'repairs': 2})
        self.assertEqual(ls.cmd_set('x', 'scratch', '/s/rec.json', self.env)['scratch'], '/s/rec.json')
        s = ls.load('x', self.env)
        self.assertEqual((s['repairs'], s['notes']), (2, {'scratch': '/s/rec.json'}))
        with self.assertRaises(ValueError):
            ls.cmd_set('x', 'repairs', 'many', self.env)

    def test_friction_is_validated_and_appended(self):
        row = ls.cmd_friction('Task-A', 'test-gap', '7.5', 'five mutants survived', 'run the mutants before the review', self.env, now=T0)
        self.assertEqual((row['task'], row['class'], row['minutes']), ('task-a', 'test-gap', 7.5))
        ls.cmd_friction('task-a', 'host-slow', 3, 'suite took 4 min', env=self.env, now=T0)
        rows = ls.read_friction(self.env)
        self.assertEqual([r['class'] for r in rows], ['test-gap', 'host-slow'])
        with self.assertRaises(ValueError):
            ls.cmd_friction('x', 'made-up', 1, 'd', env=self.env)
        with self.assertRaises(ValueError):
            ls.cmd_friction('x', 'test-gap', 1, '   ', env=self.env)
        with self.assertRaises(ValueError):
            ls.cmd_friction('x', 'other', 1, 'something', '', self.env)
        self.assertEqual(ls.cmd_friction('x', 'other', 1, 'something', 'a new class', self.env, now=T0)['class'], 'other')

    def test_long_text_is_cut(self):
        row = ls.cmd_friction('x', 'tooling', 1, 'd' * 900, 'p' * 900, self.env, now=T0)
        self.assertEqual((len(row['detail']), len(row['prevented'])), (400, 300))

    def test_reading_skips_torn_lines_and_unknown_classes(self):
        ls.cmd_friction('x', 'test-gap', 1, 'ok', env=self.env, now=T0)
        with open(ls.friction_path(self.env), 'a') as f:
            f.write('{torn\n' + json.dumps({'class': 'not-a-class', 'task': 'x'}) + '\n' + json.dumps([1]) + '\n')
        self.assertEqual(len(ls.read_friction(self.env)), 1)
        self.assertEqual(ls.read_friction({'BUILD_LOOP_DIR': os.path.join(self.dir, 'none')}), [])


class RetroAndReport(Base):
    def seed(self):
        self.tick('queued', 0, fragment='alpha')
        self.tick('in-review', 10, fragment='alpha')
        self.tick('verdict-hold', 20, fragment='alpha')
        self.tick('merged', 50, fragment='alpha')
        ls.cmd_set('alpha', 'repairs', '1', self.env)
        ls.cmd_friction('alpha', 'automated-hold-overlap', 12, 'hold: overlaps the old branch', 'ignore overlap with a redundant branch', self.env, now=T0)
        ls.cmd_friction('alpha', 'check-not-ready', 20, 'two mutants survived', '', self.env, now=T0)
        self.tick('queued', 0, fragment='beta')
        self.tick('verdict-hold', 5, fragment='beta')
        self.tick('merged', 25, fragment='beta')
        ls.cmd_friction('beta', 'automated-hold-overlap', 30, 'hold again', 'same', self.env, now=T0)
        self.tick('queued', 0, fragment='gamma')
        self.tick('verdict-hold', 2, fragment='gamma')
        ls.cmd_friction('gamma', 'host-slow', 1, 'slow', env=self.env, now=T0)

    def test_retro_shows_phase_times_repairs_and_the_evidence_for_each_question(self):
        self.seed()
        text = ls.cmd_retro('alpha', self.env, now=T0 + 99 * MIN)
        self.assertIn('cycle time 50.0 min over 4 ticks, 1 repair(s)', text)
        self.assertRegex(text, r'queued\s+10\.0 min')
        self.assertRegex(text, r'verdict-hold\s+30\.0 min')
        self.assertIn('[check-not-ready] 20 min: two mutants survived', text)
        self.assertIn('prevented by: ignore overlap with a redundant branch', text)
        self.assertIn('[automated-hold-overlap] hold: overlaps the old branch', text)
        for n in '12345':
            self.assertIn(f'{n}. ', text)
        section5 = text.split('5. What did automation get wrong?')[1]
        self.assertNotIn('check-not-ready', section5)
        self.assertEqual(text.count('prevented by:'), 1)              # the entry with nothing in --prevented prints no line
        with open(os.path.join(self.dir, 'retros.jsonl')) as fh:
            row = json.loads(fh.read().strip().split('\n')[-1])
        self.assertEqual((row['task'], row['repairs'], row['cycleSeconds'], row['frictionMinutes']), ('alpha', 1, 3000, 32))

    def test_retro_of_a_task_with_nothing_logged_says_so(self):
        self.tick('merged', 0, fragment='quiet')
        text = ls.cmd_retro('quiet', self.env, now=T0)
        self.assertIn('(no repair logged)', text)
        self.assertIn('(none logged)', text)
        self.assertIn('(nothing logged)', text)

    def test_report_medians_rates_and_the_class_that_hit_two_tasks(self):
        self.seed()
        r = ls.cmd_report(self.env, now=T0 + 99 * MIN)
        self.assertIn('tasks=3  friction entries=4', r)
        self.assertIn('verdict-hold', r)
        self.assertRegex(r, r'verdict-hold\s+30\.0\s+n=3')            # median of 30, 20 and 97 minutes (gamma is still in it, counted to now)
        self.assertIn('Finished tasks: 2; median cycle 37.5 min; repairs per task 0.50', r)
        self.assertIn('Tasks that hit an automated hold: 3; logged false alarms: 2; NOT READY checks: 1', r)
        self.assertRegex(r, r'automated-hold-overlap\s+2\s+42 min\s+2 task\(s\)\s+<- seen in 2\+ tasks')
        causes = r.split('Top causes')[1]
        self.assertLess(causes.index('automated-hold-overlap'), causes.index('check-not-ready'))           # most minutes first
        self.assertLess(causes.index('check-not-ready'), causes.index('host-slow'))
        self.assertNotRegex(r, r'host-slow.*<- seen')
        self.assertNotRegex(r, r'check-not-ready.*<- seen')

    def test_report_since_filters_and_an_empty_dir_reports_zero(self):
        self.seed()
        self.assertIn('tasks=0  friction entries=0  since 2999-01-01', ls.cmd_report(self.env, since='2999-01-01', now=T0))
        self.assertIn('tasks=0  friction entries=0', ls.cmd_report({'BUILD_LOOP_DIR': os.path.join(self.dir, 'none')}, now=T0))


class Glance(Base):
    def test_one_plain_line_per_task_with_the_last_problem_and_the_next_step(self):
        self.tick('queued', 0, fragment='alpha')
        self.tick('verdict-hold', 10, fragment='alpha')
        ls.cmd_friction('alpha', 'automated-hold-overlap', 4, 'worker hold: overlaps the old branch', env=self.env, now=T0)
        ls.cmd_friction('alpha', 'merge-failed', 2, 'dashboard 503 after the push landed', env=self.env, now=T0 + 1)
        ls.cmd_set('alpha', 'repairs', '2', self.env)
        self.tick('merged', 5, fragment='beta')
        out = ls.cmd_glance(self.env, now=T0 + 40 * MIN).split('\n')
        self.assertEqual(len(out), 3)
        self.assertRegex(out[0], r'TASK\s+PHASE\s+IN PHASE\s+REPAIRS\s+LAST PROBLEM\s+NEXT')
        alpha = next(l for l in out if l.startswith('alpha'))
        self.assertRegex(alpha, r'verdict-hold\s+30 min\s+2\s+\[merge-failed\] dashboard 503 after the push landed\s+run /check-merge-ready-task')
        self.assertNotIn('overlaps the old branch', alpha)                  # only the LAST problem shows
        beta = next(l for l in out if l.startswith('beta'))
        self.assertRegex(beta, r'merged\s+0 min\s+0\s+-\s+done')

    def test_a_task_nobody_logged_shows_a_dash_and_an_unknown_phase_gets_a_generic_hint(self):
        self.tick('weird-phase', 0, fragment='gamma')
        line = ls.cmd_glance(self.env, now=T0).split('\n')[1]
        self.assertRegex(line, r'weird-phase\s+0 min\s+0\s+-\s+look at it')

    def test_no_tasks_says_so_and_the_new_classes_are_accepted(self):
        self.assertIn('no tasks in', ls.cmd_glance({'BUILD_LOOP_DIR': os.path.join(self.dir, 'none')}))
        for c in ('merge-failed', 'stale-lock'):
            self.assertEqual(ls.cmd_friction('x', c, 1, 'd', env=self.env, now=T0)['class'], c)


class Cli(Base):
    def run_cli(self, *args):
        return subprocess.run([sys.executable, os.path.join(HERE, 'loop_state.py'), *args], capture_output=True, text=True, env={**os.environ, 'BUILD_LOOP_DIR': self.dir, 'HOME': self.dir})        # HOME too: even a broken path rule can only write in the temp dir

    def test_usage_errors_and_friction_round_trip_through_the_command_line(self):
        self.assertEqual(self.run_cli().returncode, 2)
        self.assertEqual(self.run_cli('bogus').returncode, 2)
        bad = self.run_cli('friction', 'x', '--class', 'nope', '--minutes', '1', '--detail', 'd')
        self.assertEqual(bad.returncode, 1)
        self.assertIn('ERROR: unknown class', bad.stdout)
        ok = self.run_cli('friction', 'x', '--class', 'host-slow', '--minutes', '2', '--detail', 'slow suite')
        self.assertEqual(ok.returncode, 0)
        self.assertEqual(json.loads(ok.stdout)['class'], 'host-slow')
        self.assertEqual(self.run_cli('set', 'x', 'repairs', '3').returncode, 0)
        self.assertIn('BUILD-LOOP REPORT', self.run_cli('report').stdout)
        self.assertIn('LAST PROBLEM', self.run_cli('glance').stdout)
        self.assertEqual(self.run_cli('set', 'x').returncode, 1)          # missing arguments are reported, not a traceback


if __name__ == '__main__':
    unittest.main()
