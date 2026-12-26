"""Checks the wiki-index blocks in docs/index/*.md.

The real pages are only read. Mutation checks run on a copy in a temp dir.
"""
import os
import re
import shutil
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'docs', 'index'))
START = '<!-- wiki-index:start -->'
END = '<!-- wiki-index:end -->'
LINK = re.compile(r'\[\[doc/index/([^|\]]+)(?:\|[^\]]*)?\]\]')
PRIOR_ART = [
    'agent-manager-skills-plugin-skills-prior-art-use.md',
    'agent-manager-skills-plugin-skills-prior-art-use-logs.md',
    'agent-manager-skills-plugin-skills-prior-art-use-scripts.md',
]


def marked_pages(docs):
    found = []
    for name in sorted(os.listdir(docs)):
        if not name.endswith('.md'):
            continue
        with open(os.path.join(docs, name), encoding='utf-8') as fh:
            if START in fh.read():
                found.append(name)
    return found


def page_problems(docs, name):
    path = os.path.join(docs, name)
    if not os.path.exists(path):
        return ['%s: page is missing' % name]
    with open(path, encoding='utf-8') as fh:
        lines = fh.read().splitlines()
    starts = [i for i, line in enumerate(lines) if line.strip() == START]
    ends = [i for i, line in enumerate(lines) if line.strip() == END]
    problems = []
    if len(starts) != 1:
        problems.append('%s: %d start markers, expected 1' % (name, len(starts)))
    if len(ends) != 1:
        problems.append('%s: %d end markers, expected 1' % (name, len(ends)))
    if problems:
        return problems
    if starts[0] != 2:
        problems.append('%s: start marker on line %d, expected line 3' % (name, starts[0] + 1))
    if ends[0] <= starts[0]:
        problems.append('%s: end marker is before start marker' % name)
        return problems
    block = '\n'.join(lines[starts[0]:ends[0] + 1])
    for target in LINK.findall(block):
        if not os.path.exists(os.path.join(docs, target + '.md')):
            problems.append('%s: link to missing doc/index/%s' % (name, target))
    return problems


class RealPages(unittest.TestCase):
    def test_marked_pages_exist(self):
        self.assertGreater(len(marked_pages(DOCS)), 0)

    def test_prior_art_pages_are_well_formed(self):
        for name in PRIOR_ART:
            with self.subTest(page=name):
                self.assertEqual(page_problems(DOCS, name), [])

    def test_every_marked_page_is_well_formed(self):
        for name in marked_pages(DOCS):
            with self.subTest(page=name):
                self.assertEqual(page_problems(DOCS, name), [])


class Mutations(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.docs = os.path.join(self.tmp, 'index')
        shutil.copytree(DOCS, self.docs)
        self.page = os.path.join(self.docs, PRIOR_ART[0])

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def mutate(self, old, new):
        with open(self.page, encoding='utf-8') as fh:
            text = fh.read()
        self.assertIn(old, text)
        with open(self.page, 'w', encoding='utf-8') as fh:
            fh.write(text.replace(old, new, 1))

    def test_unmutated_copy_passes(self):
        self.assertEqual(page_problems(self.docs, PRIOR_ART[0]), [])

    def test_removed_start_marker_fails(self):
        self.mutate(START, '')
        self.assertNotEqual(page_problems(self.docs, PRIOR_ART[0]), [])

    def test_removed_end_marker_fails(self):
        self.mutate(END, '')
        self.assertNotEqual(page_problems(self.docs, PRIOR_ART[0]), [])

    def test_link_to_missing_page_fails(self):
        self.mutate('[[doc/index/agent-manager-skills-plugin|',
                    '[[doc/index/no-such-page|')
        self.assertNotEqual(page_problems(self.docs, PRIOR_ART[0]), [])


if __name__ == '__main__':
    unittest.main()
