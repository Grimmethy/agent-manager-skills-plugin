"""Tests for restart_watchdog.in_settings_file. Uses temp dirs only; never calls main()."""
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import restart_watchdog  # noqa: E402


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


if __name__ == "__main__":
    unittest.main()
