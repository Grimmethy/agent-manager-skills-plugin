"""Regression tests: compute() must check a merged branch against the dashboard row's mainBranch."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import task_status  # noqa: E402

SHA = 'abcdef1234567890abcdef1234567890abcdef12'
BRANCH = 'agent/feature-x'


class R:
    def __init__(self, returncode=0, stdout=''):
        self.returncode = returncode
        self.stdout = stdout


class ComputeBaseBranchTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.record = os.path.join(self.tmp.name, 'HUB0001.json')
        self.calls = []
        self.remote_bases = []
        self.origin_main_ok = True
        self.row = None

        def fake_record_file(rec):
            with open(self.record, 'w') as f:
                json.dump(rec, f)

        self.write_record = fake_record_file

        self.proj = {'label': 'proj', 'repoRoot': '/fake/repo', 'pipelineDir': '/fake/pipe'}
        self.orig = {
            'find_records': task_status.find_records,
            'api': task_status.api,
            'git': task_status.git,
            'remote_contains': task_status.remote_contains,
        }
        task_status.find_records = lambda fragment, label=None: [(self.proj, 'done', self.record)]
        task_status.api = lambda path: {'branches': [self.row] if self.row else []}
        task_status.git = self.fake_git
        task_status.remote_contains = self.fake_remote_contains
        self.addCleanup(self.restore)

    def restore(self):
        task_status.find_records = self.orig['find_records']
        task_status.api = self.orig['api']
        task_status.git = self.orig['git']
        task_status.remote_contains = self.orig['remote_contains']

    def fake_git(self, repo, *args):
        self.calls.append(args)
        if args == ('rev-parse', '--verify', 'origin/main'):
            return R(0 if self.origin_main_ok else 1)
        if args == ('rev-parse', f'origin/{BRANCH}'):
            return R(0, SHA + '\n')
        return R(0, '')

    def fake_remote_contains(self, repo, sha, base, run=None):
        self.remote_bases.append(base)
        return base == 'trunk'

    def make_record(self):
        self.write_record({
            'id': 'HUB0001-task',
            'title': 'feature x',
            'status': 'done',
            'history': [{'stage': 'applied', 'at': '2026-12-30T00:00:00', 'detail': BRANCH + ' abc123'}],
        })

    def test_trunk_base_is_used_and_reports_merged(self):
        self.row = {'branch': BRANCH, 'verdict': 'merge', 'mainBranch': 'trunk', 'headSha': SHA}
        self.make_record()
        phase, info = task_status.compute('HUB0001')
        self.assertEqual(self.remote_bases, ['trunk'])
        self.assertNotEqual(phase, 'verdict-merge')
        self.assertEqual(phase, 'merged')
        self.assertIn('trunk', info.get('mergedVia', ''))

    def test_branch_verdict_carries_main_branch(self):
        self.row = {'branch': BRANCH, 'verdict': 'merge', 'mainBranch': 'trunk', 'headSha': SHA}
        self.make_record()
        _, info = task_status.compute('HUB0001')
        self.assertEqual(info['branchVerdict']['mainBranch'], 'trunk')

    def test_missing_main_branch_falls_back_to_main(self):
        self.row = {'branch': BRANCH, 'verdict': 'merge', 'headSha': SHA}
        self.make_record()
        self.origin_main_ok = True
        phase, info = task_status.compute('HUB0001')
        self.assertEqual(self.remote_bases, ['main'])
        self.assertEqual(phase, 'verdict-merge')
        self.assertIsNone(info['branchVerdict']['mainBranch'])

    def test_missing_main_branch_falls_back_to_master(self):
        self.row = {'branch': BRANCH, 'verdict': 'merge', 'headSha': SHA}
        self.make_record()
        self.origin_main_ok = False
        phase, info = task_status.compute('HUB0001')
        self.assertEqual(self.remote_bases, ['master'])
        self.assertEqual(phase, 'verdict-merge')


if __name__ == '__main__':
    unittest.main()
