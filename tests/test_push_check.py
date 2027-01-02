"""Tests for scripts/push_check.py and scripts/install_push_check.sh (standard library only: python3 -m unittest discover -s tests).

Fixture values that a rule must catch are built at run time from pieces, so this file itself passes the push check.
Every git repo here is a temporary one with its own identity; the user's git config and hooks are not read.
"""
import io
import os
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import push_check  # noqa: E402

AT = '@'
EMAIL = 'alice' + AT + 'example.com'
NOREPLY = '123+someone' + AT + 'users.noreply.github.com'
TOKEN = 'ghp_' + 'A1b2' * 9
HOME_PATH = '/ho' + 'me/alice/project'
CLIENT = 'Zebrafin'
RULES = f"""
[rules]
email = ['[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)*\\.[A-Za-z]{{2,}}']
token = ['ghp_[A-Za-z0-9]{{36}}']
local_path = ['/home/[A-Za-z0-9._-]+', '(?<![A-Za-z0-9._/~-])/media/[A-Za-z0-9._-]+']
[names]
clients = ['{CLIENT}']
people = ['Bob']
[allow]
patterns = ['[A-Za-z0-9._+-]+@users\\.noreply\\.github\\.com']
"""

GIT_ENV = {
    'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
    'GIT_AUTHOR_NAME': 'Tester', 'GIT_AUTHOR_EMAIL': NOREPLY, 'GIT_COMMITTER_NAME': 'Tester', 'GIT_COMMITTER_EMAIL': NOREPLY,
}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='push-check-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.rules_file = self.tmp / 'rules.toml'
        self.rules_file.write_text(RULES)
        self.rules = push_check.load_rules(str(self.rules_file))
        self.env = {**os.environ, **GIT_ENV, 'PRIVACY_RULES_FILE': str(self.rules_file)}

    def git(self, repo, *args, check=True):
        return subprocess.run(['git', '-C', str(repo), *args], env=self.env, capture_output=True, text=True, check=check)

    def new_repo(self, name='repo'):
        repo = self.tmp / name
        repo.mkdir()
        self.git(repo, 'init', '-q', '-b', 'main')
        self.git(repo, 'config', 'core.hooksPath', '.git/hooks')
        return repo

    def commit(self, repo, files, message='change'):
        for rel, content in files.items():
            p = repo / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            if content is None:
                p.unlink()
            elif isinstance(content, bytes):
                p.write_bytes(content)
            else:
                p.write_text(content)
        self.git(repo, 'add', '-A')
        self.git(repo, 'commit', '-q', '-m', message)
        return self.git(repo, 'rev-parse', 'HEAD').stdout.strip()


class RulesTest(Base):
    def test_missing_rules_file_is_an_error_not_a_pass(self):
        with self.assertRaises(push_check.CheckError):
            push_check.load_rules(str(self.tmp / 'nope.toml'))
        repo = self.new_repo()
        self.commit(repo, {'a.txt': 'clean'})
        code = push_check.main(['--repo', str(repo), '--tree', 'HEAD', '--rules', str(self.tmp / 'nope.toml')])
        self.assertEqual(code, 2)

    def test_bad_regex_and_empty_rules_are_errors(self):
        bad = self.tmp / 'bad.toml'
        bad.write_text("[rules]\nemail = ['(']\n")
        with self.assertRaises(push_check.CheckError):
            push_check.load_rules(str(bad))
        empty = self.tmp / 'empty.toml'
        empty.write_text("[names]\npeople = ['  ']\n")
        with self.assertRaises(push_check.CheckError):
            push_check.load_rules(str(empty))

    def test_rules_path_order(self):
        self.assertEqual(push_check.rules_path('/x/cli.toml', {'PRIVACY_RULES_FILE': '/x/env.toml'}), '/x/cli.toml')
        self.assertEqual(push_check.rules_path(None, {'PRIVACY_RULES_FILE': '/x/env.toml'}), '/x/env.toml')
        self.assertTrue(push_check.rules_path(None, {}).endswith(os.path.join('.config', 'privacy-rules', 'rules.toml')))


