"""The Feature Request Handler role page carries its marker rule and its duties, and the rules it cites still exist (python3 -m unittest discover -s tests)."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS = ROOT / 'skills'
PAGE_PATH = SKILLS / 'feature-request-handler' / 'SKILL.md'

FORBIDDEN = ['setInterval', 'setTimeout', 'schedule.every', 'time.sleep', 'cron']


class FeatureRequestHandlerPageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = PAGE_PATH.read_text()

    def test_page_exists_with_parent_developer(self):
        self.assertTrue(PAGE_PATH.exists())
        self.assertIn('parents: developer', self.page)

    def test_marker_rule_is_written(self):
        self.assertIn('hyphen as its first characters', self.page)
        self.assertIn('`Feature-Request-Handler-`', self.page)

    def test_duties_heading_exists(self):
        self.assertIn('\n## Duties\n', self.page)

    def test_duty_search_first_and_update_match(self):
        self.assertIn('Search Feature Forge and the open queues first', self.page)
        self.assertIn('update a match instead of filing (P-14)', self.page)

    def test_duty_sizing_rules(self):
        self.assertIn('one file and one behaviour per piece', self.page)
        self.assertIn('chained deps', self.page)
        self.assertIn('a `Repo` line first', self.page)
        self.assertIn('a `Failure states` line', self.page)

    def test_duty_file_only_through_screen_and_stop(self):
        self.assertIn('only through the Feature Forge screen', self.page)
        self.assertIn('no Grill', self.page)
        self.assertIn('no File unless asked', self.page)

    def test_duty_verify_on_disk(self):
        self.assertIn('Verify on disk after each item', self.page)

    def test_duty_per_request_report(self):
        self.assertIn('what was searched and what matched', self.page)
        self.assertIn('the entry slug and item numbers', self.page)

    def test_duty_reports_go_to_developer(self):
        self.assertIn('Reports go to the Developer', self.page)

    def test_no_timer_or_poll_tokens(self):
        for token in FORBIDDEN:
            self.assertNotIn(token, self.page, token)

    def test_cited_rules_still_exist_in_their_source_skills(self):
        plan_split = (SKILLS / 'plan-split-patterns' / 'SKILL.md').read_text()
        self.assertIn('Sizing before filing', plan_split)
        ff_entry = (SKILLS / 'ff-entry-update' / 'SKILL.md').read_text()
        self.assertIn('Feature Forge', ff_entry)
        self.assertTrue((SKILLS / 'developer' / 'SKILL.md').exists())
        found_p14 = any('P-14' in p.read_text() for p in SKILLS.rglob('SKILL.md'))
        self.assertTrue(found_p14, 'P-14 is not cited anywhere under skills/')


if __name__ == '__main__':
    unittest.main()
