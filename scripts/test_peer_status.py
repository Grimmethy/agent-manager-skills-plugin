#!/usr/bin/env python3
"""Offline tests for peer_status.py. ssh is always a fake; the config and the state dir are temp paths."""
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import peer_status as ps  # noqa: E402

PEER_TOML = '[peers.box]\nssh = "box.example"\nsession_dir = "~/sessions"\nreply_file = "~/reply.txt"\n'


def remote_output(lock='no', sessions=(), reply=''):
    """The text the remote script prints, in the order parse_remote expects."""
    lines = ['@@LOCK', lock, '@@SESSIONS'] + [json.dumps(s) for s in sessions] + ['@@REPLY', reply]
    return '\n'.join(lines) + '\n'


class Base(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)
        self.config = self.dir / 'config.toml'
        self.config.write_text(PEER_TOML)
        self.state = self.dir / 'state'
        self.env = {ps.STATE_ENV: str(self.state)}
        self.reply = (0, '', '')
        self.calls = []

    def fake_ssh(self, cmd):
        self.calls.append(cmd)
        return self.reply

    def answer(self, out):
        self.reply = (0, out, '')

    def status(self, name='box'):
        return ps.status(name, str(self.config), self.env, self.fake_ssh, lambda: 2000.0)


class NameAndConfig(Base):
    def test_name_pattern(self):
        self.assertTrue(ps.NAME_OK.fullmatch('a.b_c-1'))
        self.assertIsNone(ps.NAME_OK.fullmatch('a/b'))
        self.assertIsNone(ps.NAME_OK.fullmatch('a b'))

    def test_bad_name_is_usage(self):
        # The table exists, so only the name check can refuse it (a prefix 'box' must not pass for 'box/x').
        self.config.write_text('[peers."box/x"]\nssh = "box.example"\nsession_dir = "~/s"\nreply_file = "~/r"\n')
        with self.assertRaises(ps.Usage) as cm:
            ps.load_peer('box/x', config=str(self.config), env=self.env)
        self.assertIn('letters, digits', str(cm.exception))

    def test_good_peer_loads(self):
        peer = ps.load_peer('box', config=str(self.config), env=self.env)
        self.assertEqual(peer['ssh'], 'box.example')
        self.assertEqual(peer['reply_file'], '~/reply.txt')

    def test_missing_table_is_usage_naming_it(self):
        self.config.write_text('[other]\nx = 1\n')
        with self.assertRaises(ps.Usage) as cm:
            ps.load_peer('box', config=str(self.config), env=self.env)
        self.assertIn('[peers.box]', str(cm.exception))

    def test_missing_key_is_usage_naming_it(self):
        self.config.write_text('[peers.box]\nssh = "box.example"\n')
        with self.assertRaises(ps.Usage) as cm:
            ps.load_peer('box', config=str(self.config), env=self.env)
        self.assertIn('session_dir', str(cm.exception))

    def test_missing_config_file_is_usage(self):
        with self.assertRaises(ps.Usage):
            ps.load_peer('box', config=str(self.dir / 'absent.toml'), env=self.env)

    def test_ssh_command_uses_alias_and_tail_bound(self):
        peer = ps.load_peer('box', config=str(self.config), env=self.env)
        cmd = ps.ssh_command(peer)
        self.assertEqual(cmd[0], 'ssh')
        self.assertIn('box.example', cmd)
        self.assertIn('BatchMode=yes', cmd)
        self.assertIn('tail -c 4096', cmd[-1])


class StateDir(Base):
    def test_env_names_the_dir(self):
        self.assertEqual(ps.state_dir(self.env), self.state)

    def test_default_dir_without_env(self):
        self.assertEqual(ps.state_dir({}), Path(os.path.expanduser(ps.DEFAULT_STATE_DIR)))
        self.assertEqual(ps.state_dir({}).name, 'peer-status')


class Status(Base):
    def test_idle_session(self):
        self.answer(remote_output('no', [{'name': 'box', 'status': 'idle', 'updatedAt': 1000000}], 'done\n'))
        r = self.status()
        self.assertTrue(r['reachable'])
        self.assertEqual(r['state'], 'idle')
        self.assertEqual(r['since'], 1000.0)
        self.assertEqual(r['reply'], 'done')
        self.assertEqual(r['locked'], 'no')

    def test_other_status_is_running(self):
        self.answer(remote_output('no', [{'name': 'box', 'status': 'busy', 'updatedAt': 1500000}], ''))
        r = self.status()
        self.assertEqual(r['state'], 'running')
        self.assertEqual(r['since'], 1500.0)
        self.assertEqual(r['rawStatus'], 'busy')

    def test_only_the_named_session_counts(self):
        self.answer(remote_output('no', [{'name': 'other', 'status': 'idle', 'updatedAt': 1}, {'name': 'box', 'status': 'busy', 'updatedAt': 2000}], ''))
        self.assertEqual(self.status()['state'], 'running')

    def test_no_session_is_unknown(self):
        self.answer(remote_output('no', [], ''))
        self.assertEqual(self.status()['state'], 'unknown')

    def test_lock_and_last_reply_line(self):
        self.answer(remote_output('yes', [{'name': 'box', 'status': 'idle', 'updatedAt': 1000000}], 'first\nlast line\n'))
        r = self.status()
        self.assertEqual(r['locked'], 'yes')
        self.assertEqual(r['reply'], 'last line')
        self.assertIn('LOCKED', ps.render(r))

    def test_exactly_one_ssh_call(self):
        self.answer(remote_output('no', [], ''))
        self.status()
        self.assertEqual(len(self.calls), 1)

    def test_unreachable_reports_last_good_read(self):
        ps.write_last_seen('box', 1000.0, self.env)
        self.reply = (255, '', 'ssh: Could not resolve hostname box.example\n')
        r = self.status()
        self.assertFalse(r['reachable'])
        self.assertEqual(r['lastReachable'], 1000.0)
        self.assertIn('Could not resolve', r['why'])

    def test_successful_read_records_time(self):
        self.answer(remote_output('no', [], ''))
        self.status()
        self.assertEqual(ps.read_last_seen('box', self.env), 2000.0)

    def test_render_fits_phone_width(self):
        self.answer(remote_output('no', [{'name': 'box', 'status': 'busy', 'updatedAt': 1500000}], 'x' * 300 + '\n'))
        for line in ps.render(self.status()).splitlines():
            self.assertLessEqual(len(line), ps.WIDTH)


class Main(Base):
    def run_main(self, *argv):
        out = io.StringIO()
        rc = ps.main([*argv, '--config', str(self.config)], env=self.env, ssh=self.fake_ssh, clock=lambda: 2000.0, out=out)
        return rc, out.getvalue()

    def test_unreachable_exits_1(self):
        ps.write_last_seen('box', 1000.0, self.env)
        self.reply = (255, '', 'ssh: no route\n')
        rc, text = self.run_main('box')
        self.assertEqual(rc, 1)
        self.assertIn('UNREACHABLE', text)
        self.assertIn('last read worked', text)

    def test_reachable_json_exits_0(self):
        self.answer(remote_output('no', [{'name': 'box', 'status': 'idle', 'updatedAt': 1000000}], 'ok\n'))
        rc, text = self.run_main('box', '--json')
        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(text)['state'], 'idle')

    def test_bad_name_exits_2_without_ssh(self):
        rc, _ = self.run_main('a/b')
        self.assertEqual(rc, 2)
        self.assertEqual(self.calls, [])


if __name__ == '__main__':
    unittest.main()
