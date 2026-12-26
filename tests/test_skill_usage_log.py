"""Tests for the log path resolution in scripts/skill_usage_log.py (unittest, standard library only).

Each test runs the script as a subprocess with HOME and SKILLS_CONFIG inside a fresh temp directory,
so no test reads or writes the real machine config or state folder.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'skill_usage_log.py')

RECORD = {
    'grill_id': 'g1', 'skill': 'grill-topic', 'event': 'loaded', 'status': 'updated',
    'added_lines': 3, 'dedup_of': None, 'ts': '2026-01-01T00:00:00+00:00',
}


class LogPathTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='skill-usage-log-path-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.home = self.tmp / 'home'
        self.home.mkdir()
        self.cfg = self.tmp / 'config.toml'

    def write_config(self, text):
        self.cfg.write_text(text, encoding='utf-8')

    def run_append(self, env_log=None):
        env = dict(os.environ)
        env.pop('SKILL_USAGE_LOG', None)
        env['HOME'] = str(self.home)
        env['SKILLS_CONFIG'] = str(self.cfg)
        if env_log is not None:
            env['SKILL_USAGE_LOG'] = env_log
        return subprocess.run([sys.executable, SCRIPT, 'append', json.dumps(RECORD)],
                              capture_output=True, text=True, env=env)

    @staticmethod
    def lines(path):
        p = Path(path)
        return p.read_text(encoding='utf-8').splitlines() if p.exists() else []

    def test_config_key_used_when_env_unset(self):
        target = self.tmp / 'from-config' / 'usage.jsonl'
        self.write_config(f"[skill_usage]\nlog = '{target}'\n")
        r = self.run_append()
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.lines(target)), 1)

    def test_env_var_wins_over_config(self):
        cfg_target = self.tmp / 'config-usage.jsonl'
        env_target = self.tmp / 'env-usage.jsonl'
        self.write_config(f"[skill_usage]\nlog = '{cfg_target}'\n")
        r = self.run_append(env_log=str(env_target))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.lines(env_target)), 1)
        self.assertFalse(cfg_target.exists())

    def test_empty_env_var_falls_through_to_config(self):
        cfg_target = self.tmp / 'config-usage.jsonl'
        self.write_config(f"[skill_usage]\nlog = '{cfg_target}'\n")
        r = self.run_append(env_log='')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(len(self.lines(cfg_target)), 1)

    def test_default_file_when_env_and_config_unset(self):
        r = self.run_append()
        self.assertEqual(r.returncode, 0, r.stderr)
        default = self.home / '.local' / 'state' / 'agent-manager-skills' / 'skill-usage.jsonl'
        self.assertTrue(default.parent.is_dir())
        self.assertEqual(len(self.lines(default)), 1)

    def test_unparseable_config_exits_1_and_names_it(self):
        self.write_config('[skill_usage\nlog = ')
        r = self.run_append()
        self.assertEqual(r.returncode, 1)
        self.assertIn(str(self.cfg), r.stderr)
        self.assertFalse((self.home / '.local').exists())

    def test_non_string_key_exits_1_and_names_key(self):
        self.write_config('[skill_usage]\nlog = 5\n')
        r = self.run_append()
        self.assertEqual(r.returncode, 1)
        self.assertIn('log', r.stderr)
        self.assertFalse((self.home / '.local').exists())


if __name__ == '__main__':
    unittest.main()
