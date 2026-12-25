"""Tests of task_status.remote_contains: the remote is the truth when the local ref or the dashboard list lags. Real git repos in a temp dir; no network, no pipeline.
Run: python3 -B -m unittest test_task_status  (from this directory)."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import task_status as ts  # noqa: E402

ENV = {**os.environ, 'GIT_AUTHOR_NAME': 't', 'GIT_AUTHOR_EMAIL': 't@t', 'GIT_COMMITTER_NAME': 't', 'GIT_COMMITTER_EMAIL': 't@t', 'HOME': '/nonexistent'}


def g(repo, *a):
    return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, env=ENV, check=True).stdout.strip()


class RemoteContains(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='task-status-')
        self.origin = os.path.join(self.dir, 'origin.git')
        self.work = os.path.join(self.dir, 'work')
        self.other = os.path.join(self.dir, 'other')
        subprocess.run(['git', 'init', '-q', '--bare', '-b', 'main', self.origin], check=True, env=ENV)
        subprocess.run(['git', 'clone', '-q', self.origin, self.work], check=True, env=ENV, capture_output=True)
        open(os.path.join(self.work, 'a'), 'w').write('1')
        g(self.work, 'add', 'a'); g(self.work, 'commit', '-q', '-m', 'first'); g(self.work, 'push', '-q', 'origin', 'HEAD:main')
        g(self.work, 'checkout', '-q', '-b', 'agent/x')
        open(os.path.join(self.work, 'b'), 'w').write('2')
        g(self.work, 'add', 'b'); g(self.work, 'commit', '-q', '-m', 'change'); g(self.work, 'push', '-q', 'origin', 'agent/x')
        self.sha = g(self.work, 'rev-parse', 'HEAD')
        # a second clone that never hears about the merge until it fetches (a lagging local ref)
        subprocess.run(['git', 'clone', '-q', self.origin, self.other], check=True, env=ENV, capture_output=True)

    def run_git(self, repo, *a):
        return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True, env=ENV)

    def test_false_while_the_branch_is_not_in_the_remote_base_then_true_after_a_merge_the_local_ref_has_not_seen(self):
        self.assertFalse(ts.remote_contains(self.other, self.sha, 'main', run=self.run_git))
        g(self.work, 'checkout', '-q', 'main'); g(self.work, 'merge', '-q', '--no-ff', '-m', 'Merge x', 'agent/x'); g(self.work, 'push', '-q', 'origin', 'main')
        stale = g(self.other, 'rev-parse', 'origin/main')
        self.assertNotEqual(stale, g(self.work, 'rev-parse', 'HEAD'))                       # the clone's own ref still lags
        self.assertTrue(ts.remote_contains(self.other, self.sha, 'main', run=self.run_git))

    def test_an_unknown_base_an_empty_sha_or_a_broken_remote_are_false_not_errors(self):
        self.assertFalse(ts.remote_contains(self.other, self.sha, 'nope', run=self.run_git))
        self.assertFalse(ts.remote_contains(self.other, '', 'main', run=self.run_git))
        subprocess.run(['git', '-C', self.other, 'remote', 'set-url', 'origin', os.path.join(self.dir, 'missing.git')], check=True, env=ENV)
        self.assertFalse(ts.remote_contains(self.other, self.sha, 'main', run=self.run_git))
        self.assertFalse(ts.remote_contains(self.other, self.sha, 'main', run=lambda *a: None))

    def test_a_runner_that_cannot_answer_the_ancestry_question_is_false(self):
        g(self.work, 'checkout', '-q', 'main'); g(self.work, 'merge', '-q', '--no-ff', '-m', 'Merge x', 'agent/x'); g(self.work, 'push', '-q', 'origin', 'main')
        broken = lambda repo, *a: None if a[0] == 'merge-base' else self.run_git(repo, *a)  # noqa: E731
        self.assertFalse(ts.remote_contains(self.other, self.sha, 'main', run=broken))
        self.assertTrue(ts.remote_contains(self.other, self.sha, 'main', run=self.run_git))

    def test_a_sha_that_the_repo_does_not_have_is_false(self):
        g(self.work, 'checkout', '-q', 'main'); g(self.work, 'merge', '-q', '--no-ff', '-m', 'Merge x', 'agent/x'); g(self.work, 'push', '-q', 'origin', 'main')
        self.assertFalse(ts.remote_contains(self.other, 'f' * 40, 'main', run=self.run_git))


class HubParent(unittest.TestCase):
    """A hub parent fragment resolves to the last piece's record once every piece is built (2026-11-16)."""

    def piece(self, i, status='pending-merge', phase='built'):
        return {'id': 'HUB9-%02d-x' % i, 'status': status, 'phase': phase}

    def test_last_piece_when_every_piece_is_built(self):
        rec = {'subTasks': [self.piece(1), self.piece(2), self.piece(3)]}
        self.assertEqual(ts.hub_last_piece(rec, 'coordinating'), 'HUB9-03-x')

    def test_done_pieces_count_and_a_done_parent_resolves_too(self):
        rec = {'subTasks': [self.piece(1, 'done', 'done'), self.piece(2, 'merged', 'done')]}
        self.assertEqual(ts.hub_last_piece(rec, 'done'), 'HUB9-02-x')

    def test_none_while_a_piece_is_not_built(self):
        rec = {'subTasks': [self.piece(1), self.piece(2, 'queued', 'pending')]}
        self.assertIsNone(ts.hub_last_piece(rec, 'coordinating'))

    def test_none_for_other_states_and_records_without_pieces(self):
        rec = {'subTasks': [self.piece(1)]}
        self.assertIsNone(ts.hub_last_piece(rec, 'pending'))
        self.assertIsNone(ts.hub_last_piece({}, 'coordinating'))
        self.assertIsNone(ts.hub_last_piece({'subTasks': []}, 'coordinating'))
        self.assertIsNone(ts.hub_last_piece({'subTasks': 'x'}, 'coordinating'))

    def test_compute_reports_the_last_piece_and_names_the_parent(self):
        import json
        with tempfile.TemporaryDirectory() as d:
            for st in ('coordinating', 'done'):
                os.makedirs(os.path.join(d, 'queue', st))
            parent = {'id': 'hub-parent', 'status': 'coordinating', 'subTasks': [self.piece(1), self.piece(2)], 'history': []}
            last = {'id': 'HUB9-02-x', 'status': 'done', 'history': [{'stage': 'applied', 'at': 't', 'detail': 'agent/hub-branch pushed'}], 'mergedAt': 'x'}
            json.dump(parent, open(os.path.join(d, 'queue', 'coordinating', 'hub-parent.json'), 'w'))
            json.dump(last, open(os.path.join(d, 'queue', 'done', 'HUB9-02-x.json'), 'w'))
            proj = {'label': 'p', 'pipelineDir': d, 'repoRoot': None}
            orig = ts.projects
            ts.projects = lambda: [proj]
            try:
                phase, info = ts.compute('hub-parent')
                self.assertEqual(info['id'], 'HUB9-02-x')
                self.assertEqual(info['hubParent'], 'hub-parent')
                self.assertEqual(info['branch'], 'agent/hub-branch')
                self.assertEqual(phase, 'merged')
                # an unbuilt piece keeps the hub coordinating
                parent['subTasks'][1] = self.piece(2, 'queued', 'pending')
                json.dump(parent, open(os.path.join(d, 'queue', 'coordinating', 'hub-parent.json'), 'w'))
                phase, info = ts.compute('hub-parent')
                self.assertEqual((phase, info['id']), ('coordinating', 'hub-parent'))
            finally:
                ts.projects = orig


