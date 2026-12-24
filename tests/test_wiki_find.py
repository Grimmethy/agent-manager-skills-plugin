"""wiki_find.py: looks files up in a made-up wiki index."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'scripts'))
import wiki_find  # noqa: E402


class WikiFind(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name)
        self.index, self.repos, am = base / 'index', base / 'repos', base / 'am'
        self.put('alpha', {'src/lane-picker.js': 'Chooses the next lane.', 'src/lane-picker.test.js': 'Tests lane choice.',
                           'docs/notes.md': 'Notes about the lane picker.'})
        self.put('beta', {'run.py': 'Starts a worker lane.'})
        self.put('exports', None)
        (self.index / 'machines').mkdir()
        page = self.index / 'alpha' / 'pages' / 'docs' / 'index'
        page.mkdir(parents=True)
        (page / 'alpha.md').write_text('# alpha: repo map\n\n- [[doc/x|zebrafish]] -- 2 files\n')
        (self.index / 'system-index.md').write_text('# System index\n- [[doc/index/alpha|alpha]]\n')
        am.mkdir()
        (am / 'projects.json').write_text(json.dumps([{'repoRoot': '/elsewhere/beta'}]))
        config = base / 'config.toml'
        config.write_text(f'[placeholders]\nREPOS = "{self.repos}"\nAM_REPO = "{am}"\n')
        saved = {k: os.environ.get(k) for k in ('SKILLS_CONFIG', 'WIKI_INDEX_DIR')}
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in saved.items()])
        os.environ.update(SKILLS_CONFIG=str(config), WIKI_INDEX_DIR=str(self.index))

    def put(self, repo, files):
        folder = self.index / repo
        folder.mkdir(parents=True)
        if files is not None:
            (folder / 'descriptions.json').write_text(json.dumps({p: {'sha': 'x', 'line': line} for p, line in files.items()}))

    def find(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        code = wiki_find.main(list(argv), out, err)
        return code, out.getvalue().splitlines(), err.getvalue()

    def test_every_word_must_match_and_the_named_file_comes_first(self):
        code, lines, _ = self.find('Lane', 'picker')
        self.assertEqual(code, 0)
        self.assertEqual(lines[0], f'{self.repos}/alpha/src/lane-picker.js -- Chooses the next lane.')
        self.assertEqual([line.split(' -- ')[0].rsplit('/', 1)[1] for line in lines],
                         ['lane-picker.js', 'lane-picker.test.js', 'notes.md'])

    def test_repo_path_comes_from_the_project_list(self):
        self.assertEqual(self.find('worker')[1], ['/elsewhere/beta/run.py -- Starts a worker lane.'])

    def test_repo_any_and_limit(self):
        self.assertEqual(len(self.find('lane', '--repo', 'beta')[1]), 1)
        self.assertEqual(self.find('worker', 'notes')[0], 1)
        self.assertEqual(len(self.find('--any', 'worker', 'notes')[1]), 2)
        lines = self.find('lane', '-n', '1')[1]
        self.assertEqual(len(lines), 2)
        self.assertIn('3 more', lines[1])

    def test_pages_are_searched_when_no_file_matches(self):
        code, lines, _ = self.find('zebrafish')
        self.assertEqual(code, 0)
        self.assertEqual(lines, [f'{self.index}/alpha/pages/docs/index/alpha.md: - [[doc/x|zebrafish]] -- 2 files'])
        self.assertTrue(any('system-index.md' in line for line in self.find('alpha', '--pages')[1]))

    def test_nothing_found_and_no_index(self):
        code, lines, err = self.find('nosuchword')
        self.assertEqual((code, lines), (1, []))
        self.assertIn('git grep', err)
        os.environ['WIKI_INDEX_DIR'] = str(self.index / 'missing')
        self.assertEqual(self.find('lane')[0], 2)

    def test_a_broken_descriptions_file_is_skipped(self):
        (self.index / 'beta' / 'descriptions.json').write_text('{')
        self.assertEqual(self.find('lane', 'chooses')[0], 0)

    def test_a_file_outside_the_repos_is_found_on_its_machine_page(self):
        (self.index / 'machines' / 'laptop.md').write_text('# laptop\n\n- `/opt/tools/thing.py` -- Thing helper\n')
        code, lines, _ = self.find('thing')
        self.assertEqual(code, 0)
        self.assertEqual(lines, ['machine: /opt/tools/thing.py -- Thing helper'])

    def test_without_machine_pages_the_output_is_the_repo_output_plus_the_notice(self):
        os.rmdir(self.index / 'machines')
        code, lines, _ = self.find('lane')
        self.assertEqual(code, 0)
        self.assertEqual(lines, [
            f'{self.repos}/alpha/src/lane-picker.js -- Chooses the next lane.',
            f'{self.repos}/alpha/src/lane-picker.test.js -- Tests lane choice.',
            f'{self.repos}/alpha/docs/notes.md -- Notes about the lane picker.',
            '/elsewhere/beta/run.py -- Starts a worker lane.',
            f'no machine pages under {self.index}',
        ])


if __name__ == '__main__':
    unittest.main()
