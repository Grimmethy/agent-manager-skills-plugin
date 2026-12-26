import importlib.util
import unittest
from pathlib import Path

PATH = Path(__file__).resolve().parents[1] / 'skills' / 'prior-art-use' / 'scripts' / 'facts.py'
spec = importlib.util.spec_from_file_location('prior_art_facts', PATH)
facts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(facts)


class FactsTest(unittest.TestCase):
    def test_npm_row_gets_downloads_and_repo_facts(self):
        def fetch(url):
            if 'downloads' in url:
                return {'downloads': 42}
            return {'time': {'modified': '2026-12-01'}, 'repository': {'url': 'git+https://github.com/a/b.git'}}
        row = facts.facts('npm', 'x', fetch=fetch, gh=lambda r: {'stargazers_count': 7, 'asked': r})
        self.assertEqual((row['downloadsWeek'], row['repo'], row['stargazers_count'], row['asked'], row['problems']), (42, 'a/b', 7, 'a/b', []))

    def test_a_failed_read_is_null_and_named(self):
        def fetch(url):
            raise OSError('429')
        row = facts.facts('npm', 'x', fetch=fetch, gh=lambda r: self.fail('no repo is known'))
        self.assertIsNone(row['downloadsWeek'])
        self.assertEqual(len(row['problems']), 2)

    def test_github_name(self):
        self.assertEqual(facts.github_name('ssh://github.com/a/b.c.git'), 'a/b.c')
        self.assertEqual(facts.github_name('https://github.com/a/b/tree/main/x'), 'a/b')
        self.assertIsNone(facts.github_name(None))


if __name__ == '__main__':
    unittest.main()