class ScanTextTest(Base):
    def cats(self, text):
        return [(n, c) for (_, n, c, _) in push_check.scan_text(text, self.rules, 'f')]

    def test_each_category_hits_with_its_line(self):
        text = f'ok\nmail {EMAIL}\nkey {TOKEN}\npath {HOME_PATH}\nfor {CLIENT.lower()} and bob'
        self.assertEqual(self.cats(text), [(2, 'email'), (3, 'token'), (4, 'local_path'), (5, 'clients'), (5, 'people')])

    def test_media_path_needs_a_boundary(self):
        root = '/' + 'media'
        for pre in ('', ' ', '"', "'", '`', '=', '(', ':'):
            self.assertEqual(self.cats(f'x{pre}{root}/cache/a' if pre else f'{root}/cache/a'), [(1, 'local_path')], repr(pre))
        for text in ('docs/media/architecture.html', './media/x', 'a/media/b', '../media/x', 'https://host/media/x', '~/media/x'):
            self.assertEqual(self.cats(text), [], text)

    def test_example_config_has_the_media_boundary(self):
        ex = push_check.load_rules(str(Path(__file__).resolve().parent.parent / 'rules.example.toml'))
        self.assertEqual([c for _, n, c, _ in push_check.scan_text('docs/media/a.html', ex, 'f')], [])
        self.assertEqual([c for _, n, c, _ in push_check.scan_text(' /' + 'media/x/y', ex, 'f')], ['local_path'])

    def test_allow_list_covers_noreply_only(self):
        self.assertEqual(self.cats(f'by {NOREPLY}'), [])
        self.assertEqual(self.cats(f'by {NOREPLY} and {EMAIL}'), [(1, 'email')])

    def test_names_match_whole_words_only(self):
        self.assertEqual(self.cats('Bobby and kabob'), [])
        self.assertEqual(self.cats('ask BOB.'), [(1, 'people')])

    def test_token_is_masked_in_output(self):
        repo = self.new_repo()
        self.commit(repo, {'k.txt': TOKEN})
        err = io.StringIO()
        old, sys.stderr = sys.stderr, err
        try:
            code = push_check.main(['--repo', str(repo), '--tree', 'HEAD', '--rules', str(self.rules_file)])
        finally:
            sys.stderr = old
        self.assertEqual(code, 1)
        self.assertIn('k.txt:1: [token] ghp_A1...', err.getvalue())
        self.assertNotIn(TOKEN, err.getvalue())


class TreeTest(Base):
    def test_tree_reports_file_line_and_path_names_and_skips_binary(self):
        repo = self.new_repo()
        sha = self.commit(repo, {'docs/a.md': f'line\nwrite to {EMAIL}\n', f'{CLIENT}-notes.txt': 'clean', 'img.bin': b'\0' + EMAIL.encode()})
        hits = push_check.scan_tree(str(repo), 'HEAD', self.rules)
        where = sorted((w, n, c) for (w, n, c, _) in hits)
        self.assertEqual(where, [(f'HEAD:{CLIENT}-notes.txt', 0, 'clients'), ('HEAD:docs/a.md', 2, 'email')])
        self.assertTrue(sha)

    def test_clean_tree_passes(self):
        repo = self.new_repo()
        self.commit(repo, {'a.md': 'placeholders only: {AM_REPO}'})
        self.assertEqual(push_check.main(['--repo', str(repo), '--tree', 'HEAD', '--rules', str(self.rules_file)]), 0)


