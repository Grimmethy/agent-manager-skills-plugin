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

NEW_MODULE = ('SAW x\n```diff\ndiff --git a/src/a.js b/src/a.js\nnew file mode 100644\n--- /dev/null\n+++ b/src/a.js\n```\n'
              'WANTED y\nP-4: no new failure state: test only')
NEW_MODULE_WITH_P2 = NEW_MODULE + '\nP-2: JavaScript, because the repo is JavaScript'
NEW_TEST_ONLY = ('SAW x\n```diff\ndiff --git a/tests/a.test.js b/tests/a.test.js\nnew file mode 100644\n```\n'
                 'WANTED y\nP-4: no new failure state: test only')
NO_DIFF = 'SAW x WANTED y\nP-4: no new failure state: test only'
UNREADABLE = ('SAW x\n```diff\nnew file mode 100644\n+++ b/src/a.js\n```\nWANTED y')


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

    def run_filer(self, filer, title, text, check=False):
        entry = dict(repo='proj', title=title, premium=False, why='test', keys=['zz one', 'zz two'], text=text)
        tasks = self.tmp / 'tasks.json'
        tasks.write_text(json.dumps([entry]))
        args = [sys.executable, str(filer)] + (['--check'] if check else []) + [str(tasks)]
        run = subprocess.run(args, env=self.env, capture_output=True, text=True, timeout=200)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run

    def file(self, filer, text='SAW x WANTED y', title=None, **extra):
        entry_title = title or f'a friction {filer.parent.parent.name} {len(extra)}'
        run = self.run_filer(filer, entry_title, text)
        records = [json.loads(p.read_text()) for p in (self.pipeline / 'queue').glob('*/*.json')]
        matching = [r for r in records if r['title'] == entry_title]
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

    def test_new_module_without_p2_warns_names_it_and_still_files(self):
        run = self.run_filer(FILERS[0], 'p2 new module warns', NEW_MODULE)
        self.assertIn('WARNING: diff creates src/a.js but the plan has no P-2 line', run.stderr)
        records = [json.loads(p.read_text()) for p in (self.pipeline / 'queue').glob('*/*.json')]
        self.assertEqual(len([r for r in records if r['title'] == 'p2 new module warns']), 1, run.stdout + run.stderr)

    def test_new_module_with_p2_line_is_silent(self):
        run = self.run_filer(FILERS[0], 'p2 new module silenced', NEW_MODULE_WITH_P2)
        self.assertNotIn('src/a.js', run.stderr)

    def test_new_test_file_only_is_silent(self):
        run = self.run_filer(FILERS[0], 'p2 test file only', NEW_TEST_ONLY)
        self.assertNotIn('no P-2 line', run.stderr)

    def test_text_without_diff_is_silent(self):
        run = self.run_filer(FILERS[0], 'p2 no diff', NO_DIFF)
        self.assertNotIn('no P-2 line', run.stderr)

    def test_check_mode_prints_the_same_p2_warning_and_files_nothing(self):
        run = self.run_filer(FILERS[0], 'p2 check only', NEW_MODULE, check=True)
        self.assertIn('WARNING: diff creates src/a.js but the plan has no P-2 line', run.stderr)
        self.assertEqual(list((self.pipeline / 'queue').glob('*/*.json')), [])

    def test_unreadable_fence_prints_p4_warning_and_still_files(self):
        run = self.run_filer(FILERS[0], 'p2 unreadable fence', UNREADABLE)
        self.assertIn('WARNING: P-4 check could not read the diff', run.stderr)
        records = [json.loads(p.read_text()) for p in (self.pipeline / 'queue').glob('*/*.json')]
        self.assertEqual(len([r for r in records if r['title'] == 'p2 unreadable fence']), 1, run.stdout + run.stderr)


if __name__ == '__main__':
    unittest.main()
