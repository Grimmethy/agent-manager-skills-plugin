"""Tests for scripts/peer_status.py (standard library only: python3 -m unittest discover -s tests).

ssh and the clock are fakes: no test reaches a real machine or reads the real time. The remote script itself is run once for real
against a temporary folder (with a fake loginctl on PATH) to prove its read-only shape and output sections.
"""
import io
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'scripts'))
import peer_status  # noqa: E402

NOW = 1_800_000_000.0
CONFIG = """
[placeholders]
REPOS = "/srv/r"

[peers.alpha]
ssh = "alpha-host"
session_dir = "~/sessions"
reply_file = "~/replies/out.md"
session_name = "alpha session"

[peers.beta]
ssh = "beta-host"
session_dir = "/d"
reply_file = "/r"
"""


def remote(lock='no', sessions=(), reply=''):
    body = ''.join(json.dumps(s) + '\n' for s in sessions)
    return f'@@LOCK\n{lock}\n@@SESSIONS\n{body}@@REPLY\n{reply}'


def session(name='alpha session', status='idle', updated=NOW - 3 * 3600):
    return {'name': name, 'status': status, 'updatedAt': int(updated * 1000)}


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='peer-status-test-'))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        (self.tmp / 'config.toml').write_text(CONFIG)
        self.env = {'SKILLS_CONFIG': str(self.tmp / 'config.toml'), 'HOME': str(self.tmp / 'home'),
                    peer_status.STATE_ENV: str(self.tmp / 'state')}
        self.calls = []

    def fake_ssh(self, code=0, out='', err=''):
        def run(cmd):
            self.calls.append(cmd)
            return code, out, err
        return run

    def run_main(self, *argv, **kw):
        buf, err = io.StringIO(), io.StringIO()
        old = sys.stderr
        sys.stderr = err
        try:
            code = peer_status.main(list(argv), env=self.env, out=buf, clock=lambda: NOW, **kw)
        finally:
            sys.stderr = old
        return code, buf.getvalue(), err.getvalue()


class ReadTest(Base):
    def test_idle_since_last_line_and_unlocked(self):
        out = remote('no', [session()], 'first\n\nlast reply line\n')
        code, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=out))
        self.assertEqual(code, 0)
        self.assertIn('alpha: idle since 2027-01-15 05:00Z (3h00m)', text)
        self.assertIn('screen: unlocked', text)
        self.assertIn('last: last reply line', text)
        self.assertNotIn('first', text)

    def test_busy_is_running_and_locked_is_shown(self):
        out = remote('yes', [session(status='busy', updated=NOW - 90)], 'x')
        code, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=out))
        self.assertIn('alpha: running since', text)
        self.assertIn('(1m)', text)
        self.assertIn('screen: LOCKED', text)

    def test_other_status_counts_as_running(self):
        out = remote('no', [session(status='waiting')], 'x')
        _, text, _ = self.run_main('alpha', '--json', ssh=self.fake_ssh(out=out))
        r = json.loads(text)
        self.assertEqual((r['state'], r['rawStatus']), ('running', 'waiting'))

    def test_lock_unknown_and_empty_reply(self):
        out = remote('unknown', [session()], '')
        _, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=out))
        self.assertIn('screen: unknown', text)
        self.assertIn('last: (reply file empty or missing)', text)

    def test_picks_the_named_session_and_the_newest_of_two(self):
        sessions = [session('other', 'busy', NOW - 10), session(status='busy', updated=NOW - 500), session(status='idle', updated=NOW - 100)]
        _, text, _ = self.run_main('alpha', '--json', ssh=self.fake_ssh(out=remote('no', sessions, 'x')))
        r = json.loads(text)
        self.assertEqual((r['state'], r['since']), ('idle', NOW - 100))

    def test_session_name_defaults_to_the_peer_name(self):
        out = remote('no', [session('beta', 'busy')], 'x')
        _, text, _ = self.run_main('beta', '--json', ssh=self.fake_ssh(out=out))
        self.assertEqual(json.loads(text)['state'], 'running')

    def test_no_such_session_is_unknown_not_idle(self):
        code, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=remote('no', [session('other')], 'x')))
        self.assertEqual(code, 0)
        self.assertIn('state unknown', text)
        self.assertNotIn('idle', text)

    def test_garbage_session_lines_are_skipped(self):
        out = '@@LOCK\nno\n@@SESSIONS\nnot json\n[1]\n' + json.dumps(session()) + '\n@@REPLY\nx'
        _, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=out))
        self.assertIn('alpha: idle', text)

    def test_output_fits_the_phone_width(self):
        long = 'word ' * 60
        _, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out=remote('no', [session()], long + 'z' * 100)))
        self.assertTrue(text.splitlines())
        self.assertTrue(all(len(line) <= peer_status.WIDTH for line in text.splitlines()), text)


