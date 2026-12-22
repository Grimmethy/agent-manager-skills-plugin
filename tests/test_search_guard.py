"""search_guard.py: the hook refuses searches that walk a broad root and allows bounded ones."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / 'scripts'
sys.path.insert(0, str(SCRIPTS))
import search_guard  # noqa: E402


class Machine(unittest.TestCase):
    """A made-up machine: a home with .config and .local, a repos folder with fourteen repos, a model cache."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        base = Path(os.path.realpath(cls.tmp.name))
        cls.home, cls.cache = base / 'home' / 'u', base / 'cache'
        cls.repos = cls.cache / 'github'
        for name in ['app', 'app-pipeline'] + [f'r{i}' for i in range(12)]:
            (cls.repos / name / 'src').mkdir(parents=True)
            (cls.repos / name / 'features' / 'f').mkdir(parents=True)
            (cls.repos / name / 'features' / 'f' / 'checklist.md').write_text('x')
        for sub in ('.config/tool', '.local/state', 'notes'):
            (cls.home / sub).mkdir(parents=True)
        (base / 'alias').symlink_to(cls.repos)
        cls.alias = base / 'alias'
        config = base / 'config.toml'
        config.write_text(f'[placeholders]\nREPOS = "{cls.repos}"\nMODEL_CACHE = "{cls.cache}"\n')
        cls.saved = {k: os.environ.get(k) for k in ('HOME', 'SKILLS_CONFIG', 'USER', 'SEARCH_GUARD_ROOTS')}
        os.environ.update(HOME=str(cls.home), SKILLS_CONFIG=str(config), USER='u')
        os.environ.pop('SEARCH_GUARD_ROOTS', None)
        cls.roots = search_guard.broad_roots()

    @classmethod
    def tearDownClass(cls):
        for key, old in cls.saved.items():
            if old is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old
        cls.tmp.cleanup()

    def fill(self, text):
        return text.replace('MOUNTUSER', os.path.join('/media', os.environ['USER'])).replace('REPOS', str(self.repos)).replace('CACHE', str(self.cache)).replace('ALIAS', str(self.alias))

    def bash(self, command, cwd=None):
        payload = {'tool_name': 'Bash', 'tool_input': {'command': self.fill(command)}, 'cwd': self.fill(cwd or 'REPOS/app')}
        return search_guard.check(payload, self.roots)


class BashDenied(Machine):
    def test_broad_searches_are_refused(self):
        for command in [
            'grep -r foo /', 'grep -R foo /home', 'grep -rn foo ~', 'grep -r foo $HOME', 'grep -r foo "${HOME}/"',
            'grep -r foo ~/.config', 'grep -r foo ~/.local', 'grep -r foo ~/.local/state', 'grep -r foo ~/{.config,notes}',
            'grep -r foo REPOS', 'grep -rn "a b" REPOS/', 'grep --recursive foo CACHE', 'grep -d recurse foo REPOS', 'rgrep foo REPOS',
            'grep -r foo /media', 'grep -r foo MOUNTUSER', 'grep -r foo ALIAS', 'grep -r foo REPOS/app/../..', 'grep -r -e foo REPOS',
            'grep -r foo REPOS/*', 'grep -r foo ~/.*', 'grep -r foo REPOS/*/src', 'grep -r foo REPOS/**/x.md', 'grep -r foo /*',
            'cd REPOS && grep -r . ', 'cd .. && grep -r foo', 'cd ~; grep -rn foo .', 'cd && grep -r foo', '(cd REPOS; rg foo)',
            'R=REPOS; grep -r foo $R', 'export R=REPOS && rg foo "$R"', 'timeout 30 grep -r foo REPOS', 'sudo -u x grep -r foo /',
            'nice -n 19 ionice -c 3 grep -r foo REPOS', 'env A=1 grep -r foo REPOS', 'nohup grep -r foo REPOS > /dev/null 2>&1 &',
            'ls; grep -r foo REPOS | head', 'echo $(grep -rl foo REPOS)', 'echo "n: `find / -name x`"', 'bash -c "grep -r foo REPOS"',
            "ssh other 'grep -r foo ~/.config'", 'ssh -o BatchMode=yes other "find / -name x"', 'if true; then du -sh REPOS; fi',
            'for x in a b; do rg $x REPOS; done', 'rg foo ~', 'rg --files REPOS', 'rg -g "*.js" foo REPOS', 'rg -n foo --max-depth 9 REPOS',
            'ugrep -r foo REPOS', 'ug foo ~', 'ag foo REPOS', 'fd x REPOS', 'find REPOS -name "*.js"', 'find / -type f', 'find ~ -maxdepth 9',
            'find -L REPOS/app REPOS -name x', 'find REPOS/* -name x', 'cd REPOS && find . -name x', 'du -sh ~/.local', 'du -d1 CACHE',
            'ls -R REPOS', 'ls -laR ~', 'ls --recursive /media', 'tree REPOS', 'grep -r foo REPOS 2>/dev/null',
            'cat <<EOF > f\nhello\nEOF\ngrep -r foo REPOS', 'grep -r foo REPOS; echo $(true # it\'s\n)',
        ]:
            with self.subTest(command=command):
                self.assertIsNotNone(self.bash(command))

    def test_the_session_folder_counts(self):
        self.assertIsNotNone(self.bash('grep -r foo', cwd='REPOS'))
        self.assertIsNotNone(self.bash('rg foo', cwd=str(self.home)))
        self.assertIsNotNone(self.bash('find . -name x', cwd='/'))


