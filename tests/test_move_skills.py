"""Tests for scripts/move_skills.py (standard library only: python3 -m unittest discover -s tests).

Everything happens in a temporary folder: a fake skills folder, a fake repo and a temporary rules file. Fixture values a rule must
catch are built at run time from pieces, so this file passes the push check itself.
"""
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import move_skills  # noqa: E402

AT = '@'
EMAIL = 'carol' + AT + 'example.com'
RULES = "[rules]\nemail = ['[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)*\\.[A-Za-z]{2,}']\n[names]\nclients = ['Zebrafin']\n"


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='move-skills-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.src = self.tmp / 'home' / '.claude' / 'skills'
        self.repo = self.tmp / 'repo'
        self.repo.mkdir()
        self.rules = self.tmp / 'rules.toml'
        self.rules.write_text(RULES)
        self.lines = []

    def skill(self, name, files):
        for rel, content in files.items():
            p = self.src / name / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes(content) if isinstance(content, bytes) else p.write_text(content)

    def run_step(self, *argv):
        self.lines = []
        return move_skills.main([*argv, '--from', str(self.src), '--repo', str(self.repo), '--rules', str(self.rules)], log=self.lines.append, today='2026-12-09')

    def tree(self, folder):
        return sorted(str(p.relative_to(folder)) for p in Path(folder).rglob('*') if p.is_file())


class CopyTest(Base):
    def test_copy_takes_clean_skills_with_exclusions(self):
        self.skill('alpha', {'SKILL.md': 'use {REPOS}', 'scripts/run.py': 'print(1)', 'SKILL.md.bak-2026': 'old', 'old.bak/x.md': 'x',
                             'scripts/__pycache__/run.pyc': b'\0x', 'img.png': b'\0' + EMAIL.encode()})
        self.assertEqual(self.run_step('copy'), 0, self.lines)
        self.assertEqual(self.tree(self.repo / 'skills' / 'alpha'), ['SKILL.md', 'img.png', 'scripts/run.py'])

    def test_skill_with_a_hit_is_skipped_and_listed_even_in_a_file_name(self):
        self.skill('clean', {'SKILL.md': 'ok'})
        self.skill('leaky', {'SKILL.md': f'line\nmail {EMAIL}', 'notes/Zebrafin.md': 'x'})
        self.assertEqual(self.run_step('copy'), 1)
        self.assertTrue((self.repo / 'skills' / 'clean' / 'SKILL.md').exists())
        self.assertFalse((self.repo / 'skills' / 'leaky').exists())
        text = '\n'.join(self.lines)
        self.assertIn('leaky: SKIPPED, 2 privacy hit(s)', text)
        self.assertIn('SKILL.md:2: [email]', text)
        self.assertIn('notes/Zebrafin.md:1: [clients]', text)

    def test_never_takes_dot_folders_synced_or_bak_skills(self):
        self.skill('.trash', {'x/SKILL.md': 'x'})
        self.skill('synced', {'SKILL.md': 'x'})
        self.skill('beta.bak-1', {'SKILL.md': 'x'})
        self.skill('beta', {'SKILL.md': 'x'})
        self.assertEqual(self.run_step('copy'), 0)
        self.assertEqual(os.listdir(self.repo / 'skills'), ['beta'])
        self.assertEqual(self.run_step('copy', 'synced'), 1)

    def test_copy_replaces_an_old_repo_copy_and_dry_run_changes_nothing(self):
        self.skill('alpha', {'SKILL.md': 'new'})
        (self.repo / 'skills' / 'alpha').mkdir(parents=True)
        (self.repo / 'skills' / 'alpha' / 'gone.md').write_text('old')
        self.assertEqual(self.run_step('copy', '--dry-run'), 0)
        self.assertEqual(self.tree(self.repo / 'skills' / 'alpha'), ['gone.md'])
        self.assertEqual(self.run_step('copy'), 0)
        self.assertEqual(self.tree(self.repo / 'skills' / 'alpha'), ['SKILL.md'])

    def test_options_may_come_before_the_names(self):
        self.skill('alpha', {'SKILL.md': 'x'})
        self.skill('beta', {'SKILL.md': 'x'})
        self.assertEqual(self.run_step('copy', '--dry-run', 'alpha'), 0)
        self.assertEqual(self.lines, [f"alpha: would copy 1 file(s) to {self.repo / 'skills' / 'alpha'}"])
        self.assertFalse((self.repo / 'skills').exists())

    def test_unreadable_rules_exit_2(self):
        self.skill('alpha', {'SKILL.md': 'x'})
        self.rules.unlink()
        self.assertEqual(self.run_step('copy'), 2)
        self.assertFalse((self.repo / 'skills').exists())


