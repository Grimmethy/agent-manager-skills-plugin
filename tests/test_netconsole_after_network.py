"""Tests for scripts/netconsole_after_network.py: moves netconsole from the early module list into a NetworkManager up-event hook. Every path is a temporary folder; the hook is written but never executed."""
import contextlib
import io
import os
import shutil
import stat
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))
import netconsole_after_network as nca  # noqa: E402

OPTIONS = b'options netconsole netconsole=6665@10.0.0.5/enp3s0,6666@10.0.0.9/aa:bb:cc:dd:ee:ff\n'
ORIGINAL_MODULES = b'loop\nnetconsole\n'


def write(path, data):
    with open(path, 'wb') as handle:
        handle.write(data)


def read(path):
    with open(path, 'rb') as handle:
        return handle.read()


class NetconsoleAfterNetworkTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.modules = os.path.join(self.tmp, 'modules-load.d')
        self.hooks = os.path.join(self.tmp, 'dispatcher.d')
        self.state = os.path.join(self.tmp, 'state')
        self.options = os.path.join(self.tmp, 'netconsole.conf')
        self.module_file = os.path.join(self.modules, 'netconsole.conf')
        self.hook_file = os.path.join(self.hooks, 'netconsole-after-network')
        os.makedirs(self.modules)
        os.makedirs(self.hooks)
        write(self.module_file, ORIGINAL_MODULES)
        write(self.options, OPTIONS)

    def run_script(self, *extra, rights=True):
        argv = ['--modules-dir', self.modules, '--hook-dir', self.hooks,
                '--options-file', self.options, '--state-dir', self.state] + list(extra)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = nca.main(argv, rights=lambda: rights)
        return code, out.getvalue()

    def snapshot(self):
        files = {}
        for root, _dirs, names in os.walk(self.tmp):
            for name in names:
                path = os.path.join(root, name)
                files[path] = read(path)
        return files

    def test_dry_run_changes_nothing_and_lists_both_changes(self):
        before = self.snapshot()
        code, out = self.run_script()
        self.assertEqual(code, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertIn(self.module_file, out)
        self.assertIn(self.hook_file, out)
        self.assertIn('no file is changed', out)

    def test_apply_moves_load_into_hook_with_backup_outside_module_folder(self):
        code, _ = self.run_script('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(read(self.module_file), b'loop\n')
        self.assertEqual(os.listdir(self.modules), ['netconsole.conf'])
        self.assertEqual(read(os.path.join(self.state, 'netconsole.conf.bak')), ORIGINAL_MODULES)
        hook = read(self.hook_file).decode('utf-8')
        self.assertIn('IFACE_WANTED=enp3s0\n', hook)
        self.assertIn('[ "$2" = "up" ] || exit 0', hook)
        self.assertIn('modprobe netconsole', hook)
        self.assertNotIn('10.0.0', hook)
        self.assertNotIn('aa:bb', hook)
        self.assertTrue(os.stat(self.hook_file).st_mode & stat.S_IXUSR)

    def test_second_apply_changes_nothing(self):
        self.run_script('--apply')
        before = self.snapshot()
        code, out = self.run_script('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertIn('Already applied', out)

    def test_undo_restores_module_file_byte_for_byte(self):
        self.run_script('--apply')
        code, _ = self.run_script('--undo')
        self.assertEqual(code, 0)
        self.assertEqual(read(self.module_file), ORIGINAL_MODULES)
        self.assertFalse(os.path.exists(self.hook_file))

    def test_undo_without_backup_changes_nothing(self):
        before = self.snapshot()
        code, out = self.run_script('--undo')
        self.assertNotEqual(code, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertIn('No backup found', out)

    def test_no_netconsole_options_leaves_node_alone(self):
        write(self.options, b'options foo bar=1\n')
        before = self.snapshot()
        code, out = self.run_script('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertIn('left alone', out)

    def test_apply_without_rights_changes_nothing(self):
        before = self.snapshot()
        code, out = self.run_script('--apply', rights=False)
        self.assertNotEqual(code, 0)
        self.assertEqual(self.snapshot(), before)
        self.assertIn('administrator rights', out)


if __name__ == '__main__':
    unittest.main()
