"""Tests for scripts/skill_commit.py (standard library only: python3 -m unittest discover -s tests).

Each test has a temporary bare remote and two clones of it (this machine and another one), its own git identity and a temporary rules
file; the user's git config and hooks are not read. Fixture values a rule must catch are built from pieces at run time.
"""
import os
import shutil
import subprocess
import sys
import json
import socket
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import skill_commit  # noqa: E402

AT = '@'
EMAIL = 'dave' + AT + 'example.com'
NOREPLY = '1+tester' + AT + 'users.noreply.github.com'
RULES = "[rules]\nemail = ['[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(\\.[A-Za-z0-9-]+)*\\.[A-Za-z]{2,}']\n[names]\nclients = ['Zebrafin']\n[allow]\npatterns = ['[A-Za-z0-9._+-]+@users\\.noreply\\.github\\.com']\n"
GIT_ENV = {'GIT_CONFIG_GLOBAL': os.devnull, 'GIT_CONFIG_SYSTEM': os.devnull, 'GIT_CONFIG_NOSYSTEM': '1',
           'GIT_AUTHOR_NAME': 'Tester', 'GIT_AUTHOR_EMAIL': NOREPLY, 'GIT_COMMITTER_NAME': 'Tester', 'GIT_COMMITTER_EMAIL': NOREPLY}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='skill-commit-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.old_env = dict(os.environ)
        self.addCleanup(lambda: (os.environ.clear(), os.environ.update(self.old_env)))
        os.environ.update(GIT_ENV)
        os.environ['SKILLS_CONFIG'] = str(self.tmp / 'no-config.toml')
        for k in ('AGENT_MANAGER_NODE_URL', 'AGENT_MANAGER_NODE_TOKEN_FILE'):
            os.environ.pop(k, None)
        self.rules = self.tmp / 'rules.toml'
        self.rules.write_text(RULES)
        self.remote = self.tmp / 'remote.git'
        self.sh('git', 'init', '-q', '--bare', '-b', 'main', str(self.remote))
        seed = self.clone('seed')
        self.write(seed, 'skills/alpha/SKILL.md', 'line 1\nline 2\nline 3\n')
        self.write(seed, 'skills/beta/SKILL.md', 'beta\n')
        self.write(seed, 'claude-md/CLAUDE.md', 'rules\n')
        self.git(seed, 'add', '-A')
        self.git(seed, 'commit', '-q', '-m', 'seed')
        self.git(seed, 'push', '-q', 'origin', 'main')
        self.here = self.clone('here')
        self.other = self.clone('other')
        self.lines = []

    def sh(self, *cmd, cwd=None):
        return subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=True)

    def git(self, repo, *args):
        return subprocess.run(['git', '-C', str(repo), *args], capture_output=True, text=True, check=True).stdout

    def clone(self, name):
        path = self.tmp / name
        self.sh('git', 'clone', '-q', str(self.remote), str(path))
        self.git(path, 'config', 'core.hooksPath', '.git/hooks')
        return path

    def write(self, repo, rel, text):
        p = Path(repo) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)

    def commit_tool(self, *argv):
        self.lines = []
        return skill_commit.main([*argv, '--repo', str(self.here), '--rules', str(self.rules)], log=self.lines.append)

    def remote_file(self, rel):
        return self.git(self.remote, 'show', f'main:{rel}')

    def remote_log(self):
        return self.git(self.remote, 'log', '--format=%s', 'main').splitlines()


