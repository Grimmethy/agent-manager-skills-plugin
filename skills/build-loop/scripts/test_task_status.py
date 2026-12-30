"""task_status.py must report a missing config or projects.json as an error, never as `PHASE not-found`.

Each case runs the script as a subprocess against a temp config (SKILLS_CONFIG) and a temp AM_REPO folder. Nothing live is read.
The ComputeBranches cases import the module and stub projects(), api() and git(); nothing touches localhost or a real remote.
Run: python3 -B -m unittest test_task_status  (from this directory).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import task_status as ts  # noqa: E402

SCRIPT = os.path.join(HERE, 'task_status.py')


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


class ComputeBranches(unittest.TestCase):
    """compute() branch coverage: verdict mapping, ancestor and fallback checks, branch-gone, merged-by-title, mergedVia, mergedAt. projects, api and git are stubbed; nothing touches a remote."""

    BRANCH = 'agent/x'

    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix='task-status-compute-')
        self.addCleanup(shutil.rmtree, self.dir, True)
        os.makedirs(os.path.join(self.dir, 'queue', 'done'))
        self.git_calls = []
        self.git_answers = {}
        self.api_rows = []
        proj = {'label': 'p', 'pipelineDir': self.dir, 'repoRoot': '/stub/repo'}
        self.stub(ts, 'projects', lambda: [proj])
        self.stub(ts, 'api', lambda path: {'branches': self.api_rows})
        self.stub(ts, 'git', self.fake_git)

    def stub(self, obj, name, value):
        p = mock.patch.object(obj, name, value)
        p.start()
        self.addCleanup(p.stop)

    def fake_git(self, repo, *args):
        self.git_calls.append(args)
        for key, (rc, out) in self.git_answers.items():
            if args[:len(key)] == key:
                return subprocess.CompletedProcess(args, rc, out, '')
        return subprocess.CompletedProcess(args, 1, '', '')

    def write_done(self, branch=True, mergedAt=False, title='Fix the thing'):
        rec = {'id': 'T-1', 'status': 'done', 'title': title, 'history': []}
        if branch:
            rec['history'].append({'stage': 'applied', 'at': 't', 'detail': self.BRANCH + ' pushed'})
        if mergedAt:
            rec['mergedAt'] = '2026-01-01'
        with open(os.path.join(self.dir, 'queue', 'done', 'T-1.json'), 'w') as f:
            json.dump(rec, f)

    def row(self, verdict):
        return {'branch': self.BRANCH, 'verdict': verdict, 'mainBranch': 'main', 'headSha': 'abcdef1234567890'}

    def test_each_dashboard_verdict_maps_to_its_phase(self):
        self.write_done()
        for verdict, phase in (('merge', 'verdict-merge'), ('hold', 'verdict-hold'), ('needs-work', 'verdict-needs-work'), ('discard', 'verdict-discard')):
            with self.subTest(verdict=verdict):
                self.api_rows = [self.row(verdict)]
                got, info = ts.compute('T-1')
                self.assertEqual(got, phase)
                self.assertEqual(info['branchVerdict']['verdict'], verdict)

    def test_a_branch_already_on_origin_main_is_merged_by_ancestry(self):
        self.write_done()
        self.git_answers[('merge-base', '--is-ancestor', 'origin/agent/x', 'origin/main')] = (0, '')
        phase, info = ts.compute('T-1')
        self.assertEqual(phase, 'merged')
        self.assertNotIn('mergeCommit', info)

    def test_origin_master_is_the_fallback_base_for_the_ancestor_check(self):
        self.write_done()
        self.git_answers[('merge-base', '--is-ancestor', 'origin/agent/x', 'origin/master')] = (0, '')
        phase, _ = ts.compute('T-1')
        self.assertEqual(phase, 'merged')
        self.assertIn(('merge-base', '--is-ancestor', 'origin/agent/x', 'origin/main'), self.git_calls)

    def test_a_deleted_branch_with_no_merge_commit_is_branch_gone(self):
        self.write_done()
        phase, _ = ts.compute('T-1')
        self.assertEqual(phase, 'branch-gone')

    def test_a_deleted_branch_whose_title_is_in_a_merge_commit_is_merged(self):
        self.write_done()
        self.git_answers[('log', 'origin/main')] = (0, 'abc1234 Merge Fix the thing (via dashboard)')
        phase, info = ts.compute('T-1')
        self.assertEqual(phase, 'merged')
        self.assertEqual(info['mergeCommit'], 'abc1234 Merge Fix the thing (via dashboard)')

    def test_a_branch_still_on_the_remote_stays_applied(self):
        self.write_done()
        self.git_answers[('ls-remote',)] = (0, 'abc\trefs/heads/agent/x\n')
        phase, _ = ts.compute('T-1')
        self.assertEqual(phase, 'applied')

    def test_a_branch_the_remote_base_already_contains_is_merged_via_the_remote(self):
        self.write_done()
        self.git_answers[('rev-parse', 'origin/agent/x')] = (0, 'abcdef1234567890\n')
        self.git_answers[('rev-parse', '--verify')] = (0, '')
        self.git_answers[('ls-remote',)] = (0, 'deadbeef\trefs/heads/main\n')
        self.git_answers[('merge-base', '--is-ancestor', 'abcdef1234567890')] = (0, '')
        phase, info = ts.compute('T-1')
        self.assertEqual(phase, 'merged')
        self.assertIn('mergedVia', info)
        self.assertIn('abcdef12', info['mergedVia'])

    def test_mergedAt_on_a_done_record_marks_it_merged(self):
        self.git_answers[('ls-remote',)] = (0, 'abc\trefs/heads/agent/x\n')
        self.write_done(mergedAt=False)
        self.assertEqual(ts.compute('T-1')[0], 'applied')
        self.write_done(mergedAt=True)
        self.assertEqual(ts.compute('T-1')[0], 'merged')

    def test_mergedAt_on_a_done_record_without_a_branch_is_merged(self):
        self.write_done(branch=False, mergedAt=True)
        self.assertEqual(ts.compute('T-1')[0], 'merged')


if __name__ == '__main__':
    unittest.main()
