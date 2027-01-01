"""task_status.py must report a missing config or projects.json as an error, never as `PHASE not-found`.

Each case runs the script as a subprocess against a temp config (SKILLS_CONFIG) and a temp AM_REPO folder. Nothing live is read.
"""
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


class ComputeRemoteLsRemoteTest(unittest.TestCase):
    """A failed `ls-remote` must not be read as 'branch deleted'. git and the dashboard are stubbed; no remote is touched."""

    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('task_status_under_test', SCRIPT)
        self.ts = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.ts)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        path = os.path.join(tmp.name, 'HUB0001.json')
        with open(path, 'w') as f:
            json.dump({'id': 'HUB0001', 'title': 'Example task',
                       'history': [{'stage': 'applied', 'detail': 'agent/example-1 abc123'}]}, f)
        self.ls_remote = None
        self.ts.find_records = lambda fragment, label=None: [({'label': 'x', 'repoRoot': '/fake/repo'}, 'done', path)]
        self.ts.api = lambda p: {'branches': []}
        self.ts.git = self.fake_git

    def fake_git(self, repo, *args):
        if args[0] == 'ls-remote':
            return self.ls_remote
        if args[0] == 'merge-base':
            return subprocess.CompletedProcess(args, 1, '', '')  # not an ancestor of main or master
        return subprocess.CompletedProcess(args, 0, '', '')  # fetch, log: nothing found

    def test_failed_ls_remote_is_not_branch_gone(self):
        self.ls_remote = subprocess.CompletedProcess(['git'], 128, '', 'fatal: unable to access remote')
        phase, info = self.ts.compute('HUB0001')
        self.assertNotIn(phase, ('branch-gone', 'merged'))
        self.assertEqual(phase, 'remote-unreachable')

    def test_unreachable_git_call_is_not_branch_gone(self):
        self.ls_remote = None  # git() returns None when the call raises (for example a timeout)
        phase, info = self.ts.compute('HUB0001')
        self.assertNotIn(phase, ('branch-gone', 'merged'))
        self.assertEqual(phase, 'remote-unreachable')

    def test_successful_empty_ls_remote_is_branch_gone(self):
        self.ls_remote = subprocess.CompletedProcess(['git'], 0, '', '')
        phase, info = self.ts.compute('HUB0001')
        self.assertEqual(phase, 'branch-gone')


if __name__ == '__main__':
    unittest.main()
