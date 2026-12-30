"""Tests for restart_watchdog: cmdline, alive, in_settings_file and main().

Uses temp dirs only. os.kill, subprocess.Popen, time, alive() and /proc reads
are stubbed, so no real process is signalled or started and the real
agent-manager.env is never read.
"""
import io
import itertools
import os
import signal
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restart_watchdog  # noqa: E402

REAL_OPEN = open
REAL_READLINK = os.readlink


def proc_open(files):
    """open() replacement: /proc paths listed in files are served from memory, others go to the real open()."""
    def fake_open(path, mode="r", *args, **kwargs):
        p = str(path)
        if p.startswith("/proc/"):
            if p not in files:
                raise FileNotFoundError(p)
            data = files[p]
            return io.BytesIO(data) if "b" in mode else io.StringIO(data.decode())
        return REAL_OPEN(path, mode, *args, **kwargs)
    return fake_open


def fake_readlink(target):
    def fake(path, *args, **kwargs):
        if str(path).startswith("/proc/"):
            return target
        return REAL_READLINK(path, *args, **kwargs)
    return fake


class CmdlineAliveTest(unittest.TestCase):
    def test_cmdline_splits_on_nul_and_drops_empty_args(self):
        files = {"/proc/77/cmdline": b"python3\0/x/scripts/queue-watcher.sh\0watchdog\0\0"}
        with mock.patch.object(restart_watchdog, "open", proc_open(files), create=True):
            self.assertEqual(restart_watchdog.cmdline(77),
                             ["python3", "/x/scripts/queue-watcher.sh", "watchdog"])

    @unittest.skipUnless(os.path.exists("/proc/self/cmdline"), "needs /proc")
    def test_cmdline_of_own_process_is_a_nonempty_list(self):
        result = restart_watchdog.cmdline(os.getpid())
        self.assertIsInstance(result, list)
        self.assertTrue(result)

    def test_alive_missing_pid_is_false(self):
        with mock.patch.object(restart_watchdog, "open", proc_open({}), create=True):
            self.assertFalse(restart_watchdog.alive(77))

    def test_alive_zombie_is_false(self):
        files = {"/proc/77/stat": b"77 (sh) Z 1 0 0 0\n"}
        with mock.patch.object(restart_watchdog, "open", proc_open(files), create=True):
            self.assertFalse(restart_watchdog.alive(77))

    def test_alive_running_is_true(self):
        files = {"/proc/77/stat": b"77 (sh) S 1 0 0 0\n"}
        with mock.patch.object(restart_watchdog, "open", proc_open(files), create=True):
            self.assertTrue(restart_watchdog.alive(77))


class InSettingsFileTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = self._tmp.name
        os.makedirs(os.path.join(self.root, "scripts"))
        self.script = os.path.join(self.root, "scripts", "queue-watcher.sh")
        with open(self.script, "w") as f:
            f.write("")
        self.env_path = os.path.join(self.root, "agent-manager.env")

    def tearDown(self):
        self._tmp.cleanup()

    def write_env(self, data):
        mode = "wb" if isinstance(data, bytes) else "w"
        with open(self.env_path, mode) as f:
            f.write(data)

    def check(self, key, value):
        return restart_watchdog.in_settings_file(self.script, key, value)

    def test_bare_assignment_matches(self):
        self.write_env("FOO=bar\n")
        self.assertTrue(self.check("FOO", "bar"))

    def test_export_assignment_matches(self):
        self.write_env("export FOO=bar\n")
        self.assertTrue(self.check("FOO", "bar"))

    def test_different_value_is_false(self):
        self.write_env("FOO=bar\n")
        self.assertFalse(self.check("FOO", "baz"))

    def test_absent_key_is_false(self):
        self.write_env("OTHER=bar\n")
        self.assertFalse(self.check("FOO", "bar"))

    def test_commented_line_is_false(self):
        self.write_env("# FOO=bar\n")
        self.assertFalse(self.check("FOO", "bar"))

    def test_missing_file_is_false(self):
        self.assertFalse(self.check("FOO", "bar"))

    def test_last_assignment_decides(self):
        self.write_env("FOO=first\nFOO=second\n")
        self.assertTrue(self.check("FOO", "second"))
        self.assertFalse(self.check("FOO", "first"))

    def test_quoted_value_matches_unquoted(self):
        self.write_env('FOO="bar"\n')
        self.assertTrue(self.check("FOO", "bar"))

    def test_non_utf8_file_is_false(self):
        self.write_env(b"\xff\xfe FOO=bar\n")
        self.assertFalse(self.check("FOO", "bar"))


