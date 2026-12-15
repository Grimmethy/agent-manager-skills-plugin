"""Files a friction task with the real Agent Manager queue tool into a temp pipeline and reads the record back.

Needs an Agent Manager checkout (AM_REPO in the skills config); skipped without one. Never premium, so no call to a dashboard.
Standard library only: python3 -m unittest tests/test_file_friction.py
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
from skill_config import value  # noqa: E402

AM = Path(value('AM_REPO', missing='{AM_REPO}'))
FILERS = [ROOT / 'skills' / name / 'scripts' / 'file_friction.py' for name in ('friction-report', 'feature-manager')]


@unittest.skipUnless((AM / 'src' / 'queue-adhoc-task.js').is_file(), 'no Agent Manager checkout on this machine')
class FileFriction(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        am, self.pipeline, work = self.tmp / 'am', self.tmp / 'proj', self.tmp / 'work'
        for folder in (am, self.pipeline, work / 'friction', self.tmp / 'home'):
            folder.mkdir(parents=True)
        (am / 'src').symlink_to(AM / 'src')
        (am / 'projects.json').write_text(json.dumps([{'label': 'proj', 'repoRoot': str(self.pipeline), 'pipelineDir': str(self.pipeline)}]))
        (self.pipeline / 'task-domains.json').write_text((AM / 'task-domains.json').read_text())
        config = self.tmp / 'config.toml'
        config.write_text(f'[placeholders]\nAM_REPO = "{am}"\nWORK = "{work}"\nREPOS = "{self.tmp}"\n')
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_MANAGER_')}
        self.env.update(SKILLS_CONFIG=str(config), HOME=str(self.tmp / 'home'), DEDUPE_GATE_BIN=str(self.tmp / 'no-gate'),
                        AGENT_MANAGER_DISPATCH_ENQUEUE='off')

    def file(self, filer, **extra):
        entry = dict(repo='proj', title=f'a friction {filer.parent.parent.name} {len(extra)}', premium=False, why='test', keys=['zz one', 'zz two'],
                     text='SAW x WANTED y', **extra)
        tasks = self.tmp / 'tasks.json'
        tasks.write_text(json.dumps([entry]))
        run = subprocess.run([sys.executable, str(filer), str(tasks)], env=self.env, capture_output=True, text=True, timeout=200)
        self.assertEqual(run.returncode, 0, run.stderr)
        records = [json.loads(p.read_text()) for p in (self.pipeline / 'queue').glob('*/*.json')]
        matching = [r for r in records if r['title'] == entry['title']]
        self.assertEqual(len(matching), 1, run.stdout + run.stderr)
        return matching[0], run.stdout

    def test_blocks_and_severity_reach_the_record(self):
        for filer in FILERS:
            with self.subTest(filer=filer.parent.parent.name):
                rec, said = self.file(filer, blocks=['task-held-1', 'some-feature'], severity='red')
                self.assertEqual((rec.get('kind'), rec.get('blocks'), rec.get('severity')), ('friction', ['task-held-1', 'some-feature'], 'red'))
                self.assertIn('blocks: task-held-1,some-feature', said)

    def test_a_filing_that_names_nothing_is_still_kind_friction(self):
        rec, said = self.file(FILERS[0])
        self.assertEqual(rec.get('kind'), 'friction')
        self.assertNotIn('blocks', rec)
        self.assertNotIn('severity', rec)
        self.assertIn('blocks: nothing', said)


if __name__ == '__main__':
    unittest.main()
