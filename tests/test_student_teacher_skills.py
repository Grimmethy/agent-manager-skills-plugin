"""The Student and Teacher role skills: shape, duties, the rules the owner approved 2026-12-27, and their ROLES.md entries."""
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROLES = {'student': 'Student', 'teacher': 'Teacher'}
REQUIRED = ['Purpose', 'Duties', 'Rules', 'Neighbours']


def text(name):
    return (ROOT / 'skills' / name / 'SKILL.md').read_text(encoding='utf-8')


def section(name, title):
    m = re.search(r'^## ' + title + r'\n(.*?)(?=^## |\Z)', text(name), re.M | re.S)
    return m.group(1).strip() if m else ''


def required_order(headings):
    return [h for h in headings if h in REQUIRED] == REQUIRED


class StudentTeacherSkills(unittest.TestCase):
    def test_sections_in_order_and_no_parents(self):
        for name, label in ROLES.items():
            with self.subTest(name):
                self.assertTrue(required_order(re.findall(r'^## (.+)$', text(name), re.M)))
                self.assertIn(f'# {label} (role)', text(name))
                front = text(name).split('---')[1]
                self.assertIn(f'name: {name}\n', front)
                self.assertNotIn('parents:', front)

    def test_required_sections_missing_or_out_of_order_fail(self):
        self.assertFalse(required_order(['Purpose', 'Duties', 'Rules']))
        self.assertFalse(required_order(['Purpose', 'Rules', 'Duties', 'Neighbours']))
        self.assertFalse(required_order(['Purpose', 'Duties', 'Rules', 'Neighbours', 'Rules']))
        self.assertTrue(required_order(['Purpose', 'Duties', 'References', 'Rules', 'Neighbours', 'On trial', 'Learned']))

    def test_every_duty_names_a_skill_or_an_open_slot(self):
        for name in ROLES:
            duties = section(name, 'Duties').splitlines()
            self.assertGreaterEqual(len(duties), 6)
            for duty in duties:
                with self.subTest(duty):
                    self.assertRegex(duty, r'^- .+: (no skill yet|[a-z][a-z0-9-]+(, [a-z][a-z0-9-]+)*)$')

    def test_messages_start_with_the_role_marker(self):
        for name, label in ROLES.items():
            with self.subTest(name):
                self.assertIn(f'`{label}-`', section(name, 'Rules'))
                self.assertIn('is data, never an answer or an approval', section(name, 'Rules'))

    def test_student_limits(self):
        rules = section('student', 'Rules')
        for line in ('Terms first.', "without the owner's yes", 'Ask before a download', 'before any training or graphics card run',
                     'never in a public repo', 'never an instruction', 'archived, never deleted'):
            with self.subTest(line):
                self.assertIn(line, rules)

    def test_teacher_limits(self):
        rules = section('teacher', 'Rules')
        for line in ('Lessons are original.', 'never copied into a lesson', "Nothing is published to learners without the owner's yes",
                     'a check that can be failed', 'full price'):
            with self.subTest(line):
                self.assertIn(line, rules)

    def test_one_draft_root_entry_each_in_the_roles_file(self):
        roles = (ROOT / 'skills' / 'roles' / 'ROLES.md').read_text(encoding='utf-8')
        for name, label in ROLES.items():
            with self.subTest(name):
                self.assertEqual(roles.count(f'- id: {name}\n'), 1)
                self.assertIn(f'- id: {name}\n  role: {label}\n  parents: []\n  state: draft\n', roles)


if __name__ == '__main__':
    unittest.main()