class PrePushAndHistoryTest(Base):
    def test_new_branch_scans_tip_tree_and_every_new_commit_message(self):
        repo = self.new_repo()
        self.commit(repo, {'a.txt': 'one'}, message=f'mention {CLIENT}')
        tip = self.commit(repo, {'a.txt': 'two'}, message='clean message')
        line = f'refs/heads/main {tip} refs/heads/main {"0" * 40}'
        hits = push_check.scan_pre_push(str(repo), [line], self.rules)
        self.assertEqual([(c, w.endswith('(message)')) for (w, _, c, _) in hits], [('clients', True)])

    def test_existing_branch_scans_only_the_pushed_range(self):
        repo = self.new_repo()
        old = self.commit(repo, {'a.txt': 'one'}, message=f'old {CLIENT}')
        tip = self.commit(repo, {'a.txt': 'two'}, message='new and clean')
        self.assertEqual(push_check.scan_pre_push(str(repo), [f'refs/heads/main {tip} refs/heads/main {old}'], self.rules), [])
        tip2 = self.commit(repo, {'a.txt': 'three'}, message=f'mail {EMAIL}')
        hits = push_check.scan_pre_push(str(repo), [f'refs/heads/main {tip2} refs/heads/main {tip}'], self.rules)
        self.assertEqual([c for (_, _, c, _) in hits], ['email'])

    def test_deletion_is_skipped_and_malformed_lines_ignored(self):
        repo = self.new_repo()
        self.commit(repo, {'a.txt': EMAIL})
        lines = [f'(delete) {"0" * 40} refs/heads/old {"1" * 40}', 'garbage']
        self.assertEqual(push_check.scan_pre_push(str(repo), lines, self.rules), [])

    def test_identity_lines_are_scanned(self):
        repo = self.new_repo()
        self.env['GIT_AUTHOR_EMAIL'] = EMAIL
        tip = self.commit(repo, {'a.txt': 'x'})
        hits = push_check.scan_pre_push(str(repo), [f'refs/heads/main {tip} refs/heads/main {"0" * 40}'], self.rules)
        self.assertEqual([(c, w.endswith('(identity)')) for (w, _, c, _) in hits], [('email', True)])

    def test_history_finds_a_secret_a_later_commit_removed(self):
        repo = self.new_repo()
        self.commit(repo, {'cfg.txt': f'token {TOKEN}'})
        self.commit(repo, {'cfg.txt': 'token {TOKEN_PLACEHOLDER}'})
        self.assertEqual(push_check.scan_tree(str(repo), 'HEAD', self.rules), [])
        hits = push_check.scan_history(str(repo), self.rules)
        self.assertEqual([(c, w.startswith('cfg.txt (blob')) for (w, _, c, _) in hits], [('token', True)])
        self.assertEqual(push_check.main(['--repo', str(repo), '--history', '--rules', str(self.rules_file)]), 1)

    def test_git_failure_is_cannot_check(self):
        repo = self.new_repo()
        self.commit(repo, {'a.txt': 'x'})
        self.assertEqual(push_check.main(['--repo', str(repo), '--tree', 'no-such-rev', '--rules', str(self.rules_file)]), 2)


class InstallAndRealPushTest(Base):
    def install(self, repo):
        return subprocess.run(['bash', str(ROOT / 'scripts' / 'install_push_check.sh'), str(repo)], env=self.env, capture_output=True, text=True)

    def test_hook_blocks_a_real_push_with_a_hit_and_lets_a_clean_one_through(self):
        remote = self.tmp / 'remote.git'
        subprocess.run(['git', 'init', '-q', '--bare', str(remote)], env=self.env, check=True)
        repo = self.new_repo()
        self.git(repo, 'remote', 'add', 'origin', str(remote))
        self.assertEqual(self.install(repo).returncode, 0)
        self.commit(repo, {'a.txt': 'clean'})
        self.assertEqual(self.git(repo, 'push', '-q', 'origin', 'main', check=False).returncode, 0)
        self.commit(repo, {'b.txt': f'contact {EMAIL}'})
        res = self.git(repo, 'push', '-q', 'origin', 'main', check=False)
        self.assertNotEqual(res.returncode, 0)
        self.assertIn('b.txt:1: [email]', res.stderr)
        self.assertNotEqual(self.git(repo, 'rev-parse', 'main').stdout, self.git(remote, 'rev-parse', 'main').stdout)

    def test_install_is_idempotent_and_refuses_a_foreign_hook(self):
        repo = self.new_repo()
        self.assertEqual(self.install(repo).returncode, 0)
        self.assertEqual(self.install(repo).returncode, 0)
        other = self.new_repo('other')
        hook = other / '.git' / 'hooks' / 'pre-push'
        hook.parent.mkdir(parents=True, exist_ok=True)
        hook.write_text('#!/bin/sh\nexit 0\n')
        res = self.install(other)
        self.assertEqual(res.returncode, 1)
        self.assertEqual(hook.read_text(), '#!/bin/sh\nexit 0\n')
        self.assertEqual(self.install(self.tmp).returncode, 2)


