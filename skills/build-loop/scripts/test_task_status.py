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
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import task_status  # noqa: E402
from unittest import mock  # noqa: E402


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


GIT_ENV = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@example.com',
           'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@example.com'}


class UnreachableDashboardTest(unittest.TestCase):
    """compute() must not report branch-gone when the dashboard could not be read. Real temp git repos; the dashboard (api) is mocked."""
    TITLE = 'Brain dump sort entry'

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = tmp.name
        self.repo = os.path.join(root, 'app')
        origin = os.path.join(root, 'origin.git')
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', origin], check=True)
        subprocess.run(['git', 'init', '-q', '-b', 'main', self.repo], check=True)
        self.git('remote', 'add', 'origin', origin)
        self.commit('a.txt', 'one\n')
        self.git('push', '-q', 'origin', 'main')
        self.git('checkout', '-q', '-b', 'agent/x')
        self.commit('a.txt', 'two\n')
        self.git('push', '-q', 'origin', 'agent/x')
        self.git('checkout', '-q', 'main')
        self.record = os.path.join(root, 'record.json')
        with open(self.record, 'w') as f:
            json.dump({'id': 'T-1', 'title': self.TITLE, 'status': 'done',
                       'history': [{'stage': 'applied', 'detail': 'agent/x abc'}]}, f)
        self.proj = {'label': 'app', 'repoRoot': self.repo}

    def git(self, *a):
        return subprocess.run(['git', '-C', self.repo, *a], check=True, capture_output=True, text=True, env=GIT_ENV)

    def commit(self, name, text):
        with open(os.path.join(self.repo, name), 'w') as f:
            f.write(text)
        self.git('add', name)
        self.git('commit', '-q', '-m', 'c ' + text.strip())

    def status(self, **api_kw):
        with mock.patch.object(task_status, 'find_records', return_value=[(self.proj, 'done', self.record)]), \
                mock.patch.object(task_status, 'api', **api_kw):
            return task_status.compute('T-1')

    def delete_remote_branch(self):
        self.git('push', '-q', 'origin', '--delete', 'agent/x')

    def test_unreachable_dashboard_and_branch_absent_is_not_branch_gone(self):
        self.delete_remote_branch()
        phase, _ = self.status(side_effect=task_status.DashboardUnreachable('connection refused'))
        self.assertNotEqual(phase, 'branch-gone')
        self.assertEqual(phase, 'dashboard-unreachable')

    def test_unreachable_dashboard_but_branch_merged_still_reports_merged(self):
        self.git('merge', '--no-ff', '-q', '-m', 'Merge agent/x', 'agent/x')
        self.git('push', '-q', 'origin', 'main')
        phase, _ = self.status(side_effect=task_status.DashboardUnreachable('timeout'))
        self.assertEqual(phase, 'merged')

    def test_empty_successful_read_and_branch_absent_is_still_branch_gone(self):
        self.delete_remote_branch()
        phase, _ = self.status(return_value=[])
        self.assertEqual(phase, 'branch-gone')


if __name__ == '__main__':
    unittest.main()
