"""Checks for skills/course-replay-pull/scripts/collect_send_compact.js (step 1 of 5).

Run from the repo root:
    python3 -m unittest tests.test_collect_send_compact
"""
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


if __name__ == '__main__':
    unittest.main()