class MainTest(unittest.TestCase):
    """main() with the watchdog pid 77: signals, Popen and alive() are stubbed."""

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = os.path.realpath(self._tmp.name)
        os.makedirs(os.path.join(self.root, "scripts"))
        self.script = os.path.join(self.root, "scripts", "queue-watcher.sh")
        with open(self.script, "w") as f:
            f.write("")
        self.env_path = os.path.join(self.root, "agent-manager.env")
        self.pidfile = os.path.join(self.root, "queue-watchdog.pid")
        self.log = os.path.join(self.root, "queue-watchdog.log")
        with open(self.pidfile, "w") as f:
            f.write("77\n")

        self.cmd = [sys.executable, self.script, "watchdog"]
        self.files = {
            "/proc/77/cmdline": b"\0".join(s.encode() for s in self.cmd) + b"\0",
            "/proc/77/environ": b"PATH=/usr/bin\0KEEP=old\0",
        }

        mock.patch.object(restart_watchdog, "PIDFILE", self.pidfile).start()
        mock.patch.object(restart_watchdog, "LOG", self.log).start()
        mock.patch.object(restart_watchdog, "open", proc_open(self.files), create=True).start()
        mock.patch.object(os, "readlink", fake_readlink(self.root)).start()
        self.kill = mock.patch.object(os, "kill").start()
        self.popen = mock.patch.object(restart_watchdog.subprocess, "Popen").start()
        self.popen.return_value.pid = 4242
        self.popen.return_value.poll.return_value = None
        self.time = mock.patch.object(restart_watchdog, "time").start()
        self.time.time.side_effect = itertools.count(0, 50)
        self.alive = mock.patch.object(restart_watchdog, "alive").start()
        self.set_alive(1)
        self.addCleanup(mock.patch.stopall)

    def set_alive(self, true_calls):
        """alive() returns True for the first true_calls calls, then False."""
        calls = itertools.count()
        self.alive.side_effect = lambda pid: next(calls) < true_calls

    def run_main(self, *pairs):
        with mock.patch.object(sys, "argv", ["restart_watchdog.py", *pairs]):
            restart_watchdog.main()

    def test_refuses_pid_one_without_signalling(self):
        with open(self.pidfile, "w") as f:
            f.write("1\n")
        with self.assertRaises(SystemExit):
            self.run_main()
        self.kill.assert_not_called()
        self.popen.assert_not_called()

    def test_refuses_pid_that_is_not_the_watchdog(self):
        cases = {
            "wrong argument count": b"sleep\0300\0",
            "script is not queue-watcher.sh": b"python3\0/x/scripts/other.sh\0watchdog\0",
            "subcommand is not watchdog": b"python3\0/x/scripts/queue-watcher.sh\0stop\0",
        }
        for name, cmd in cases.items():
            with self.subTest(name):
                self.files["/proc/77/cmdline"] = cmd
                with self.assertRaises(SystemExit):
                    self.run_main()
                self.kill.assert_not_called()
                self.popen.assert_not_called()

    def test_term_then_kill_when_still_alive(self):
        self.set_alive(10**9)
        self.run_main()
        self.assertEqual(self.kill.call_args_list,
                         [mock.call(77, signal.SIGTERM), mock.call(77, signal.SIGKILL)])
        self.popen.assert_called_once()
        with open(self.pidfile) as f:
            self.assertEqual(f.read(), "4242\n")

    def test_term_only_when_watchdog_exits(self):
        self.set_alive(1)
        self.run_main()
        self.assertEqual(self.kill.call_args_list, [mock.call(77, signal.SIGTERM)])
        self.popen.assert_called_once()

    def test_restart_keeps_old_env_and_applies_key_value(self):
        self.run_main("KEEP=new")
        args, kwargs = self.popen.call_args
        self.assertEqual(args[0], self.cmd)
        self.assertEqual(kwargs["env"]["KEEP"], "new")
        self.assertEqual(kwargs["env"]["PATH"], "/usr/bin")
        self.assertEqual(kwargs["cwd"], self.root)
        self.assertTrue(kwargs["start_new_session"])

    def test_key_accepted_when_settings_file_has_exact_value(self):
        with open(self.env_path, "w") as f:
            f.write("FOO=bar\n")
        self.run_main("FOO=bar")
        kwargs = self.popen.call_args.kwargs
        self.assertEqual(kwargs["env"]["FOO"], "bar")

    def test_key_rejected_when_settings_file_has_other_value(self):
        with open(self.env_path, "w") as f:
            f.write("FOO=bar\n")
        with self.assertRaises(SystemExit):
            self.run_main("FOO=baz")
        self.kill.assert_not_called()
        self.popen.assert_not_called()

    def test_unknown_key_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_main("NEW=1")
        self.kill.assert_not_called()
        self.popen.assert_not_called()

    def test_argument_without_equals_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_main("KEEP")
        self.kill.assert_not_called()
        self.popen.assert_not_called()


if __name__ == "__main__":
    unittest.main()
