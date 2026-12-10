"""Tests for scripts/compact_skill_update.py: the SessionStart (compact) hook that makes a session update its skills first after a context compaction."""
import io
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'compact_skill_update.py')
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import compact_skill_update as csu  # noqa: E402


def run(stdin_text):
    out = io.StringIO()
    code = csu.main(io.StringIO(stdin_text), out)
    return code, out.getvalue()


class CompactSkillUpdateTest(unittest.TestCase):
    def test_a_compaction_injects_the_skill_update_step_with_the_transcript_path(self):
        code, out = run(json.dumps({'session_id': 'abc', 'transcript_path': '/transcripts/x/abc.jsonl', 'source': 'compact'}))
        self.assertEqual(code, 0)
        hso = json.loads(out)['hookSpecificOutput']
        self.assertEqual(hso['hookEventName'], 'SessionStart')
        text = hso['additionalContext']
        self.assertIn('Before you resume the task, do the skill update first', text)
        self.assertIn('skill-builder', text)
        self.assertIn('2a. After a context compaction', text)
        self.assertIn('skill_commit.py', text)
        self.assertIn('/transcripts/x/abc.jsonl', text)
        self.assertIn('session abc', text)

    def test_bad_or_empty_input_still_injects_the_step_without_a_path(self):
        for stdin in ('', 'not json', '[]', '{}'):
            code, out = run(stdin)
            self.assertEqual(code, 0, stdin)
            text = json.loads(out)['hookSpecificOutput']['additionalContext']
            self.assertIn('do the skill update first', text)
            self.assertNotIn('transcript from before', text)

    def test_any_other_session_start_gets_nothing(self):
        for source in ('startup', 'resume', 'clear'):
            code, out = run(json.dumps({'source': source, 'transcript_path': '/t'}))
            self.assertEqual((code, out), (0, ''), source)

    def test_the_script_runs_as_the_hook_runs_it_and_always_exits_0(self):
        r = subprocess.run([sys.executable, SCRIPT], input=json.dumps({'source': 'compact', 'transcript_path': '/t.jsonl'}), capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('/t.jsonl', json.loads(r.stdout)['hookSpecificOutput']['additionalContext'])
        r = subprocess.run([sys.executable, SCRIPT], input='\x00garbage', capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)

    def test_skill_builder_has_the_section_the_hook_names(self):
        text = open(os.path.join(HERE, '..', 'skills', 'skill-builder', 'SKILL.md'), encoding='utf-8').read()
        self.assertIn('## 2a. After a context compaction', text)
        self.assertIn('compact_skill_update.py', text)


if __name__ == '__main__':
    unittest.main()
