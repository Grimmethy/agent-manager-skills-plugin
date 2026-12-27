"""task_status.py must report a missing config or projects.json as an error, never as `PHASE not-found`.

Each case runs the script as a subprocess against a temp config (SKILLS_CONFIG) and a temp AM_REPO folder. Nothing live is read.

The decision functions (remote_contains, hub_last_piece, compute) are tested in-process: remote_contains against a real local bare git remote,
compute with find_records/api/git replaced by fakes. No network is used.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'task_status.py')
sys.path.insert(0, HERE)
import task_status  # noqa: E402
from task_status import compute, hub_last_piece, remote_contains  # noqa: E402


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


def git_in(cwd, *args):
    """Run git in cwd with a fixed identity and default branch 'main'; return stdout."""
    return subprocess.run(['git', '-c', 'user.name=test', '-c', 'user.email=test@example.com',
                           '-c', 'init.defaultBranch=main', *args],
                          cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class RemoteContainsTest(unittest.TestCase):
    """remote_contains against a real local bare remote (no network)."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.remote = os.path.join(tmp.name, 'remote.git')
        self.work = os.path.join(tmp.name, 'work')
        git_in(tmp.name, 'init', '-q', '--bare', self.remote)
        git_in(tmp.name, 'init', '-q', self.work)
        git_in(self.work, 'remote', 'add', 'origin', self.remote)
        self.c1 = self._commit('one')
        git_in(self.work, 'push', '-q', 'origin', 'HEAD:refs/heads/main')
        self.c2 = self._commit('two')
        git_in(self.work, 'push', '-q', 'origin', 'HEAD:refs/heads/main')

    def _commit(self, text):
        with open(os.path.join(self.work, 'f.txt'), 'a') as f:
            f.write(text + '\n')
        git_in(self.work, 'add', 'f.txt')
        git_in(self.work, 'commit', '-q', '-m', text)
        return git_in(self.work, 'rev-parse', 'HEAD')

    def test_an_ancestor_of_the_remote_base_is_contained(self):
        self.assertTrue(remote_contains(self.work, self.c1, 'main'))

    def test_a_sha_off_the_remote_base_is_not_contained(self):
        git_in(self.work, 'checkout', '-q', '-b', 'side', self.c1)
        side = self._commit('side')
        git_in(self.work, 'checkout', '-q', 'main')
        self.assertFalse(remote_contains(self.work, side, 'main'))

    def test_a_base_absent_from_the_remote_is_not_contained(self):
        self.assertFalse(remote_contains(self.work, self.c1, 'release'))

    def test_an_absent_base_skips_the_ancestry_check_on_a_real_remote(self):
        calls = []

        def run(repo, *args):
            calls.append(args)
            return task_status.git(repo, *args)

        self.assertFalse(remote_contains(self.work, self.c1, 'release', run=run))
        self.assertFalse(any(a[:1] == ('merge-base',) for a in calls), calls)

    def test_an_empty_ls_remote_returns_false_without_checking_ancestry(self):
        calls = []

        def run(repo, *args):
            calls.append(args)
            return subprocess.CompletedProcess(args, 0, '', '')  # every git call 'succeeds'

        self.assertFalse(remote_contains('/unused', 'abc123', 'main', run=run))
        self.assertFalse(any(a[0] == 'merge-base' for a in calls), calls)

    def test_a_failed_ls_remote_returns_false(self):
        self.assertFalse(remote_contains('/unused', 'abc123', 'main', run=lambda repo, *a: None))


class HubLastPieceTest(unittest.TestCase):
    PIECES = {'subTasks': [{'id': 'p1', 'phase': 'built'}, {'id': 'p2', 'status': 'done'}]}

    def test_all_pieces_finished_in_coordinating_returns_the_last_id(self):
        self.assertEqual(hub_last_piece(self.PIECES, 'coordinating'), 'p2')

    def test_all_pieces_finished_in_done_returns_the_last_id(self):
        self.assertEqual(hub_last_piece(self.PIECES, 'done'), 'p2')

    def test_a_state_other_than_coordinating_or_done_returns_none(self):
        for state in ('pending', 'approved', 'review', 'blocked'):
            with self.subTest(state=state):
                self.assertIsNone(hub_last_piece(self.PIECES, state))

    def test_one_unfinished_piece_returns_none(self):
        rec = {'subTasks': [{'id': 'p1', 'phase': 'built'}, {'id': 'p2', 'phase': 'in-review', 'status': 'review'}]}
        self.assertIsNone(hub_last_piece(rec, 'coordinating'))

    def test_a_gone_piece_counts_as_finished_and_taskId_is_read(self):
        rec = {'subTasks': [{'taskId': 'p1', 'status': 'gone'}]}
        self.assertEqual(hub_last_piece(rec, 'coordinating'), 'p1')

    def test_no_subtasks_returns_none(self):
        self.assertIsNone(hub_last_piece({}, 'coordinating'))
        self.assertIsNone(hub_last_piece({'subTasks': []}, 'coordinating'))