class ProjectsConfig(unittest.TestCase):
    """A missing or unreadable config is a loud error, never an empty project list (the 'no projects' masking bug)."""

    def setUp(self):
        self.saved = ts.CORE
        self.dir = tempfile.mkdtemp(prefix='task-status-cfg-')

    def tearDown(self):
        ts.CORE = self.saved

    def test_the_placeholder_is_a_config_error_not_an_empty_list(self):
        ts.CORE = '{AM_REPO}'
        with self.assertRaises(ts.ConfigError) as cm:
            ts.projects()
        self.assertIn('AM_REPO', str(cm.exception))

    def test_a_directory_without_projects_json_is_a_config_error(self):
        ts.CORE = self.dir
        with self.assertRaises(ts.ConfigError) as cm:
            ts.projects()
        self.assertIn('projects.json', str(cm.exception))

    def test_a_malformed_projects_json_is_a_config_error(self):
        open(os.path.join(self.dir, 'projects.json'), 'w').write('{not json')
        ts.CORE = self.dir
        with self.assertRaises(ts.ConfigError):
            ts.projects()

    def test_an_empty_project_list_is_valid_and_returns_empty(self):
        open(os.path.join(self.dir, 'projects.json'), 'w').write('[]')
        ts.CORE = self.dir
        self.assertEqual(ts.projects(), [])

    def test_the_script_exits_2_with_a_config_message_when_AM_REPO_is_unset(self):
        env = {k: v for k, v in os.environ.items() if k != 'AM_REPO'}
        env['HOME'] = self.dir
        r = subprocess.run([sys.executable, '-B', os.path.join(HERE, 'task_status.py'), 'x'], capture_output=True, text=True, env=env)
        self.assertEqual(r.returncode, 2, r.stderr)
        self.assertIn('CONFIG ERROR', r.stderr)
        self.assertIn('AM_REPO', r.stderr)
        self.assertNotIn('PHASE not-found', r.stdout)


if __name__ == '__main__':
    unittest.main()
