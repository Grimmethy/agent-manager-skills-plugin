"""Tests for scripts/check_skill.py (python3 -m unittest discover -s tests, or python -m pytest tests/).

Fixture roots are passed by flag or environment variable; no real machine location is read.
"""
import io
import os
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import check_skill  # noqa: E402

FIX = ROOT / 'tests' / 'fixtures'
FORGE = str(FIX / 'forge')
QUEUES = str(FIX / 'queues')
NO_CONFIG = {'SKILLS_CONFIG': str(FIX / 'no-such-config.toml')}


def run(skill, *flags, env=None):
    out = io.StringIO()
    with redirect_stdout(out):
        code = check_skill.main([str(FIX / skill), *flags], env=NO_CONFIG if env is None else env)
    return code, out.getvalue()


class CheckSkillTest(unittest.TestCase):
    def test_clean_skill_exits_0(self):
        code, out = run('clean_skill', '--forge-root', FORGE, '--queues-root', QUEUES)
        self.assertEqual((code, out), (0, ''))

    def test_gap_skill_lists_gaps(self):
        code, out = run('gap_skill', '--forge-root', FORGE, '--queues-root', QUEUES)
        self.assertEqual(code, 1)
        self.assertIn('gap: step 1 unpointered', out)
        self.assertIn('Automated missing', out)
        self.assertIn('sections out of order', out)

    def test_merged_pointer_is_trim_due(self):
        code, out = run('trim_skill', '--forge-root', FORGE, '--queues-root', QUEUES)
        self.assertEqual(code, 1)
        self.assertIn('trim due: step 1 (task-merged-1 merged)', out)

    def test_done_unmerged_pointer_is_not_trim_due(self):
        code, out = run('unmerged_skill', '--forge-root', FORGE, '--queues-root', QUEUES)
        self.assertEqual((code, out), (0, ''))

    def test_open_task_prints_nothing(self):
        code, out = run('trim_skill', '--forge-root', FORGE, '--queues-root', QUEUES)
        self.assertNotIn('step 2', out)

    def test_env_vars_supply_roots(self):
        env = dict(NO_CONFIG, SKILL_CHECK_FORGE_ROOT=FORGE, SKILL_CHECK_QUEUES_ROOT=QUEUES)
        code, out = run('trim_skill', env=env)
        self.assertEqual(code, 1)
        self.assertIn('trim due: step 1', out)

    def test_no_root_is_a_gap(self):
        code, out = run('trim_skill')
        self.assertEqual(code, 1)
        self.assertIn('cannot resolve pointer for step 1: feature-forge root not configured', out)

    def test_missing_checklist_is_a_gap(self):
        gaps, trims = check_skill.check(str(FIX / 'trim_skill'), str(FIX / 'nowhere'), QUEUES)
        self.assertTrue(any('checklist for example-slug not found' in g for g in gaps))
        self.assertEqual(trims, [])

    def test_script_names_no_machine_path(self):
        text = (ROOT / 'scripts' / 'check_skill.py').read_text()
        for bad in ('/' + 'media/', '/' + 'home/'):
            self.assertNotIn(bad, text)


if __name__ == '__main__':
    unittest.main()
