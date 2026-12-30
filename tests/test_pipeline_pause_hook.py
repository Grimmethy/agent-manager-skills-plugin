"""Tests for scripts/pipeline_pause_hook.py: the hook that tells open sessions a picture run has paused the machine, and when it is over."""
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'pipeline_pause_hook.py')
sys.path.insert(0, os.path.dirname(SCRIPT))
import pipeline_pause_hook as pph  # noqa: E402


class PauseHookTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = os.path.join(self.tmp, 'home')
        os.makedirs(self.home)
        self.state = os.path.join(self.tmp, 'state')
        self.env_patch = mock.patch.dict(os.environ, {'HOME': self.home, 'PIPELINE_PAUSE_STATE_DIR': self.state})
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        os.environ.pop('PIPELINE_NODE_PAUSE_MARKER', None)
        self.marker = os.path.join(self.home, '.local', 'state', 'agent-manager', 'pipeline-paused')

    def set_forge_pause(self, on):
        if on:
            os.makedirs(os.path.dirname(self.marker), exist_ok=True)
            with open(self.marker, 'w') as f:
                f.write('{}')
        elif os.path.exists(self.marker):
            os.remove(self.marker)

    def call(self, event='UserPromptSubmit', **extra):
        payload = {'hook_event_name': event, 'session_id': 'sess-1'}
        payload.update(extra)
        return pph.run(payload)

    def run_script(self, stdin_text):
        env = dict(os.environ)
        env['HOME'] = self.home
        env['PIPELINE_PAUSE_STATE_DIR'] = self.state
        env.pop('PIPELINE_NODE_PAUSE_MARKER', None)
        return subprocess.run([sys.executable, SCRIPT], input=stdin_text, capture_output=True,
                              text=True, env=env, timeout=30)

    def test_no_marker_gives_no_output_for_both_events(self):
        self.assertIsNone(self.call('UserPromptSubmit'))
        self.assertIsNone(self.call('PostToolUse'))
        self.assertFalse(os.path.exists(self.state))

    def test_new_marker_gives_one_line_then_nothing(self):
        self.set_forge_pause(True)
        event, message = self.call('UserPromptSubmit')
        self.assertEqual(event, 'UserPromptSubmit')
        self.assertTrue(message.startswith('Picture run on since '))
        self.assertIn('hold builds, tests and merges', message)
        self.assertIsNone(self.call('PostToolUse'))
        self.assertIsNone(self.call('UserPromptSubmit'))

    def test_node_pause_marker_alone_turns_the_pause_on(self):
        node = os.path.join(self.tmp, 'node-pause')
        with open(node, 'w') as f:
            f.write('paused')
        with mock.patch.dict(os.environ, {'PIPELINE_NODE_PAUSE_MARKER': node}):
            result = self.call('PostToolUse')
        self.assertIsNotNone(result)
        self.assertIn('Picture run on since', result[1])

    def test_marker_removed_gives_one_over_line_then_nothing(self):
        self.set_forge_pause(True)
        self.assertIn('Picture run on since', self.call()[1])
        self.set_forge_pause(False)
        event, message = self.call('PostToolUse')
        self.assertEqual(message, 'Picture run is over: builds, tests and merges may resume.')
        self.assertIsNone(self.call())
        self.assertIsNone(self.call('PostToolUse'))

    def test_unreadable_marker_gives_no_output_and_no_state(self):
        self.set_forge_pause(True)
        real_open = open

        def fake_open(path, *args, **kwargs):
            if os.path.abspath(str(path)) == os.path.abspath(self.marker):
                raise PermissionError('denied')
            return real_open(path, *args, **kwargs)

        with mock.patch('builtins.open', side_effect=fake_open):
            self.assertIsNone(self.call())
        self.assertFalse(os.path.exists(self.state))

    def test_helper_agent_gets_nothing_even_with_marker(self):
        self.set_forge_pause(True)
        self.assertIsNone(self.call('UserPromptSubmit', agent_id='helper-1'))
        self.assertFalse(os.path.exists(self.state))

    def test_unrelated_event_gets_nothing(self):
        self.set_forge_pause(True)
        self.assertIsNone(self.call('SessionStart'))

    def test_main_prints_one_json_line_for_a_new_pause(self):
        self.set_forge_pause(True)
        first = self.run_script(json.dumps({'hook_event_name': 'PostToolUse', 'session_id': 'sess-2'}))
        self.assertEqual(first.returncode, 0)
        lines = [l for l in first.stdout.splitlines() if l.strip()]
        self.assertEqual(len(lines), 1)
        out = json.loads(lines[0])['hookSpecificOutput']
        self.assertEqual(out['hookEventName'], 'PostToolUse')
        self.assertIn('hold builds', out['additionalContext'])
        second = self.run_script(json.dumps({'hook_event_name': 'PostToolUse', 'session_id': 'sess-2'}))
        self.assertEqual(second.returncode, 0)
        self.assertEqual(second.stdout.strip(), '')

    def test_earliest_start_wins_across_both_sources(self):
        self.set_forge_pause(True)
        node = os.path.join(self.tmp, 'node-pause')
        with open(node, 'w') as f:
            f.write('paused')
        early, late = 1700000000, 1800000000
        os.utime(self.marker, (early, early))
        os.utime(node, (late, late))
        with mock.patch.dict(os.environ, {'PIPELINE_NODE_PAUSE_MARKER': node}):
            event, message = self.call('PostToolUse')
        self.assertEqual(event, 'PostToolUse')
        expected = datetime.datetime.fromtimestamp(early).strftime('%H:%M on %Y-%m-%d')
        self.assertEqual(message, 'Picture run on since {}: hold builds, tests and merges.'.format(expected))

    def test_hold_line_gives_the_exact_start_time(self):
        self.set_forge_pause(True)
        start = 1750000000
        os.utime(self.marker, (start, start))
        event, message = self.call('UserPromptSubmit')
        self.assertEqual(event, 'UserPromptSubmit')
        expected = datetime.datetime.fromtimestamp(start).strftime('%H:%M on %Y-%m-%d')
        self.assertEqual(message, 'Picture run on since {}: hold builds, tests and merges.'.format(expected))

    def test_unreadable_marker_after_announcement_is_not_an_end(self):
        self.set_forge_pause(True)
        self.assertIn('Picture run on since', self.call()[1])
        record = pph.record_path('sess-1')
        self.assertTrue(os.path.exists(record))
        real_open = open

        def fake_open(path, *args, **kwargs):
            if os.path.abspath(str(path)) == os.path.abspath(self.marker):
                raise PermissionError('denied')
            return real_open(path, *args, **kwargs)

        with mock.patch('builtins.open', side_effect=fake_open):
            self.assertIsNone(self.call('PostToolUse'))
        self.assertTrue(os.path.exists(record))
        self.set_forge_pause(False)
        self.assertEqual(self.call('PostToolUse')[1], 'Picture run is over: builds, tests and merges may resume.')
        self.assertFalse(os.path.exists(record))

    def test_bad_stdin_gives_no_output_and_exit_zero(self):
        self.set_forge_pause(True)
        result = self.run_script('not json')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), '')


if __name__ == '__main__':
    unittest.main()
