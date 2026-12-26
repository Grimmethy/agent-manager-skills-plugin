"""FF-6: the Developer role page has a per-entry section naming its reporting line.

Run:  python3 -m unittest tests.test_developer_skill_section
"""
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / 'skills'


def section(page, heading):
    """Return the body of a `## heading` block (heading line excluded)."""
    parts = page.split('\n## ')
    for part in parts:
        if part.startswith(heading):
            return part
    return ''


class DeveloperPerEntryTest(unittest.TestCase):
    REPORTING_LINE = 'Reports to: Dev Manager (role id `dev-manager`)'

    def test_developer_page_has_per_entry_section(self):
        page = (SKILLS / 'developer' / 'SKILL.md').read_text()
        per_entry = section(page, 'Per-Entry Work')
        self.assertTrue(
            per_entry,
            "skills/developer/SKILL.md must contain a '## Per-Entry Work' section"
        )

    def test_per_entry_section_names_single_entry(self):
        page = (SKILLS / 'developer' / 'SKILL.md').read_text()
        per_entry = section(page, 'Per-Entry Work')
        self.assertIn(
            'one Feature Forge entry',
            per_entry,
            "Per-Entry Work must describe one Developer carries one entry"
        )

    def test_per_entry_section_names_reporting_line(self):
        page = (SKILLS / 'developer' / 'SKILL.md').read_text()
        self.assertIn(
            self.REPORTING_LINE,
            page,
            f"skills/developer/SKILL.md must contain the line: {self.REPORTING_LINE}"
        )

    def test_per_entry_section_mentions_no_cross_entry(self):
        page = (SKILLS / 'developer' / 'SKILL.md').read_text()
        per_entry = section(page, 'Per-Entry Work')
        self.assertIn(
            'never touches another entry',
            per_entry,
            "Per-Entry Work must state the Developer never touches another entry"
        )


if __name__ == '__main__':
    unittest.main()