class FakeGit:
    """Stands in for task_status.git: exact-args -> (returncode, stdout); anything unlisted is rc 1, empty output."""

    def __init__(self, responses):
        self.responses = responses
        self.calls = []

    def __call__(self, repo, *args):
        self.calls.append(args)
        rc, out = self.responses.get(args, (1, ''))
        return subprocess.CompletedProcess(args, rc, out, '')


BRANCH = 'agent/foo-1'
REC = {'id': 'T1', 'title': 'Add thing', 'history': [{'stage': 'applied', 'detail': BRANCH + ' pushed'}]}
MAIN_EXISTS = ('rev-parse', '--verify', 'origin/main')


class ComputeTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = tmp.name

    def compute(self, rec, state='done', rows=None, git_responses=None):
        path = os.path.join(self.tmp, 'rec.json')
        with open(path, 'w') as f:
            json.dump(rec, f)
        proj = {'label': 'proj', 'repoRoot': '/fake/repo'}
        fake_git = FakeGit(git_responses or {})
        api_payload = {'branches': rows} if rows is not None else None
        with mock.patch.object(task_status, 'find_records', lambda fragment, label=None: [(proj, state, path)]), \
                mock.patch.object(task_status, 'api', lambda p: api_payload), \
                mock.patch.object(task_status, 'git', fake_git):
            return task_status.compute('T1')

    def test_a_branch_still_on_the_remote_stays_applied(self):
        phase, info = self.compute(REC, git_responses={
            MAIN_EXISTS: (0, 'x\n'),
            ('ls-remote', '--heads', 'origin', BRANCH): (0, 'abc\trefs/heads/' + BRANCH + '\n'),
            ('rev-parse', 'origin/' + BRANCH): (0, 'abc123\n'),
            ('ls-remote', 'origin', 'refs/heads/main'): (0, 'def456\trefs/heads/main\n'),
            ('merge-base', '--is-ancestor', 'abc123', 'def456'): (1, ''),
        })
        self.assertEqual(phase, 'applied')
        self.assertEqual(info['branch'], BRANCH)

    def test_a_branch_already_on_the_remote_base_is_merged_by_ancestry(self):
        phase, info = self.compute(REC, rows=[{'branch': BRANCH, 'verdict': 'merge', 'headSha': 'abc123'}], git_responses={
            MAIN_EXISTS: (0, 'x\n'),
            ('rev-parse', 'origin/' + BRANCH): (0, 'abc123\n'),
            ('ls-remote', 'origin', 'refs/heads/main'): (0, 'def456\trefs/heads/main\n'),
            ('merge-base', '--is-ancestor', 'abc123', 'def456'): (0, ''),
        })
        self.assertEqual(phase, 'merged')
        self.assertIn('mergedVia', info)

    def test_a_deleted_branch_whose_title_is_in_a_merge_commit_is_merged(self):
        phase, info = self.compute(REC, git_responses={
            ('ls-remote', '--heads', 'origin', BRANCH): (0, ''),
            ('log', 'origin/main', '--merges', '-F', '--grep=Add thing', '-1', '--format=%h %s'):
                (0, 'abc1234 Merge Add thing (via dashboard)\n'),
        })
        self.assertEqual(phase, 'merged')
        self.assertTrue(info['mergeCommit'].startswith('abc1234'))

    def test_a_deleted_branch_with_no_merge_commit_is_branch_gone(self):
        phase, info = self.compute(REC, git_responses={
            ('ls-remote', '--heads', 'origin', BRANCH): (0, ''),
        })
        self.assertEqual(phase, 'branch-gone')
        self.assertNotIn('mergeCommit', info)

    def test_each_dashboard_verdict_maps_to_its_phase(self):
        for verdict, phase in (('merge', 'verdict-merge'), ('hold', 'verdict-hold'),
                               ('discard', 'verdict-discard'), ('needs-work', 'verdict-needs-work')):
            with self.subTest(verdict=verdict):
                got, info = self.compute(REC, rows=[{'branch': BRANCH, 'verdict': verdict, 'headSha': 'abcdef1234567'}])
                self.assertEqual(got, phase)
                self.assertEqual(info['branchVerdict']['verdict'], verdict)

    def test_a_done_record_with_merged_at_and_no_branch_is_merged(self):
        phase, _ = self.compute({'id': 'T1', 'mergedAt': '2026-12-01T00:00:00Z'})
        self.assertEqual(phase, 'merged')

    def test_a_done_record_with_no_branch_and_no_merge_is_done_nobranch(self):
        phase, _ = self.compute({'id': 'T1'})
        self.assertEqual(phase, 'done-nobranch')

    def test_a_state_other_than_done_does_not_reach_the_branch_logic(self):
        phase, _ = self.compute(REC, state='pending')
        self.assertEqual(phase, 'queued')


if __name__ == '__main__':
    unittest.main()
