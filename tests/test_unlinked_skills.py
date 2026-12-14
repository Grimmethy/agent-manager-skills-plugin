"""Tests for scripts/unlinked_skills.py: the session start check that names skills which exist only on this machine."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'unlinked_skills.py')
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import unlinked_skills as us  # noqa: E402


class UnlinkedSkillsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = os.path.join(self.tmp.name, 'skills')
        os.makedirs(self.root)
        before = os.environ.get('CLAUDE_SKILLS_DIR')
        self.addCleanup(lambda: os.environ.pop('CLAUDE_SKILLS_DIR', None) if before is None else os.environ.__setitem__('CLAUDE_SKILLS_DIR', before))
        os.environ['CLAUDE_SKILLS_DIR'] = self.root

    def skill(self, name, text='---\nname: x\n---\n', base=None):
        folder = os.path.join(base or self.root, name)
        os.makedirs(folder)
        if text is not None:
            with open(os.path.join(folder, 'SKILL.md'), 'w') as f:
                f.write(text)
        return folder

    def hook(self, source='startup', raw=None):
        out = io.StringIO()
        self.assertEqual(us.main(io.StringIO(json.dumps({'source': source}) if raw is None else raw), out), 0)
        return json.loads(out.getvalue())['hookSpecificOutput'] if out.getvalue() else None

    def test_a_plain_skill_folder_is_named_and_a_link_is_not(self):
        self.skill('only-here')
        os.symlink(self.skill('in-repo', base=self.tmp.name), os.path.join(self.root, 'in-repo'))
        said = self.hook()
        self.assertEqual(said['hookEventName'], 'SessionStart')
        self.assertIn(': only-here. ', said['additionalContext'])
        self.assertNotIn('in-repo', said['additionalContext'])

    def test_private_skills_and_folders_without_a_skill_file_are_not_named(self):
        self.skill('secret', '---\nname: secret\nprivate: true\n---\nbody\n')
        self.skill('synced', None)
        with open(os.path.join(self.root, 'loose.txt'), 'w') as f:
            f.write('x')
        self.assertIsNone(self.hook())

    def test_private_counts_only_in_the_front_matter(self):
        self.skill('talks-about-it', '---\nname: t\n---\nA private skill says:\nprivate: true\n')
        self.skill('not-private', '---\nname: n\nprivate: false\n---\n')
        self.assertIn(': not-private, talks-about-it. ', self.hook('clear')['additionalContext'])

    def test_a_resume_or_compaction_says_nothing(self):
        self.skill('only-here')
        for source in ('resume', 'compact'):
            self.assertIsNone(self.hook(source), source)

    def test_bad_input_and_a_missing_folder_are_silent_and_exit_0(self):
        self.skill('only-here')
        for raw in ('not json', '[]'):
            self.assertIsNone(self.hook(raw=raw), raw)
        os.environ['CLAUDE_SKILLS_DIR'] = os.path.join(self.tmp.name, 'nope')
        self.assertIsNone(self.hook())

    def test_the_script_runs_as_the_hook_runs_it(self):
        self.skill('only-here')
        r = subprocess.run([sys.executable, SCRIPT], input='{"source": "startup"}', capture_output=True, text=True, env=dict(os.environ))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('only-here', json.loads(r.stdout)['hookSpecificOutput']['additionalContext'])

    def test_skill_builder_documents_the_hook(self):
        with open(os.path.join(HERE, '..', 'skills', 'skill-builder', 'SKILL.md'), encoding='utf-8') as f:
            self.assertIn('unlinked_skills.py', f.read())


if __name__ == '__main__':
    unittest.main()
