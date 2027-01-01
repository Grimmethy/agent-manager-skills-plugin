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


class P2Warning(unittest.TestCase):
    # Runs --check only, so nothing is filed and no Agent Manager checkout is needed.
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        am, work = self.tmp / 'am', self.tmp / 'work'
        am.mkdir()
        (work / 'friction').mkdir(parents=True)
        (am / 'projects.json').write_text(json.dumps([{'label': 'proj', 'repoRoot': str(self.tmp), 'pipelineDir': str(self.tmp / 'proj')}]))
        config = self.tmp / 'config.toml'
        config.write_text(f'[placeholders]\nAM_REPO = "{am}"\nWORK = "{work}"\nREPOS = "{self.tmp}"\n')
        self.env = dict(os.environ, SKILLS_CONFIG=str(config), DEDUPE_GATE_BIN=str(self.tmp / 'no-gate'))

    def stderr_for(self, text):
        tasks = self.tmp / 'tasks.json'
        tasks.write_text(json.dumps([{'repo': 'proj', 'title': 'add helper', 'premium': False, 'why': 'test', 'keys': ['zz helper'], 'text': text}]))
        run = subprocess.run([sys.executable, str(FILERS[0]), '--check', str(tasks)], env=self.env, capture_output=True, text=True, timeout=200)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stderr

    def test_new_js_module_without_p2_names_the_file(self):
        text = 'SAW x\n```diff\ndiff --git a/src/helper.js b/src/helper.js\nnew file mode 100644\n--- /dev/null\n+++ b/src/helper.js\n@@ -0,0 +1 @@\n+export const x = 1;\n```\nP-4: no new failure state: test only\n'
        err = self.stderr_for(text)
        self.assertIn('src/helper.js', err)
        self.assertIn('no P-2 line', err)

    def test_p2_line_silences_the_warning(self):
        text = 'SAW x\n```diff\ndiff --git a/src/helper.js b/src/helper.js\nnew file mode 100644\n--- /dev/null\n+++ b/src/helper.js\n@@ -0,0 +1 @@\n+export const x = 1;\n```\nP-2: a helper module is needed by the filer\nP-4: no new failure state: test only\n'
        self.assertNotIn('no P-2 line', self.stderr_for(text))

    def test_changing_only_existing_files_gives_no_warning(self):
        text = 'SAW x\n```diff\ndiff --git a/src/helper.js b/src/helper.js\nindex 1111111..2222222 100644\n--- a/src/helper.js\n+++ b/src/helper.js\n@@ -1 +1 @@\n-old\n+new\n```\nP-4: no new failure state: test only\n'
        self.assertNotIn('no P-2 line', self.stderr_for(text))

    def test_new_rs_test_or_md_files_give_no_warning(self):
        text = 'SAW x\n```diff\ndiff --git a/src/lib.rs b/src/lib.rs\nnew file mode 100644\n--- /dev/null\n+++ b/src/lib.rs\n@@ -0,0 +1 @@\n+fn x() {}\ndiff --git a/tests/test_x.py b/tests/test_x.py\nnew file mode 100644\n--- /dev/null\n+++ b/tests/test_x.py\n@@ -0,0 +1 @@\n+import os\ndiff --git a/docs/notes.md b/docs/notes.md\nnew file mode 100644\n--- /dev/null\n+++ b/docs/notes.md\n@@ -0,0 +1 @@\n+notes\n```\nP-4: no new failure state: test only\n'
        self.assertNotIn('no P-2 line', self.stderr_for(text))

    def test_p4_warning_is_unchanged_when_the_p4_line_is_missing(self):
        err = self.stderr_for('SAW x\nWANTED y\n')
        self.assertIn('no usable P-4 line', err)


if __name__ == '__main__':
    unittest.main()