class BashAllowed(Machine):
    def test_bounded_searches_are_allowed(self):
        for command in [
            'grep -r foo REPOS/app', 'grep -r foo REPOS/app/src', 'grep -rn foo .', 'grep -rn foo', 'rg foo', 'rg foo src',
            'grep foo REPOS/*/features/*/checklist.md', 'grep -r foo REPOS/*/features/*/checklist.md', 'ls REPOS/*/src',
            'grep -r foo REPOS/app*', 'find REPOS/*/features/f -name x', 'grep -r foo REPOS/*/features/f', 'git -C REPOS/app grep -n foo', 'cd REPOS/app && git grep foo', 'grep foo ~/.config/tool/a',
            'grep -r foo ~/.config/tool', 'grep -r foo ~/notes', 'grep -r foo /etc/systemd', 'grep -r foo REPOS/app-pipeline/',
            'find REPOS -maxdepth 2 -name "*.md"', 'find / -maxdepth 1', 'find REPOS/app -name x', 'rg -d 1 foo REPOS', 'fd -d 2 x REPOS',
            'tree -L 2 REPOS', 'ls -la REPOS', 'ls -lr ~', 'ls -R REPOS/app', 'du -sh REPOS/app', 'df -h /', 'ps aux | grep -v grep',
            'ps aux | rg foo', 'cat x | grep -E "a|b" /dev/stdin', 'echo "grep -r foo /"', "git commit -m 'no more find / calls'",
            '# grep -r foo /', 'cat <<EOF\ngrep -r foo /\nEOF', "python3 - <<'PY'\nimport os  # find /\nPY", 'rg foo < ~/notes/x',
            'grep -r "/" src', 'grep -r foo "$UNSET_DIR"', 'grep -r foo "$(pwd)/x"', 'cd "$UNSET_DIR" && grep -r foo', 'cd - && grep -r foo',
            'echo a | xargs grep -r foo', 'find src | xargs rg foo', '(cd ~) ; grep -r foo src', 'rg --version', 'du --help',
            'grep -r --include=*.js foo REPOS/app', 'which find', 'man grep', 'ssh other ls', 'ssh other "grep -r foo /srv/x"',
        ]:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(command))

    def test_what_stays_allowed_in_a_broad_session_folder(self):
        for command in ['ps aux | rg foo', 'cat list | xargs grep -r foo', 'cat list | xargs rg foo', 'grep foo REPOS/*',
                        'grep -l foo ~/*', '(cd app) ; grep foo x', 'git grep -n foo']:
            with self.subTest(command=command):
                self.assertIsNone(self.bash(command, cwd='REPOS'))
        self.assertIsNone(self.bash('(cd ~) ; grep -r foo'))
        self.assertIsNotNone(self.bash('(cd ~; ls); grep -r foo', cwd='/'))

    def test_a_folder_above_a_broad_root_is_broad(self):
        self.assertIsNotNone(self.bash('grep -r foo CACHE/..'))

    def test_an_unreadable_substitution_does_not_hide_the_next_one(self):
        self.assertIsNotNone(self.bash('echo `echo "x` `grep -r foo REPOS`'))

    def test_anything_it_cannot_read_is_allowed(self):
        for command in ['grep -r foo "REPOS', "grep -r foo 'x", 'echo `grep -r /', '', 'grep', 'find', '$CMD -r /', ')))', ';;;']:
            with self.subTest(command=command):
                if command == 'find':
                    self.assertIsNone(self.bash(command))
                else:
                    self.assertIsNone(json.loads(self.hook(command) or 'null'))

    def hook(self, command):
        payload = {'tool_name': 'Bash', 'tool_input': {'command': self.fill(command)}, 'cwd': self.fill('REPOS/app')}
        out = io.StringIO()
        self.assertEqual(search_guard.main(io.StringIO(json.dumps(payload)), out), 0)
        return out.getvalue()


