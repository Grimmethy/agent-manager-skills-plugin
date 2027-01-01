"""Checks for skills/course-replay-pull/scripts/collect_send_compact.js (step 1 of 5).

Run from the repo root:
    python3 -m unittest tests.test_collect_send_compact
"""
import json
import os
import shutil
import subprocess
import sys
import unittest

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
SKILL = os.path.join(REPO, 'skills', 'course-replay-pull')
SNIPPET = os.path.join(SKILL, 'scripts', 'collect_send_compact.js')
SCRIPTS = os.path.join(REPO, 'scripts')
MACHINE_PREFIXES = ('/home/', '/media/', '/Users/')

sys.path.insert(0, SCRIPTS)
import skill_config  # noqa: E402


class MachinePathTest(unittest.TestCase):
    def test_no_machine_paths_in_skill_directory(self):
        hits = []
        for root, _dirs, files in os.walk(SKILL):
            for name in files:
                path = os.path.join(root, name)
                with open(path, encoding='utf-8', errors='replace') as fh:
                    for n, line in enumerate(fh, 1):
                        for prefix in MACHINE_PREFIXES:
                            if prefix in line:
                                hits.append(f'{path}:{n}: {line.strip()}')
        self.assertEqual(hits, [], 'machine paths found:\n' + '\n'.join(hits))


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class DryRunTest(unittest.TestCase):
    def test_dry_run_exits_zero_without_network(self):
        # The receiver host is unreachable on purpose: a dry run must never reach it.
        result = subprocess.run(
            ['node', SNIPPET, '--dry-run'],
            capture_output=True, text=True, timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn('dry-run: would scroll', result.stdout)
        self.assertNotIn('fetch failed', result.stderr)
        self.assertNotIn('ECONNREFUSED', result.stderr)


class PlaceholderTest(unittest.TestCase):
    def test_render_without_config_keeps_tokens(self):
        with open(SNIPPET, encoding='utf-8') as fh:
            text = fh.read()
        rendered, unknown = skill_config.render(text, {})
        self.assertEqual(rendered, text)
        for name in ('NAME', 'DATE', 'FILE'):
            self.assertIn(name, unknown)
            self.assertIn('{' + name + '}', rendered)


FIXTURE_NAME = 'Fixture Course'
FIXTURE_DATE = '2026-01-02'
FIXTURE_FILE = 'fixture.md'


@unittest.skipUnless(shutil.which('node'), 'node is not installed')
class PageLogicTest(unittest.TestCase):
    # Runs the snippet under node with a stub document and fetch; nothing is sent.
    HEADER = ('# Fixture Replay - Fixture Course '
              '(Zoom replay transcript, pulled 2026-01-02)\n\n')
    # Document order: Carol, Alice, Bob, then a second Alice with the same key.
    ROWS = [
        {'index': '2', 'text': 'Carol\n00:00:20\nLate line', 'top': 200},
        {'index': '1', 'text': 'Alice\n00:00:05\nFirst line', 'top': 100},
        {'index': '3', 'text': 'Bob\nfollowing words', 'top': 300},
        {'index': '1', 'text': 'Alice\n00:00:05\nFirst line', 'top': 400},
    ]
    BODY = ('[00:00:05] Alice: First line\n'
            '[00:00:20] Carol: Late line\n'
            '    (continued) Bob following words\n')

    def _run(self, rows, scrollable=True):
        with open(SNIPPET, encoding='utf-8') as fh:
            text = fh.read()
        text = (text.replace('{NAME}', FIXTURE_NAME)
                    .replace('{DATE}', FIXTURE_DATE)
                    .replace('{FILE}', FIXTURE_FILE))
        container = ('__mk(1000, 200, "auto", null)' if scrollable
                     else '__mk(100, 100, "visible", null)')
        js = (
            'const __fetches = [];\n'
            'const __rows = ' + json.dumps(rows) + ';\n'
            'const __mk = (h, c, ov, parent) => ({scrollHeight: h, clientHeight: c, '
            'overflowY: ov, parentElement: parent, _top: 0,\n'
            '  get scrollTop() { return this._top; },\n'
            '  set scrollTop(v) { this._top = Math.max(0, '
            'Math.min(v, this.scrollHeight - this.clientHeight)); }});\n'
            'const __container = ' + container + ';\n'
            'const __scrolling = __mk(100, 100, "visible", null);\n'
            'const __els = __rows.map((r) => ({innerText: r.text, '
            'offsetTop: r.top, parentElement: __container,\n'
            '  getAttribute: (n) => (n === "data-index" ? r.index : null)}));\n'
            'globalThis.getComputedStyle = (el) => ({overflowY: el.overflowY});\n'
            'globalThis.document = {title: ' + json.dumps('Fixture Replay') + ', '
            'scrollingElement: __scrolling, '
            'querySelector: (sel) => (sel === ".transcript-list-item" && __els.length ? __els[0] : null), '
            'querySelectorAll: (sel) => (sel === ".transcript-list-item" ? __els : [])};\n'
            'globalThis.fetch = async (url, opts) => { '
            '__fetches.push({url: url, body: opts.body}); return {ok: true}; };\n'
            'const __run = eval(' + json.dumps(text) + ');\n'
            '__run.then((v) => console.log(JSON.stringify({ret: v, fetches: __fetches})));\n'
        )
        proc = subprocess.run(['node', '-e', js], capture_output=True, text=True, timeout=20)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_body_is_header_then_sorted_formatted_deduped_rows(self):
        out = self._run(self.ROWS)
        self.assertEqual(out['ret'], 'sent 3')
        self.assertEqual(len(out['fetches']), 1)
        self.assertEqual(out['fetches'][0]['body'], self.HEADER + self.BODY)

    def test_posts_to_file_url(self):
        out = self._run(self.ROWS)
        self.assertEqual(out['fetches'][0]['url'], 'http://127.0.0.1:7791/fixture.md')

    def test_duplicate_row_is_sent_once(self):
        out = self._run(self.ROWS)
        self.assertEqual(out['fetches'][0]['body'].count('First line'), 1)

    def test_short_transcript_without_scrollable_ancestor_still_sends(self):
        out = self._run(self.ROWS, scrollable=False)
        self.assertTrue(out['ret'].startswith('sent '), out['ret'])
        self.assertEqual(len(out['fetches']), 1)
        self.assertEqual(out['fetches'][0]['url'], 'http://127.0.0.1:7791/fixture.md')
        self.assertEqual(out['fetches'][0]['body'], self.HEADER + self.BODY)

    def test_no_transcript_row_returns_without_fetch(self):
        out = self._run([])
        self.assertEqual(out, {'ret': 'no-transcript', 'fetches': []})


if __name__ == '__main__':
    unittest.main()