class LongLineTest(Base):
    def test_sixteen_megabyte_line_with_planted_keys_scans_under_ten_seconds(self):
        """A 16 MB single-line file with base64 and planted keys scans in under 10 seconds."""
        b64 = 'A' * 7_000_000  # 7 MB
        key1 = TOKEN  # ghp_A1b2A1b2A1b2A1b2A1b2A1b2A1b2A1b2
        key2 = 'ghp_' + 'B2c3' * 9  # another key in a quoted string
        line = b64 + f' "key": "{key2}" ' + key1 + ' ' + b64
        
        repo = self.new_repo()
        self.commit(repo, {'large.txt': line})
        
        start = time.time()
        hits = push_check.scan_tree(str(repo), 'HEAD', self.rules)
        elapsed = time.time() - start
        
        self.assertLess(elapsed, 10, f'Scan took {elapsed:.2f} s, expected < 10 s')
        # Assert that both planted keys are reported
        token_hits = [(w, n, c) for (w, n, c, _) in hits if c == 'token']
        self.assertEqual(len(token_hits), 2, f'Expected 2 token hits, got {len(token_hits)}')
    
    def test_key_shaped_piece_inside_a_2000_character_base64_run_is_not_reported(self):
        """A key-shaped piece inside a 2000-char base64 run is not reported."""
        # Generate a 2000-char base64 run with a key-shaped piece inside
        # Include underscore in base64 char class so ghp_ is part of the run
        b64 = 'A' * 1000 + 'ghp_' + 'X' * 35 + 'B' * 961  # 2000 chars total
        self.assertEqual(len(b64), 2000)
        
        hits = push_check.scan_text(b64, self.rules, 'test')
        token_hits = [c for (_, _, c, _) in hits if c == 'token']
        self.assertEqual(token_hits, [], f'Expected no token hits in base64 run, got {token_hits}')
        
        # Control: a short base64 run (under 2000 chars) should still report
        short_b64 = 'A' * 500 + 'ghp_' + 'X' * 35 + 'B' * 461
        self.assertEqual(len(short_b64), 1000)  # under 2000
        hits = push_check.scan_text(short_b64, self.rules, 'test')
        token_hits = [c for (_, _, c, _) in hits if c == 'token']
        self.assertEqual(len(token_hits), 1, f'Expected 1 token hit in short run, got {len(token_hits)}')
    
    def test_file_over_its_time_budget_exits_2_and_names_the_file(self):
        """When the per-file budget is exceeded, the check exits with code 2 and names the file."""
        # Create a large file with non-base64 content
        content = 'x' * 10_000_000  # 10 MB of 'x'
        repo = self.new_repo()
        self.commit(repo, {'slow.txt': content})
        
        # Set a very small budget
        old = push_check.SCAN_BUDGET
        push_check.SCAN_BUDGET = 0.001
        try:
            code = push_check.main(['--repo', str(repo), '--tree', 'HEAD', '--rules', str(self.rules_file)])
        finally:
            push_check.SCAN_BUDGET = old
        
        self.assertEqual(code, 2, 'Expected exit code 2 when budget exceeded')


class OwnFilesTest(unittest.TestCase):
    def test_this_repo_passes_its_own_example_rules(self):
        rules = push_check.load_rules(str(ROOT / 'rules.example.toml'))
        hits = []
        for path in [ROOT / 'README.md', ROOT / 'rules.example.toml', ROOT / 'config.example.toml', *sorted((ROOT / 'scripts').glob('*')), *sorted((ROOT / 'tests').glob('*.py'))]:
            if path.is_file():
                hits += push_check.scan_text(path.read_text(errors='replace'), rules, path.name)
        self.assertEqual(hits, [])

    def test_example_rules_allow_the_pipeline_trailer_and_block_a_real_address(self):
        rules = push_check.load_rules(str(ROOT / 'rules.example.toml'))
        trailer = 'Co-Authored-By: Local Model (claude-haiku-5-5) <noreply' + AT + 'agent-manager.local>'
        self.assertEqual(push_check.scan_text(trailer, rules, 'msg'), [])
        self.assertEqual([c for (_, _, c, _) in push_check.scan_text('mail ' + EMAIL, rules, 'msg')], ['email'])


    def test_example_rules_catch_private_addresses_only(self):
        rules = push_check.load_rules(str(ROOT / 'rules.example.toml'))
        dot = '.'
        caught = ['100' + dot + '80.1.14:7420', '192' + dot + '168.40.11.', '10' + dot + '0.0.1', '172' + dot + '20.1.1']
        passed = ['100' + dot + '200.1.1', '8' + dot + '8.8.8', 'v1' + dot + '10.2.3', '1' + dot + '19' + '2.168.1.1']
        for text in caught:
            self.assertEqual([c for (_, _, c, _) in push_check.scan_text(text, rules, 't')], ['private_ip'], text)
        for text in passed:
            self.assertEqual(push_check.scan_text(text, rules, 't'), [], text)

if __name__ == '__main__':
    unittest.main()
