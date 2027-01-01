"""task_status.py must report a missing config or projects.json as an error, never as `PHASE not-found`.

Each case runs the script as a subprocess against a temp config (SKILLS_CONFIG) and a temp AM_REPO folder. Nothing live is read.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'task_status.py')


class TaskStatusConfigTest(unittest.TestCase):
    def run_status(self, with_config, projects_text=None):
        """with_config: write a config whose AM_REPO is a temp folder. projects_text: that folder's projects.json (None = no file)."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = os.path.join(tmp, 'config.toml')  # absent unless written below: a missing config
            if with_config:
                core = os.path.join(tmp, 'core')
                os.makedirs(core)
                if projects_text is not None:
                    with open(os.path.join(core, 'projects.json'), 'w') as f:
                        f.write(projects_text)
                with open(cfg, 'w') as f:
                    f.write('[placeholders]\nAM_REPO = ' + json.dumps(core) + '\n')
            env = {k: v for k, v in os.environ.items() if k != 'AM_REPO'}
            env['SKILLS_CONFIG'] = cfg
            return subprocess.run([sys.executable, SCRIPT, 'abc1234'], capture_output=True, text=True,
                                  env=env, timeout=60)

    def test_no_config_names_am_repo(self):
        r = self.run_status(with_config=False)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('AM_REPO', r.stderr)
        self.assertNotIn('PHASE not-found', r.stdout)
        self.assertIn('PHASE error', r.stdout)

    def test_projects_json_missing(self):
        r = self.run_status(with_config=True, projects_text=None)
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('projects.json', r.stderr)
        self.assertNotIn('PHASE not-found', r.stdout)
        self.assertIn('PHASE error', r.stdout)

    def test_projects_json_malformed(self):
        r = self.run_status(with_config=True, projects_text='{not json')
        self.assertNotEqual(r.returncode, 0)
        self.assertIn('not valid JSON', r.stderr)
        self.assertNotIn('PHASE not-found', r.stdout)
        self.assertIn('PHASE error', r.stdout)

    def test_no_matching_record_is_still_not_found(self):
        r = self.run_status(with_config=True, projects_text='[]')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('PHASE not-found', r.stdout)


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import task_status  # noqa: E402
from unittest import mock  # noqa: E402


class R:
    def __init__(self, returncode=0, stdout=''):
        self.returncode = returncode
        self.stdout = stdout


class GitNoneTest(unittest.TestCase):
    """git() returning None (timeout or git not runnable) must be a TaskStatusError, never an AttributeError or a traceback."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.record = os.path.join(tmp.name, 'HUB0002.json')
        with open(self.record, 'w') as f:
            json.dump({'id': 'HUB0002-task', 'title': 't', 'status': 'done',
                       'history': [{'stage': 'applied', 'at': '2026-12-30T00:00:00', 'detail': 'agent/feature-y abc'}]}, f)
        self.row = None
        self.none_when = lambda args: False
        proj = {'label': 'proj', 'repoRoot': '/fake/repo'}
        self.saved = {k: getattr(task_status, k) for k in ('find_records', 'api', 'git')}
        task_status.find_records = lambda fragment, label=None: [(proj, 'done', self.record)]
        task_status.api = lambda path: {'branches': [self.row] if self.row else []}
        task_status.git = self.fake_git
        self.addCleanup(self.restore)

    def restore(self):
        for k, v in self.saved.items():
            setattr(task_status, k, v)

    def fake_git(self, repo, *args):
        if self.none_when(args):
            return None
        return R(0, '')

    def test_rev_parse_verify_none_raises_task_status_error(self):
        self.row = {'branch': 'agent/feature-y', 'verdict': 'merge', 'headSha': 'abc'}
        self.none_when = lambda a: a[:2] == ('rev-parse', '--verify')
        with self.assertRaises(task_status.TaskStatusError):
            task_status.compute('HUB0002')

    def test_rev_parse_stdout_read_none_raises_task_status_error(self):
        self.row = {'branch': 'agent/feature-y', 'verdict': 'merge', 'mainBranch': 'trunk', 'headSha': 'abc'}
        self.none_when = lambda a: a[0] == 'rev-parse'
        with self.assertRaises(task_status.TaskStatusError):
            task_status.compute('HUB0002')

    def test_main_prints_phase_error_and_no_traceback(self):
        self.none_when = lambda a: True
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, 'argv', ['task_status.py', 'HUB0002']), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = task_status.main()
        self.assertEqual(code, 1)
        self.assertIn('PHASE error', out.getvalue().splitlines())
        self.assertNotIn('Traceback', out.getvalue() + err.getvalue())


if __name__ == '__main__':
    unittest.main()
