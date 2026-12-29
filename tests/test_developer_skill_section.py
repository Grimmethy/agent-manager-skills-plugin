"""FF-6: the Developer role page has a per-entry section naming its reporting line.

Run:  python3 -m unittest tests.test_developer_skill_section

The real-file tests guard skills/developer/SKILL.md. The mutant tests apply one
in-memory change to the real page text and assert the matching predicate turns
false. Nothing is written to disk.
"""
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / 'skills'
PAGE_PATH = SKILLS / 'developer' / 'SKILL.md'

HEADING = 'Per-Entry Work'
SINGLE_ENTRY = 'one Feature Forge entry'
NO_CROSS_ENTRY = 'never touches another entry'
REPORTING_LINE = 'Reports to: Dev Manager (role id `dev-manager`)'


def section(page, heading):
    """Return the body of a `## heading` block (heading line excluded)."""
    parts = page.split('\n## ')
    for part in parts:
        if part.startswith(heading):
            return part
    return ''


def has_per_entry(page):
    return bool(section(page, HEADING))


def names_single_entry(page):
    return SINGLE_ENTRY in section(page, HEADING)


def names_reporting_line(page):
    return REPORTING_LINE in page


def mentions_no_cross_entry(page):
    return NO_CROSS_ENTRY in section(page, HEADING)


def read_page():
    return PAGE_PATH.read_text()


class DeveloperPerEntryTest(unittest.TestCase):
    REPORTING_LINE = REPORTING_LINE

    # ----- real-file tests: must pass on the current page -----

    def test_developer_page_has_per_entry_section(self):
        page = read_page()
        per_entry = section(page, HEADING)
        self.assertTrue(
            per_entry,
            "skills/developer/SKILL.md must contain a '## Per-Entry Work' section"
        )

    def test_per_entry_section_names_single_entry(self):
        page = read_page()
        per_entry = section(page, HEADING)
        self.assertIn(
            SINGLE_ENTRY,
            per_entry,
            "Per-Entry Work must describe one Developer carries one entry"
        )

    def test_per_entry_section_names_reporting_line(self):
        page = read_page()
        self.assertIn(
            self.REPORTING_LINE,
            page,
            f"skills/developer/SKILL.md must contain the line: {self.REPORTING_LINE}"
        )

    def test_per_entry_section_mentions_no_cross_entry(self):
        page = read_page()
        per_entry = section(page, HEADING)
        self.assertIn(
            NO_CROSS_ENTRY,
            per_entry,
            "Per-Entry Work must state the Developer never touches another entry"
        )

    # ----- mutant tests: each in-memory change must flip its predicate -----

    def _assert_mutant(self, predicate, mutated_page_fn, original):
        """Guards: the original passes, the mutation changes the text, and the
        mutated text fails the predicate."""
        self.assertTrue(predicate(original), "unmutated page must pass the predicate")
        mutated = mutated_page_fn(original)
        self.assertNotEqual(mutated, original, "mutation must change the page text")
        self.assertFalse(predicate(mutated), "mutated page must fail the predicate")

    def test_m1_renamed_heading_is_reported(self):
        # M1: heading renamed from 'Per-Entry Work' to 'Per Entry Work'
        page = read_page()
        self._assert_mutant(
            has_per_entry,
            lambda p: p.replace('## ' + HEADING, '## Per Entry Work'),
            page,
        )

    def test_m2_removed_single_entry_phrase_is_reported(self):
        # M2: 'one Feature Forge entry' removed from the page
        page = read_page()
        self._assert_mutant(
            names_single_entry,
            lambda p: p.replace(SINGLE_ENTRY, ''),
            page,
        )

    def test_m3_removed_cross_entry_phrase_is_reported(self):
        # M3: 'never touches another entry' removed from the page
        page = read_page()
        self._assert_mutant(
            mentions_no_cross_entry,
            lambda p: p.replace(NO_CROSS_ENTRY, ''),
            page,
        )

    def test_m4_removed_reporting_line_is_reported(self):
        # M4: the reporting line removed from the page
        page = read_page()
        self._assert_mutant(
            names_reporting_line,
            lambda p: p.replace(REPORTING_LINE, ''),
            page,
        )

    def test_m5_single_entry_phrase_outside_section_is_not_enough(self):
        # M5: the phrase is removed from the Per-Entry body and reappended
        # under an unrelated heading. The check must stay bound to the section.
        page = read_page()

        def mutate(p):
            stripped = p.replace(SINGLE_ENTRY, '')
            return stripped + '\n## Other\n\n' + SINGLE_ENTRY + '\n'

        self._assert_mutant(names_single_entry, mutate, page)


if __name__ == '__main__':
    unittest.main()
