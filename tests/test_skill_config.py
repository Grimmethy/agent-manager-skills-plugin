"""Tests for scripts/skill_config.py (standard library only: python3 -m unittest discover -s tests).

Every test uses a temporary config file and a temporary HOME; the user's own config and ~/.local/bin are never touched.
"""
import io
import os
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import skill_config  # noqa: E402

CONFIG = """
[placeholders]
REPOS = "/srv/r"
DASHBOARD = "http://localhost:1"
QUOTE = "it's"
"""


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='skill-config-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.cfg = self.tmp / 'config.toml'
        self.cfg.write_text(CONFIG)
        self.env = {'SKILLS_CONFIG': str(self.cfg), 'HOME': str(self.tmp / 'home')}

    def run_main(self, *argv, stdin=None):
        out, err = io.StringIO(), io.StringIO()
        old_stdin = sys.stdin
        if stdin is not None:
            sys.stdin = io.StringIO(stdin)
        try:
            with redirect_stdout(out), redirect_stderr(err):
                code = skill_config.main(list(argv), env=self.env)
        finally:
            sys.stdin = old_stdin
        return code, out.getvalue(), err.getvalue()


class LoadTest(Base):
    def test_load_and_value(self):
        self.assertEqual(skill_config.load(env=self.env), {'REPOS': '/srv/r', 'DASHBOARD': 'http://localhost:1', 'QUOTE': "it's"})
        self.assertEqual(skill_config.value('REPOS', env=self.env), '/srv/r')
        with self.assertRaises(KeyError):
            skill_config.value('NOPE', env=self.env)

    def test_value_missing_returns_the_given_text_only_when_asked(self):
        self.assertEqual(skill_config.value('REPOS', env=self.env, missing='{REPOS}'), '/srv/r')
        self.assertEqual(skill_config.value('NOPE', env=self.env, missing='{NOPE}'), '{NOPE}')
        gone = {'SKILLS_CONFIG': str(self.tmp / 'missing.toml')}
        self.assertEqual(skill_config.value('REPOS', env=gone, missing='{REPOS}'), '{REPOS}')
        with self.assertRaises(skill_config.ConfigError):
            skill_config.value('REPOS', env=gone)
        self.cfg.write_text('not toml [')
        self.assertEqual(skill_config.value('REPOS', env=self.env, missing='{REPOS}'), '{REPOS}')

    def test_path_order(self):
        self.assertEqual(skill_config.config_path('/x/cli.toml', {'SKILLS_CONFIG': '/x/env.toml'}), '/x/cli.toml')
        self.assertEqual(skill_config.config_path(None, {'SKILLS_CONFIG': '/x/env.toml'}), '/x/env.toml')
        self.assertTrue(skill_config.config_path(None, {}).endswith(os.path.join('.config', 'agent-manager-skills', 'config.toml')))

    def test_missing_invalid_and_bad_names_exit_2(self):
        self.env['SKILLS_CONFIG'] = str(self.tmp / 'missing.toml')
        self.assertEqual(self.run_main('show')[0], 2)
        for body in ['not toml [', '[other]\nA = "x"\n', '[placeholders]\nlower = "x"\n', '[placeholders]\nA = 1\n']:
            self.cfg.write_text(body)
            self.env['SKILLS_CONFIG'] = str(self.cfg)
            self.assertEqual(self.run_main('show')[0], 2, body)


class CommandsTest(Base):
    def test_get_known_and_unknown(self):
        self.assertEqual(self.run_main('get', 'REPOS')[:2], (0, '/srv/r\n'))
        code, _, err = self.run_main('get', 'NOPE')
        self.assertEqual(code, 1)
        self.assertIn('known: DASHBOARD, QUOTE, REPOS', err)

    def test_show_and_env_quote_safely(self):
        self.assertEqual(self.run_main('show')[1], "DASHBOARD=http://localhost:1\nQUOTE=it's\nREPOS=/srv/r\n")
        out = self.run_main('env')[1]
        self.assertIn("export SKILL_QUOTE='it'\"'\"'s'", out)
        self.assertIn('export SKILL_REPOS=/srv/r', out)

    def test_render_fills_known_keeps_unknown_and_ignores_shell_and_lowercase(self):
        f = self.tmp / 'SKILL.md'
        f.write_text('cd {REPOS}/x; open {DASHBOARD}; echo ${REPOS} {lower} {MISSING}\n')
        code, out, err = self.run_main('render', str(f))
        self.assertEqual(out, 'cd /srv/r/x; open http://localhost:1; echo ${REPOS} {lower} {MISSING}\n')
        self.assertEqual(code, 1)
        self.assertIn('MISSING', err)
        self.assertEqual(self.run_main('render', '-', stdin='{REPOS}')[:2], (0, '/srv/r'))

    def test_check_lists_missing_names_per_file(self):
        a, b = self.tmp / 'a.md', self.tmp / 'b.md'
        a.write_text('{REPOS} {NEW_ONE}')
        b.write_text('{NEW_ONE} ${HOME}')
        code, out, _ = self.run_main('check', str(a), str(b))
        self.assertEqual(code, 1)
        self.assertEqual(out, f'NEW_ONE: used by {a}, {b}\n')
        a.write_text('{REPOS}')
        self.assertEqual(self.run_main('check', str(a))[0], 0)


class InstallTest(Base):
    def test_install_links_copies_once_and_refuses_a_foreign_link(self):
        del self.env['SKILLS_CONFIG']
        code, out, _ = self.run_main('install')
        self.assertEqual(code, 0, out)
        link = self.tmp / 'home' / '.local' / 'bin' / 'skill-config'
        cfg = self.tmp / 'home' / '.config' / 'agent-manager-skills' / 'config.toml'
        self.assertEqual(Path(os.path.realpath(link)), (ROOT / 'scripts' / 'skill_config.py').resolve())
        self.assertEqual(cfg.read_text(), (ROOT / 'config.example.toml').read_text())
        cfg.write_text('[placeholders]\nREPOS = "/mine"\n')
        self.assertEqual(self.run_main('install')[0], 0)
        self.assertEqual(cfg.read_text(), '[placeholders]\nREPOS = "/mine"\n')
        link.unlink()
        link.symlink_to(self.tmp)
        code, _, err = self.run_main('install')
        self.assertEqual(code, 2)
        self.assertIn('not a link to', err)
        self.assertEqual(Path(os.readlink(link)), self.tmp)

    def test_example_config_loads(self):
        values = skill_config.load(str(ROOT / 'config.example.toml'), {})
        self.assertIn('REPOS', values)


if __name__ == '__main__':
    unittest.main()