class SshTest(Base):
    def test_command_has_connect_timeout_batchmode_and_the_configured_paths(self):
        self.run_main('alpha', ssh=self.fake_ssh(out=remote()))
        cmd = self.calls[0]
        self.assertEqual(cmd[:5], ['ssh', '-o', 'ConnectTimeout=8', '-o', 'BatchMode=yes'])
        self.assertEqual(cmd[5], 'alpha-host')
        self.assertIn("'~/sessions'", cmd[6])
        self.assertIn("'~/replies/out.md'", cmd[6])
        self.assertIn('tail -c 4096', cmd[6])

    def test_remote_script_writes_nothing(self):
        script = peer_status.REMOTE_SCRIPT
        for word in ('>>', 'rm ', 'mv ', 'tee', 'touch', 'mkdir', 'kill', 'sed -i', 'gsettings set', 'lock-session'):
            self.assertNotIn(word, script)
        self.assertEqual([ln for ln in script.splitlines() if '>' in ln and '/dev/null' not in ln], [])

    def test_remote_script_really_runs_read_only(self):
        d, r, bindir = self.tmp / 'sess', self.tmp / 'reply.md', self.tmp / 'bin'
        d.mkdir()
        bindir.mkdir()
        (d / '1.json').write_text(json.dumps(session()))
        (d / '2.key').write_text('SECRET-KEY')
        r.write_text('a\nreal last line\n')
        fake = bindir / 'loginctl'
        fake.write_text('#!/bin/sh\nif [ "$1" = list-sessions ]; then echo "c1 1000 u seat0"; else printf "Type=x11\\nActive=yes\\nLockedHint=yes\\n"; fi\n')
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        before = sorted(p.name for p in self.tmp.rglob('*'))
        env = dict(os.environ, PATH=f'{bindir}:{os.environ["PATH"]}')
        p = subprocess.run(['sh', '-c', peer_status.REMOTE_SCRIPT, '_', str(d), str(r)], capture_output=True, text=True, env=env)
        self.assertEqual(p.returncode, 0, p.stderr)
        self.assertEqual(sorted(x.name for x in self.tmp.rglob('*')), before)
        lock, sessions, reply = peer_status.parse_remote(p.stdout)
        self.assertEqual((lock, len(sessions), reply.strip().splitlines()[-1]), ('yes', 1, 'real last line'))
        self.assertNotIn('SECRET-KEY', p.stdout)

    def test_home_shorthand_is_expanded_on_the_peer(self):
        home = self.tmp / 'h'
        (home / 'sessions').mkdir(parents=True)
        (home / 'sessions' / '1.json').write_text(json.dumps(session()))
        (home / 'replies').mkdir()
        (home / 'replies' / 'out.md').write_text('hi\n')
        p = subprocess.run(['sh', '-c', peer_status.REMOTE_SCRIPT, '_', '~/sessions', '~/replies/out.md'], capture_output=True, text=True,
                           env=dict(os.environ, HOME=str(home)))
        lock, sessions, reply = peer_status.parse_remote(p.stdout)
        self.assertEqual((len(sessions), reply.strip()), (1, 'hi'))


class UnreachableTest(Base):
    def test_unreachable_says_so_with_the_ssh_reason_and_exit_1(self):
        code, text, _ = self.run_main('alpha', ssh=self.fake_ssh(code=255, err='ssh: connect to host x port 22: Connection timed out\n'))
        self.assertEqual(code, 1)
        self.assertIn('alpha: UNREACHABLE', text)
        self.assertIn('Connection timed out', ' '.join(text.split()))
        self.assertIn('never from this machine', text)

    def test_unreachable_after_a_good_read_names_since_when(self):
        self.run_main('alpha', ssh=self.fake_ssh(out=remote('no', [session()], 'x')))
        later = NOW + 7200
        buf = io.StringIO()
        code = peer_status.main(['alpha'], env=self.env, out=buf, clock=lambda: later, ssh=self.fake_ssh(code=255, err='timed out'))
        self.assertEqual(code, 1)
        self.assertIn('last read worked: 2027-01-15 08:00Z (2h00m ago)', ' '.join(buf.getvalue().split()))

    def test_a_failed_read_does_not_move_the_last_good_time(self):
        self.run_main('alpha', ssh=self.fake_ssh(out=remote('no', [session()], 'x')))
        self.run_main('alpha', ssh=self.fake_ssh(code=255, err='timed out'))
        self.assertEqual(peer_status.read_last_seen('alpha', self.env), NOW)

    def test_an_answer_in_the_wrong_shape_counts_as_unreachable(self):
        code, text, _ = self.run_main('alpha', ssh=self.fake_ssh(out='hello'))
        self.assertEqual(code, 1)
        self.assertIn('unexpected shape', ' '.join(text.split()))


class ConfigTest(Base):
    def test_unknown_peer_is_a_usage_error_with_no_ssh(self):
        code, _, err = self.run_main('nobody', ssh=self.fake_ssh(out=remote()))
        self.assertEqual(code, 2)
        self.assertIn('[peers.nobody]', err)
        self.assertEqual(self.calls, [])

    def test_missing_key_is_named(self):
        (self.tmp / 'config.toml').write_text('[peers.gamma]\nssh = "g"\n')
        code, _, err = self.run_main('gamma', ssh=self.fake_ssh())
        self.assertEqual(code, 2)
        self.assertIn('session_dir', err)

    def test_peer_name_with_odd_characters_is_refused(self):
        code, _, err = self.run_main('../x', ssh=self.fake_ssh())
        self.assertEqual(code, 2)
        self.assertEqual(self.calls, [])

    def test_example_config_documents_a_peer_table(self):
        import tomllib
        data = tomllib.loads((ROOT / 'config.example.toml').read_text())
        for key in ('ssh', 'session_dir', 'reply_file'):
            self.assertIn(key, data['peers']['example'])


if __name__ == '__main__':
    unittest.main()