class SkillCommitTest(Base):
    def test_commits_and_pushes_only_the_named_skill(self):
        self.write(self.here, 'skills/alpha/SKILL.md', 'line 1\nline 2\nline 3\n- Learned: a lesson\n')
        self.write(self.here, 'skills/alpha/scripts/new.py', 'print(1)\n')
        self.write(self.here, 'skills/beta/SKILL.md', 'beta edited, not part of this commit\n')
        self.write(self.here, 'notes.txt', 'loose file\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'add a lesson'), 0, self.lines)
        self.assertEqual(self.remote_log()[0], 'Skill alpha: add a lesson')
        self.assertIn('a lesson', self.remote_file('skills/alpha/SKILL.md'))
        self.assertEqual(self.remote_file('skills/alpha/scripts/new.py'), 'print(1)\n')
        self.assertEqual(self.remote_file('skills/beta/SKILL.md'), 'beta\n')
        status = self.git(self.here, 'status', '--porcelain')
        self.assertIn(' M skills/beta/SKILL.md', status)
        self.assertIn('?? notes.txt', status)
        self.assertTrue(self.lines[-1].startswith('pushed '))

    def test_claude_md_is_saved_like_a_skill(self):
        self.write(self.here, 'claude-md/CLAUDE.md', 'rules\nnew rule\n')
        self.write(self.here, 'skills/alpha/SKILL.md', 'alpha edited, not part of this commit\n')
        self.assertEqual(self.commit_tool('claude-md', '-m', 'new rule'), 0, self.lines)
        self.assertEqual(self.remote_log()[0], 'Shared claude-md: new rule')
        self.assertEqual(self.remote_file('claude-md/CLAUDE.md'), 'rules\nnew rule\n')
        self.assertEqual(self.remote_file('skills/alpha/SKILL.md'), 'line 1\nline 2\nline 3\n')

    def test_a_deletion_is_committed(self):
        os.remove(self.here / 'skills' / 'beta' / 'SKILL.md')
        self.assertEqual(self.commit_tool('beta', '-m', 'retire'), 0, self.lines)
        self.assertNotIn('skills/beta/SKILL.md', self.git(self.remote, 'ls-tree', '-r', '--name-only', 'main'))

    def test_nothing_changed_is_a_clean_exit(self):
        self.assertEqual(self.commit_tool('alpha', '-m', 'noop'), 0)
        self.assertEqual(self.lines, ['nothing to commit'])
        self.assertEqual(self.remote_log(), ['seed'])

    def test_a_privacy_hit_commits_nothing(self):
        self.write(self.here, 'skills/alpha/SKILL.md', f'mail {EMAIL}\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'oops'), 1)
        self.assertIn('SKILL.md:1: [email]', '\n'.join(self.lines))
        self.assertEqual(self.remote_log(), ['seed'])
        self.assertEqual(self.git(self.here, 'log', '--format=%s').splitlines(), ['seed'])

    def test_a_new_untracked_file_with_a_hit_commits_nothing(self):
        self.write(self.here, 'skills/alpha/scripts/new.py', f'# ask {EMAIL}\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'oops'), 1)
        self.assertIn('skills/alpha/scripts/new.py:1: [email]', '\n'.join(self.lines))
        self.assertEqual(self.remote_log(), ['seed'])

    def test_a_private_file_name_commits_nothing(self):
        self.write(self.here, 'skills/alpha/notes/Zebrafin.md', 'clean text\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'oops'), 1)
        self.assertIn('[clients]', '\n'.join(self.lines))
        self.assertEqual(self.remote_log(), ['seed'])

    def test_rebases_onto_another_machines_push(self):
        self.write(self.other, 'skills/alpha/SKILL.md', 'line 1 from the other machine\nline 2\nline 3\n')
        self.git(self.other, 'commit', '-q', '-am', 'Skill alpha: other')
        self.git(self.other, 'push', '-q', 'origin', 'main')
        self.write(self.here, 'skills/alpha/SKILL.md', 'line 1\nline 2\nline 3 from here\n')
        self.write(self.here, 'skills/beta/SKILL.md', 'beta dirty\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'here'), 0, self.lines)
        self.assertEqual(self.remote_log()[:2], ['Skill alpha: here', 'Skill alpha: other'])
        self.assertEqual(self.remote_file('skills/alpha/SKILL.md'), 'line 1 from the other machine\nline 2\nline 3 from here\n')
        self.assertEqual((self.here / 'skills' / 'beta' / 'SKILL.md').read_text(), 'beta dirty\n')

    def test_a_conflict_pushes_nothing_and_leaves_the_checkout_usable(self):
        self.write(self.other, 'skills/alpha/SKILL.md', 'line 1 THEIRS\nline 2\nline 3\n')
        self.git(self.other, 'commit', '-q', '-am', 'Skill alpha: theirs')
        self.git(self.other, 'push', '-q', 'origin', 'main')
        self.write(self.here, 'skills/alpha/SKILL.md', 'line 1 OURS\nline 2\nline 3\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'ours'), 1)
        self.assertIn('nothing pushed', self.lines[-1])
        self.assertEqual(self.remote_log()[0], 'Skill alpha: theirs')
        self.assertFalse((self.here / '.git' / 'rebase-merge').exists())
        self.assertEqual(self.git(self.here, 'log', '-1', '--format=%s'), 'Skill alpha: ours\n')

    def test_unknown_skill_and_dry_run(self):
        self.assertEqual(self.commit_tool('nope', '-m', 'x'), 1)
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('--dry-run', 'alpha', '-m', 'x'), 0)
        self.assertIn('would commit 1 path(s)', self.lines[0])
        self.assertEqual(self.remote_log(), ['seed'])

    def test_unreadable_rules_exit_2(self):
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.rules.unlink()
        self.assertEqual(self.commit_tool('alpha', '-m', 'x'), 2)
        self.assertEqual(self.remote_log(), ['seed'])


class RecordShaTest(Base):
    """The pushed sha is recorded with a stand-in registry on localhost; a failure is one warning and the push stays pushed."""
    def setUp(self):
        super().setUp()
        self.config = self.tmp / 'skills.toml'
        self.token = self.tmp / 'token'
        self.token.write_text('tok-123\n')
        os.environ['SKILLS_CONFIG'] = str(self.config)

    def configure(self, url):
        self.config.write_text(f'[agent_manager]\nnode_id = "node-test"\nnode_url = {json.dumps(url + "/heartbeat")}\n'
                               f'node_token_file = {json.dumps(str(self.token))}\n')

    def stand_in(self, status):
        seen = []

        class Handler(BaseHTTPRequestHandler):
            def do_POST(handler):
                n = int(handler.headers.get('Content-Length', 0))
                seen.append({'path': handler.path, 'auth': handler.headers.get('Authorization'),
                             'body': json.loads(handler.rfile.read(n))})
                handler.send_response(status)
                handler.end_headers()

            def log_message(handler, *a):
                pass

        srv = HTTPServer(('127.0.0.1', 0), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        self.addCleanup(srv.server_close)
        self.addCleanup(srv.shutdown)
        return srv, seen

    def closed_url(self):
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        port = s.getsockname()[1]
        s.close()
        return f'http://127.0.0.1:{port}'

    def warnings(self):
        return [line for line in self.lines if 'warning' in line]

    def test_push_records_the_sha_once(self):
        srv, seen = self.stand_in(200)
        self.configure(f'http://127.0.0.1:{srv.server_port}')
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'record'), 0, self.lines)
        sha = self.git(self.remote, 'rev-parse', 'main').strip()
        self.assertEqual(len(seen), 1)
        self.assertEqual(seen[0]['path'], '/skills-sha')
        self.assertEqual(seen[0]['body'], {'id': 'node-test', 'sha': sha})
        self.assertEqual(seen[0]['auth'], 'Bearer tok-123')
        self.assertEqual(self.warnings(), [])

    def test_a_refused_registry_warns_once_and_the_push_stands(self):
        srv, seen = self.stand_in(401)
        self.configure(f'http://127.0.0.1:{srv.server_port}')
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'refused'), 0, self.lines)
        self.assertEqual(len(seen), 1)
        self.assertEqual(len(self.warnings()), 1)
        self.assertIn('HTTPError', self.warnings()[0])
        self.assertNotIn('tok-123', '\n'.join(self.lines))
        self.assertEqual(self.remote_log()[0], 'Skill alpha: refused')

    def test_an_unreachable_registry_warns_once_and_the_push_stands(self):
        self.configure(self.closed_url())
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'down'), 0, self.lines)
        self.assertEqual(len(self.warnings()), 1)
        self.assertEqual(self.remote_log()[0], 'Skill alpha: down')

    def test_a_missing_token_file_warns_and_posts_nothing(self):
        srv, seen = self.stand_in(200)
        self.configure(f'http://127.0.0.1:{srv.server_port}')
        self.token.unlink()
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'notoken'), 0, self.lines)
        self.assertEqual(seen, [])
        self.assertEqual(len(self.warnings()), 1)

    def test_no_registry_configured_is_silent(self):
        self.write(self.here, 'skills/alpha/SKILL.md', 'changed\n')
        self.assertEqual(self.commit_tool('alpha', '-m', 'plain'), 0, self.lines)
        self.assertEqual(self.warnings(), [])
        self.assertTrue(self.lines[-1].startswith('pushed '))


if __name__ == '__main__':
    unittest.main()
