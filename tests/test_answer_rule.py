"""The answer-it-and-cite-it rule is written in the two pages a question lane reads (python3 -m unittest discover -s tests)."""
import unittest
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent / 'skills'


def section(page, heading):
    parts = page.split('\n## ')
    for part in parts:
        if part.startswith(heading):
            return part
    return ''


class AnswerRuleTest(unittest.TestCase):
    def test_dev_manager_page_says_to_answer_and_cite(self):
        page = (SKILLS / 'dev-manager' / 'SKILL.md').read_text()
        decides = section(page, 'What the Dev Manager decides alone')
        self.assertIn('ANSWER it and cite it', decides)
        self.assertIn('Pass a question up only when nothing in the pages settles it', decides)
        self.assertIn('P-2', decides)

    def test_ceo_section_the_worker_reads_says_to_answer_and_cite(self):
        page = (SKILLS / 'ceo' / 'SKILL.md').read_text()
        decides = section(page, 'How the owner decides')
        self.assertIn('answer it and cite it', decides)
        self.assertIn('the basis starts with the principle number', decides)


if __name__ == '__main__':
    unittest.main()
