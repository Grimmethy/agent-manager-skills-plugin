"""Tests for skills/post-op/scripts/hand_built_flag.py. Every fixture lives under tempfile.mkdtemp()."""
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'skills', 'post-op', 'scripts', 'hand_built_flag.py')
HAND = 'superseded: hand carry by a person'
UNRELATED = '{"task": "unrelated-999", "event": "ok"}'


def item(task_id, superseded=None):
    mark = f' {superseded}' if superseded else ''
    return f'- [x] FF-{task_id} build the thing <!-- task: {task_id}{mark} -->'


class HandBuiltFlagTest(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.root, True)
        self.am = os.path.join(self.root, 'agent-manager')
        self.feature = os.path.join(self.root, 'feature')
        os.makedirs(self.am)
        os.makedirs(self.feature)

    def make(self, items, ledger_lines=(UNRELATED,), archive=None):
        with open(os.path.join(self.feature, 'checklist.md'), 'w') as f:
            f.write('\n'.join(items) + '\n')
        if ledger_lines is not None:
            with open(os.path.join(self.am, 'ledger.jsonl'), 'w') as f:
                f.write('\n'.join(ledger_lines) + '\n')
        if archive is None:
            archive = {'unrelated-999.json': '{}'}
        if archive is not False:
            folder = os.path.join(self.am, 'done', '_archived_no_action')
            os.makedirs(folder)
            for name, text in archive.items():
                with open(os.path.join(folder, name), 'w') as f:
                    f.write(text)

    def run_flag(self):
        env = {
            'PATH': os.environ.get('PATH', ''),
            'FEEDER_ENV': os.path.join(self.root, 'no-such.env'),
            'FEEDER_GH_ROOT': self.root,
            'FEEDER_AM_ROOT': self.am,
            'FEEDER_FF_DIR': os.path.join(self.root, 'features'),
        }
        proc = subprocess.run([sys.executable, '-I', SCRIPT, self.feature],
                              capture_output=True, text=True, env=env)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return proc.stdout

    def excluded(self, out):
        return [l for l in out.splitlines() if l.startswith('EXCLUDED')]

    # Protected cases: a pipeline event for a marked item must keep it measured.
    def test_marked_failed_try_in_ledger_stays_pipeline(self):
        self.make([item('task-101', HAND)],
                  ledger_lines=[UNRELATED, '{"task": "task-101", "event": "failed"}'])
        out = self.run_flag()
        self.assertIn('PIPELINE', out)
        self.assertNotIn('HAND-BUILT', out)
        self.assertEqual(self.excluded(out), [])

    def test_marked_failed_try_in_archive_stays_pipeline(self):
        self.make([item('task-102', HAND)],
                  archive={'task-102.json': '{"stage": "failed"}'})
        out = self.run_flag()
        self.assertIn('PIPELINE', out)
        self.assertNotIn('HAND-BUILT', out)
        self.assertEqual(self.excluded(out), [])

    def test_failed_then_hand_carried_stays_measured(self):
        self.make([item('task-301', HAND)],
                  ledger_lines=[UNRELATED, '{"task": "task-301", "event": "failed then carried"}'])
        out = self.run_flag()
        self.assertIn('PIPELINE', out)
        self.assertNotIn('HAND-BUILT', out)
        self.assertEqual(self.excluded(out), [])

    def test_mixed_feature_keeps_pipeline_item_measured(self):
        self.make([item('task-201', HAND), item('task-202', HAND)],
                  ledger_lines=[UNRELATED, '{"task": "task-201", "event": "failed"}'])
        out = self.run_flag()
        self.assertIn('PIPELINE: 1 of 2 items measured', out)
        self.assertEqual(self.excluded(out),
                         ['EXCLUDED task-202 hand-carry: no pipeline event in ledger and done/_archived_no_action'])

    def test_whole_token_match_does_not_protect_longer_id(self):
        self.make([item('task-1', HAND)],
                  ledger_lines=[UNRELATED, '{"task": "task-10", "event": "ok"}'])
        out = self.run_flag()
        self.assertEqual(len(self.excluded(out)), 1)
        self.assertIn('HAND-BUILT: 1 of 1 items', out)

    def test_all_marked_no_pipeline_events_headlines_hand_built(self):
        self.make([item('task-401', HAND), item('task-402', HAND), item('task-403', HAND)])
        out = self.run_flag()
        self.assertIn('HAND-BUILT: 3 of 3 items', out)
        self.assertEqual(len(self.excluded(out)), 3)

    def test_replan_superseded_is_not_excluded(self):
        self.make([item('task-501', 'superseded: replan into task-502')])
        out = self.run_flag()
        self.assertEqual(self.excluded(out), [])
        self.assertNotIn('HAND-BUILT', out)
        self.assertIn('PIPELINE', out)

    def test_unreadable_archive_is_unknown_not_excluded(self):
        self.make([item('task-601', HAND), item('task-602', HAND)], archive=False)
        out = self.run_flag()
        self.assertIn('UNKNOWN', out)
        self.assertEqual(self.excluded(out), [])

    def test_empty_read_is_unknown_not_hand(self):
        self.make([item('task-701', HAND), item('task-702', HAND), item('task-703', HAND)],
                  ledger_lines=[])
        out = self.run_flag()
        self.assertIn('UNKNOWN', out)
        self.assertEqual(self.excluded(out), [])
        self.assertFalse(re.search(r'HAND-BUILT: \d', out))


if __name__ == '__main__':
    unittest.main()
