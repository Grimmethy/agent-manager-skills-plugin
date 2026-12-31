"""Tests for scripts/hand_build_guard.py: the hook and the record command run as subprocesses in temp folders."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

REPO = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SCRIPT = os.path.join(REPO, 'scripts', 'hand_build_guard.py')


class HandBuildGuardTest(unittest.TestCase):
    def setUp(self):
        self.base = os.path.realpath(tempfile.mkdtemp(prefix='hbg-'))
        self.addCleanup(shutil.rmtree, self.base, True)
        self.proj_a = self.make_dir('proj-a')
        self.proj_b = self.make_dir('proj-b')
        self.registry = os.path.join(self.base, 'projects.json')
        self.state = os.path.join(self.base, 'machine', 'words.json')
        self.log = os.path.join(self.base, 'machine', 'history.jsonl')
        self.write_registry([self.proj_a, self.proj_b])

    def make_dir(self, name):
        path = os.path.join(self.base, name)
        os.makedirs(path)
        return path

    def write_registry(self, roots):
        with open(self.registry, 'w', encoding='utf-8') as fh:
            json.dump([{'repoRoot': r} for r in roots], fh)

    def env(self, **extra):
        env = dict(os.environ)
        env.pop('AM_LANE_RUN', None)
        env.update({'HAND_BUILD_REGISTRY': self.registry, 'HAND_BUILD_STATE': self.state, 'HAND_BUILD_LOG': self.log})
        env.update(extra)
        return env

    def hook(self, path, tool='Edit', env=None):
        payload = {'tool_name': tool, 'tool_input': {'file_path': path}, 'cwd': self.base, 'session_id': 'sess-1'}
        return subprocess.run([sys.executable, '-I', SCRIPT], input=json.dumps(payload),
                              capture_output=True, text=True, env=env or self.env())

    def record(self, root, words, extra=()):
        return subprocess.run([sys.executable, '-I', SCRIPT, 'record', '--root', root, '--words', words, *extra],
                              capture_output=True, text=True, env=self.env())

    def history(self):
        with open(self.log, encoding='utf-8') as fh:
            return [json.loads(line) for line in fh if line.strip()]

    def deny_reason(self, proc):
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out['hookSpecificOutput']['permissionDecision'], 'deny')
        return out['hookSpecificOutput']['permissionDecisionReason']

    def assert_passes(self, proc):
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, '')

    def test_first_edit_is_stopped_with_both_options(self):
        path = os.path.join(self.proj_a, 'src', 'app.py')
        reason = self.deny_reason(self.hook(path))
        self.assertIn('file it for a lane', reason)
        self.assertIn('owner words', reason)
        self.assertIn('hand_build_guard.py record --root %s' % self.proj_a, reason)
        last = self.history()[-1]
        self.assertEqual(last['decision'], 'stop')
        self.assertEqual(last['root'], self.proj_a)
        self.assertEqual(last['path'], os.path.join('src', 'app.py'))

    def test_recorded_words_let_the_edit_pass_in_that_project(self):
        rec = self.record(self.proj_a, 'yes, edit proj-a directly')
        self.assertEqual(rec.returncode, 0, rec.stderr)
        self.assert_passes(self.hook(os.path.join(self.proj_a, 'src', 'app.py')))
        self.assertEqual(self.history()[-1]['decision'], 'words-pass')

    def test_words_for_one_project_do_not_pass_another(self):
        self.record(self.proj_a, 'yes, edit proj-a directly')
        reason = self.deny_reason(self.hook(os.path.join(self.proj_b, 'src', 'app.py')))
        self.assertIn('hand_build_guard.py record --root %s' % self.proj_b, reason)

    def test_lane_run_passes(self):
        path = os.path.join(self.proj_a, 'src', 'app.py')
        self.assert_passes(self.hook(path, env=self.env(AM_LANE_RUN='1')))
        self.assertEqual(self.history()[-1]['decision'], 'lane-pass')

    def test_skill_folder_edit_passes(self):
        path = os.path.join(self.proj_a, 'skills', 'tool', 'helper.py')
        self.assert_passes(self.hook(path))
        self.assertEqual(self.history()[-1]['decision'], 'exempt-pass')

    def test_work_copy_under_scratch_is_still_stopped(self):
        copy = os.path.join(self.base, 'scratch', 'copy')
        os.makedirs(copy)
        self.write_registry([self.proj_a, copy])
        reason = self.deny_reason(self.hook(os.path.join(copy, 'src', 'app.py')))
        self.assertIn('hand_build_guard.py record --root %s' % copy, reason)

    def test_non_source_file_passes(self):
        self.assert_passes(self.hook(os.path.join(self.proj_a, 'notes.md')))
        self.assertEqual(self.history()[-1]['decision'], 'not-source-pass')

    def test_broken_registry_lets_the_edit_pass_with_one_line(self):
        with open(self.registry, 'w', encoding='utf-8') as fh:
            fh.write('{not json')
        proc = self.hook(os.path.join(self.proj_a, 'src', 'app.py'))
        self.assert_passes(proc)
        self.assertEqual(len(proc.stderr.strip().splitlines()), 1)
        self.assertEqual(self.history()[-1]['decision'], 'fail-open')

    def test_missing_registry_lets_the_edit_pass_with_one_line(self):
        absent = os.path.join(self.base, 'absent.json')
        proc = self.hook(os.path.join(self.proj_a, 'src', 'app.py'), env=self.env(HAND_BUILD_REGISTRY=absent))
        self.assert_passes(proc)
        self.assertEqual(len(proc.stderr.strip().splitlines()), 1)
        self.assertEqual(self.history()[-1]['decision'], 'fail-open')

    def test_corrupt_state_file_stops(self):
        os.makedirs(os.path.dirname(self.state))
        with open(self.state, 'w', encoding='utf-8') as fh:
            fh.write('garbage')
        self.deny_reason(self.hook(os.path.join(self.proj_a, 'src', 'app.py')))
        last = self.history()[-1]
        self.assertEqual(last['decision'], 'stop')
        self.assertEqual(last['reason'], 'state unreadable')

    def test_record_refuses_words_missing_from_the_transcript(self):
        transcript = os.path.join(self.base, 't.jsonl')
        with open(transcript, 'w', encoding='utf-8') as fh:
            fh.write('the owner said nothing like that')
        rec = self.record(self.proj_a, 'go ahead', extra=('--transcript', transcript))
        self.assertNotEqual(rec.returncode, 0)
        self.deny_reason(self.hook(os.path.join(self.proj_a, 'src', 'app.py')))

    def test_nested_work_copy_takes_the_longest_root(self):
        copy = os.path.join(self.proj_a, 'copy')
        os.makedirs(copy)
        self.write_registry([self.proj_a, copy])
        self.record(self.proj_a, 'yes, edit proj-a directly')
        reason = self.deny_reason(self.hook(os.path.join(copy, 'src', 'app.py')))
        self.assertIn('hand_build_guard.py record --root %s' % copy, reason)
        self.assertEqual(self.history()[-1]['root'], copy)

    def test_exempt_folders_pass(self):
        for folder in ('skills', 'notes', 'scratch', 'helpers'):
            with self.subTest(folder=folder):
                self.assert_passes(self.hook(os.path.join(self.proj_a, folder, 'tool.py')))
                self.assertEqual(self.history()[-1]['decision'], 'exempt-pass')

    def test_non_source_extensions_pass(self):
        for name in ('README.md', 'data.json'):
            with self.subTest(name=name):
                self.assert_passes(self.hook(os.path.join(self.proj_a, name)))
                self.assertEqual(self.history()[-1]['decision'], 'not-source-pass')

    def test_entry_without_repo_root_lets_the_edit_pass_with_one_line(self):
        with open(self.registry, 'w', encoding='utf-8') as fh:
            json.dump([{'repoRoot': self.proj_a}, {'name': 'orphan'}], fh)
        proc = self.hook(os.path.join(self.proj_a, 'src', 'app.py'))
        self.assert_passes(proc)
        self.assertEqual(len(proc.stderr.strip().splitlines()), 1)
        self.assertEqual(self.history()[-1]['decision'], 'fail-open')

    def test_recorded_entry_without_words_does_not_pass(self):
        os.makedirs(os.path.dirname(self.state))
        with open(self.state, 'w', encoding='utf-8') as fh:
            json.dump({self.proj_a: [{'words': '', 'time': 'x', 'session': ''}]}, fh)
        self.deny_reason(self.hook(os.path.join(self.proj_a, 'src', 'app.py')))

    def test_consumer_is_declared_in_the_readme(self):
        with open(os.path.join(REPO, 'README.md'), encoding='utf-8') as fh:
            readme = fh.read()
        self.assertIn('scripts/hand_build_guard.py', readme)
        self.assertIn('"matcher": "Edit|Write|Bash"', readme)


if __name__ == '__main__':
    unittest.main()
