"""Tests for scripts/precompact_skill_update.py: the hook that makes a session update its skills BEFORE a context compaction."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'precompact_skill_update.py')
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import precompact_skill_update as psu  # noqa: E402


def assistant(tokens, model='claude-test'):
    return {'type': 'assistant', 'message': {'model': model, 'usage': {'input_tokens': 10, 'cache_creation_input_tokens': 0, 'cache_read_input_tokens': tokens - 10}}}


def boundary(pre):
    return {'type': 'system', 'subtype': 'compact_boundary', 'compactMetadata': {'trigger': 'auto', 'preTokens': pre}}


class PrecompactSkillUpdateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.state = os.path.join(self.tmp.name, 'state')
        self.transcript = os.path.join(self.tmp.name, 't.jsonl')
        open(self.transcript, 'w').close()
        self.env = {k: os.environ.get(k) for k in ('SKILL_UPDATE_STATE_DIR', 'SKILL_UPDATE_COMPACT_AT', 'SKILL_UPDATE_LEVELS')}
        os.environ['SKILL_UPDATE_STATE_DIR'] = self.state
        os.environ['SKILL_UPDATE_COMPACT_AT'] = '100000'
        os.environ.pop('SKILL_UPDATE_LEVELS', None)

    def tearDown(self):
        for k, v in self.env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        self.tmp.cleanup()

    def add(self, *records):
        with open(self.transcript, 'a') as f:
            for r in records:
                f.write(json.dumps(r) + '\n')

    def hook(self, event='PostToolUse'):
        out = io.StringIO()
        code = psu.main(io.StringIO(json.dumps({'session_id': 's1', 'transcript_path': self.transcript, 'hook_event_name': event})), out)
        self.assertEqual(code, 0)
        return json.loads(out.getvalue())['hookSpecificOutput'] if out.getvalue() else None

    def test_below_the_first_level_says_nothing(self):
        self.add(assistant(69000))
        self.assertIsNone(self.hook())

    def test_fires_once_at_70_then_85_then_95_then_stays_quiet(self):
        self.add(assistant(71000))
        first = self.hook()
        self.assertEqual(first['hookEventName'], 'PostToolUse')
        self.assertIn('Do the skill update NOW, before the compaction', first['additionalContext'])
        self.assertIn('2a. After a context compaction', first['additionalContext'])
        self.assertNotIn('SECOND REMINDER', first['additionalContext'])
        self.add(assistant(75000))
        self.assertIsNone(self.hook())
        self.add(assistant(86000))
        second = self.hook('UserPromptSubmit')
        self.assertEqual(second['hookEventName'], 'UserPromptSubmit')
        self.assertIn('SECOND REMINDER', second['additionalContext'])
        self.assertIn('getting close', second['additionalContext'])
        self.add(assistant(90000))
        self.assertIsNone(self.hook())
        self.add(assistant(95500))
        third = self.hook()['additionalContext']
        self.assertIn('FINAL REMINDER', third)
        self.assertIn('imminent', third)
        self.add(assistant(99000))
        self.assertIsNone(self.hook())

    def test_jumping_past_several_levels_fires_once_with_the_highest(self):
        self.add(assistant(90000))
        text = self.hook()['additionalContext']
        self.assertIn('SECOND REMINDER', text)
        self.add(assistant(92000))
        self.assertIsNone(self.hook())
        self.add(assistant(96000))
        self.assertIn('FINAL REMINDER', self.hook()['additionalContext'])
        self.add(assistant(98000))
        self.assertIsNone(self.hook())

    def test_jumping_straight_past_95_fires_only_the_final_reminder(self):
        self.add(assistant(97000))
        self.assertIn('FINAL REMINDER', self.hook()['additionalContext'])
        self.add(assistant(98000))
        self.assertIsNone(self.hook())

    def test_learns_the_compaction_point_and_a_compaction_starts_a_new_segment(self):
        # default point is 100000; the session really compacts at 400000, so 71000 must no longer fire after it learned that
        self.add(assistant(71000), assistant(390000), boundary(400000), assistant(30000))
        self.assertIsNone(self.hook())  # learned 400000; 30000 is 7.5%
        points = json.load(open(os.path.join(self.state, 'compact-points.json')))
        self.assertEqual(points, {'claude-test': 400000})
        self.add(assistant(281000))
        text = self.hook()['additionalContext']
        self.assertIn('where this session compacts (about 400000)', text)

    def test_a_second_compaction_resets_the_levels(self):
        self.add(assistant(200000))
        self.assertIsNotNone(self.hook())
        self.add(boundary(210000), assistant(20000))
        self.assertIsNone(self.hook())
        self.add(assistant(150000))  # 71% of the learned 210000
        self.assertIsNotNone(self.hook())

    def test_reads_only_new_lines_each_call(self):
        self.add(assistant(10000))
        self.hook()
        st = json.load(open(os.path.join(self.state, 's1.json')))
        self.assertEqual(st['offset'], os.path.getsize(self.transcript))
        with open(self.transcript, 'a') as f:
            f.write(json.dumps(assistant(80000)))  # no newline yet: a line still being written is not read
        self.assertIsNone(self.hook())
        with open(self.transcript, 'a') as f:
            f.write('\n')
        self.assertIsNotNone(self.hook())

    def test_keeps_the_earliest_compaction_point_seen(self):
        # 2026-12-10 session 7c2da030 compacted at 683426 and later at 967190; warning at 70% of the later one would come after the earlier one
        self.add(assistant(600000), boundary(683426), assistant(50000), assistant(900000), boundary(967190), assistant(40000))
        self.hook()
        self.assertEqual(json.load(open(os.path.join(self.state, 'compact-points.json'))), {'claude-test': 683426})

    def test_levels_override(self):
        os.environ['SKILL_UPDATE_LEVELS'] = '0.5'
        self.add(assistant(51000))
        text = self.hook()['additionalContext']
        self.assertNotIn('REMINDER', text)
        os.environ['SKILL_UPDATE_LEVELS'] = '0.5,0.9'
        self.add(assistant(91000))
        self.assertIn('FINAL REMINDER', self.hook()['additionalContext'])

    def test_bad_input_is_silent_and_exits_0(self):
        for stdin in ('', 'not json', '[]', '{}', json.dumps({'session_id': 's', 'transcript_path': '/nope/x.jsonl'})):
            out = io.StringIO()
            self.assertEqual(psu.main(io.StringIO(stdin), out), 0, stdin)
            self.assertEqual(out.getvalue(), '', stdin)

    def test_the_script_runs_as_the_hook_runs_it(self):
        self.add(assistant(80000))
        r = subprocess.run([sys.executable, SCRIPT], input=json.dumps({'session_id': 's2', 'transcript_path': self.transcript, 'hook_event_name': 'PostToolUse'}),
                           capture_output=True, text=True, env=dict(os.environ))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('before the compaction', json.loads(r.stdout)['hookSpecificOutput']['additionalContext'])
        r = subprocess.run([sys.executable, SCRIPT], input='\x00garbage', capture_output=True, text=True)
        self.assertEqual((r.returncode, r.stdout), (0, ''))

    def test_skill_builder_documents_the_hook(self):
        text = open(os.path.join(HERE, '..', 'skills', 'skill-builder', 'SKILL.md'), encoding='utf-8').read()
        self.assertIn('precompact_skill_update.py', text)


if __name__ == '__main__':
    unittest.main()