class SearchTools(Machine):
    def tool(self, name, cwd='REPOS/app', **data):
        data = {k: self.fill(v) for k, v in data.items()}
        return search_guard.check({'tool_name': name, 'tool_input': data, 'cwd': self.fill(cwd)}, self.roots)

    def test_grep_tool(self):
        self.assertIsNotNone(self.tool('Grep', pattern='x', path='REPOS'))
        self.assertIsNotNone(self.tool('Grep', cwd=str(self.home), pattern='x'))
        self.assertIsNotNone(self.tool('Grep', pattern='x', path='~/.config', glob='*.json'))
        self.assertIsNone(self.tool('Grep', pattern='/'))
        self.assertIsNone(self.tool('Grep', cwd='REPOS', pattern='x', path='app/src'))

    def test_glob_tool(self):
        for data in [{'pattern': '**/*.js', 'path': 'REPOS'}, {'pattern': '*.json', 'path': 'REPOS'}, {'pattern': 'REPOS/**/x'},
                     {'pattern': '*/*', 'path': 'REPOS'}, {'pattern': '~/.config/**'}]:
            with self.subTest(data=data):
                self.assertIsNotNone(self.tool('Glob', **data))
        for data in [{'pattern': '**/*.js'}, {'pattern': '*/features/*/checklist.md', 'path': 'REPOS'},
                     {'pattern': 'app/**/*.js', 'path': 'REPOS'}, {'pattern': 'REPOS/app/src/*.py'}]:
            with self.subTest(data=data):
                self.assertIsNone(self.tool('Glob', **data))

    def test_other_tools_are_ignored(self):
        self.assertIsNone(self.tool('Read', file_path='REPOS'))


class Hook(Machine):
    def run_hook(self, stdin):
        return subprocess.run([sys.executable, str(SCRIPTS / 'search_guard.py')], input=stdin, capture_output=True, text=True,
                              env=dict(os.environ), timeout=60)

    def test_deny_decision_says_what_to_use_instead(self):
        done = self.run_hook(json.dumps({'tool_name': 'Bash', 'tool_input': {'command': self.fill('grep -r x REPOS')}, 'cwd': '/'}))
        out = json.loads(done.stdout)['hookSpecificOutput']
        self.assertEqual((done.returncode, out['hookEventName'], out['permissionDecision']), (0, 'PreToolUse', 'deny'))
        for words in (str(self.repos), 'wiki_find.py', 'git -C <repo> grep', '-maxdepth', 'background'):
            self.assertIn(words, out['permissionDecisionReason'])

    def test_allowed_or_broken_input_prints_nothing(self):
        for stdin in (json.dumps({'tool_name': 'Bash', 'tool_input': {'command': 'ls'}}), '', 'not json', '[1]',
                      json.dumps({'tool_name': 'Bash', 'tool_input': None}), json.dumps({'tool_name': 'Bash', 'tool_input': {'command': 5}})):
            with self.subTest(stdin=stdin):
                done = self.run_hook(stdin)
                self.assertEqual((done.returncode, done.stdout), (0, ''))

    def test_extra_roots_come_from_the_environment(self):
        os.environ['SEARCH_GUARD_ROOTS'] = str(self.repos / 'app')
        try:
            self.assertTrue(search_guard.is_broad(str(self.repos / 'app'), search_guard.broad_roots()))
        finally:
            del os.environ['SEARCH_GUARD_ROOTS']


if __name__ == '__main__':
    unittest.main()
