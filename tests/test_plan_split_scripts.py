"""Runs the plan-split-patterns scripts (probe, analyze, tables) on a tiny fake Agent Manager checkout.

Standard library only: python3 -m unittest discover -s tests
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / 'skills' / 'plan-split-patterns' / 'scripts'


def record(rid, **more):
    base = {'id': rid, 'source': 'manual', 'createdAt': '2026-12-01T00:00:00Z', 'title': 'change src/a.js',
            'planResponse': '1. edit src/a.js\nCRITERIA:\n- works', 'promptContext': {'rawText': 'change src/a.js'}}
    base.update(more)
    return base


class PlanSplitScripts(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.am, self.out = root / 'am', root / 'out'
        done = self.am / 'queue' / 'done'
        done.mkdir(parents=True)
        self.out.mkdir()
        subprocess.run(['git', 'init', '-q', str(self.am)], check=True)
        (done / 'hub.json').write_text(json.dumps(record('hub', subTasks=[{'id': 'x'}, {'id': 'y'}],
                                                          implementResponse='Preliminary size check: two pieces')))
        (done / 'one.json').write_text(json.dumps(record('one', implementResponse='done', rawDiff='diff')))
        (done / 'broken.json').write_text('{not json')

    def run_script(self, name):
        env = dict(os.environ, AGENT_MANAGER_CORE_REPO_ROOT=str(self.am), SPLIT_OUT=str(self.out), SPLIT_CUT='2026-11-01')
        # A different working folder: the scripts must not depend on where they are started.
        return subprocess.run([sys.executable, str(SCRIPTS / name)], env=env, cwd=str(self.out), capture_output=True,
                              text=True, check=True, timeout=120).stdout

    def test_the_three_scripts_run_and_count_an_unreadable_record(self):
        self.assertIn('records 2 unreadable 1', self.run_script('probe.py'))
        self.run_script('analyze.py')
        rows = {r['id']: r for r in json.loads((self.out / 'rows.json').read_text())}
        self.assertEqual((rows['hub']['kind'], rows['hub']['hub'], rows['hub']['folder']), ('preliminary', True, 'done'))
        self.assertIsNone(rows['one']['kind'])
        self.run_script('tables.py')
        tables = (self.out / 'tables.txt').read_text()
        self.assertIn('preliminary 1 1 1 1', tables)


if __name__ == '__main__':
    unittest.main()