class LinkTest(Base):
    def test_link_replaces_an_identical_folder_and_keeps_a_backup_then_is_idempotent(self):
        self.skill('alpha', {'SKILL.md': 'same', 'SKILL.md.bak-1': 'ignored'})
        self.assertEqual(self.run_step('copy'), 0)
        self.assertEqual(self.run_step('link', '--dry-run'), 0)
        self.assertFalse((self.src / 'alpha').is_symlink())
        self.assertEqual(self.run_step('link'), 0, self.lines)
        live = self.src / 'alpha'
        self.assertTrue(live.is_symlink())
        self.assertEqual(Path(os.path.realpath(live)), (self.repo / 'skills' / 'alpha').resolve())
        self.assertEqual((live / 'SKILL.md').read_text(), 'same')
        backup = self.src.parent / 'skills-backup' / '2026-12-09' / 'alpha'
        self.assertEqual(self.tree(backup), ['SKILL.md', 'SKILL.md.bak-1'])
        self.assertEqual(self.run_step('link'), 0)
        self.assertIn('already linked', self.lines[0])

    def test_link_refuses_a_folder_that_differs_from_the_repo_copy(self):
        self.skill('alpha', {'SKILL.md': 'v1'})
        self.assertEqual(self.run_step('copy'), 0)
        (self.src / 'alpha' / 'SKILL.md').write_text('v2 edited after the copy')
        (self.src / 'alpha' / 'extra.md').write_text('new')
        self.assertEqual(self.run_step('link'), 1)
        self.assertIn('differ: SKILL.md', self.lines[0].replace('extra.md, ', ''))
        self.assertIn('extra.md', self.lines[0])
        self.assertFalse((self.src / 'alpha').is_symlink())

    def test_link_refuses_without_a_repo_copy_or_a_foreign_link(self):
        self.skill('alpha', {'SKILL.md': 'x'})
        self.assertEqual(self.run_step('link', 'alpha'), 1)
        self.assertIn('the repo has no skills/alpha', self.lines[0])
        elsewhere = self.tmp / 'elsewhere'
        elsewhere.mkdir()
        (self.src / 'beta').symlink_to(elsewhere)
        (self.repo / 'skills' / 'beta').mkdir(parents=True)
        self.assertEqual(self.run_step('link', 'beta'), 1)
        self.assertIn('not to the repo copy', self.lines[0])

    def test_link_refuses_when_the_backup_already_exists(self):
        self.skill('alpha', {'SKILL.md': 'x'})
        self.assertEqual(self.run_step('copy'), 0)
        (self.src.parent / 'skills-backup' / '2026-12-09' / 'alpha').mkdir(parents=True)
        self.assertEqual(self.run_step('link'), 1)
        self.assertIn('backup', self.lines[0])
        self.assertFalse((self.src / 'alpha').is_symlink())


class LinkClaudeMdTest(Base):
    def test_links_once_keeps_the_old_file_and_refuses_without_a_repo_copy(self):
        live = self.src.parent / 'CLAUDE.md'
        self.src.mkdir(parents=True, exist_ok=True)
        live.write_text('old rules')
        self.assertEqual(self.run_step('link-claude-md'), 1)
        self.assertIn('no claude-md/CLAUDE.md', self.lines[0])
        (self.repo / 'claude-md').mkdir()
        (self.repo / 'claude-md' / 'CLAUDE.md').write_text('shared rules')
        self.assertEqual(self.run_step('link-claude-md', '--dry-run'), 0)
        self.assertFalse(live.is_symlink())
        self.assertEqual(self.run_step('link-claude-md'), 0, self.lines)
        self.assertTrue(live.is_symlink())
        self.assertEqual(live.read_text(), 'shared rules')
        self.assertEqual((self.src.parent / 'skills-backup' / '2026-12-09' / 'CLAUDE.md').read_text(), 'old rules')
        self.assertEqual(self.run_step('link-claude-md'), 0)
        self.assertIn('already linked', self.lines[0])

    def test_refuses_when_the_backup_exists(self):
        self.src.mkdir(parents=True, exist_ok=True)
        (self.src.parent / 'CLAUDE.md').write_text('old')
        (self.repo / 'claude-md').mkdir()
        (self.repo / 'claude-md' / 'CLAUDE.md').write_text('shared')
        (self.src.parent / 'skills-backup' / '2026-12-09').mkdir(parents=True)
        (self.src.parent / 'skills-backup' / '2026-12-09' / 'CLAUDE.md').write_text('earlier')
        self.assertEqual(self.run_step('link-claude-md'), 1)
        self.assertFalse((self.src.parent / 'CLAUDE.md').is_symlink())


if __name__ == '__main__':
    unittest.main()
