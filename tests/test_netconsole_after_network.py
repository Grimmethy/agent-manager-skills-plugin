import importlib.util
import os
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'netconsole_after_network.py')
spec = importlib.util.spec_from_file_location('netconsole_after_network', SCRIPT)
nc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(nc)

OPTIONS = 'options netconsole netconsole=6665@192.0.2.10/eth0,6666@192.0.2.20/00:11:22:33:44:55\n'
MODULES = b'lo\nnetconsole\next4\n'
STRIPPED = b'lo\next4\n'


def snapshot(*folders):
    files = {}
    for folder in folders:
        for root, _, names in os.walk(folder):
            for name in names:
                path = os.path.join(root, name)
                with open(path, 'rb') as handle:
                    files[path] = handle.read()
    return files


class ParseTest(unittest.TestCase):
    def test_port_is_device_of_first_address_part(self):
        self.assertEqual(nc.parse_netconsole_device(OPTIONS), 'eth0')

    def test_no_netconsole_token_gives_none(self):
        self.assertIsNone(nc.parse_netconsole_device('options e1000e\n'))
        self.assertIsNone(nc.parse_netconsole_device('options netconsole\n'))


class NodeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = self.tmp.name
        self.modules = os.path.join(root, 'modules-load.d')
        self.dispatch = os.path.join(root, 'dispatcher.d')
        self.state = os.path.join(root, 'state')
        self.options = os.path.join(root, 'netconsole.conf')
        os.makedirs(self.modules)
        os.makedirs(self.dispatch)
        self.module_file = os.path.join(self.modules, 'netconsole.conf')
        self.backup = os.path.join(self.state, 'backup', 'netconsole.conf')
        self.hook = os.path.join(self.dispatch, nc.HOOK_NAME)
        self.write(self.module_file, MODULES)
        self.write(self.options, OPTIONS.encode('utf-8'))

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, path, data):
        with open(path, 'wb') as handle:
            handle.write(data)

    def read(self, path):
        with open(path, 'rb') as handle:
            return handle.read()

    def watched(self):
        return snapshot(self.modules, self.dispatch, self.state)

    def run_cmd(self, *extra, writable=None):
        out = []
        argv = ['--modules-dir', self.modules, '--dispatcher-dir', self.dispatch,
                '--options-file', self.options, '--state-dir', self.state, *extra]
        code = nc.main(argv, out=out.append, writable=writable)
        return code, ' '.join(out)

    def test_dry_run_changes_no_file_and_lists_both_changes(self):
        before = self.watched()
        code, text = self.run_cmd()
        self.assertEqual(code, 0)
        self.assertEqual(self.watched(), before)
        self.assertFalse(os.path.exists(self.state))
        self.assertIn('Remove the netconsole line', text)
        self.assertIn('Install the hook', text)
        self.assertIn('no longer sent', text)

    def test_apply_removes_early_load_and_keeps_backup_outside_modules(self):
        code, _ = self.run_cmd('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(self.read(self.module_file), STRIPPED)
        self.assertEqual(self.read(self.backup), MODULES)
        self.assertEqual(os.listdir(self.modules), ['netconsole.conf'])

    def test_apply_writes_hook_acting_only_on_up_for_named_port(self):
        self.run_cmd('--apply')
        with open(self.hook, 'r', encoding='utf-8') as handle:
            text = handle.read()
        self.assertIn('IFACE_WANTED=eth0', text)
        self.assertIn('[ "$2" = "up" ] || exit 0', text)
        self.assertEqual(text.count('"$2"'), 1)
        self.assertIn('modprobe netconsole', text)
        self.assertIn('logger', text)
        self.assertTrue(os.stat(self.hook).st_mode & 0o100)

    def test_second_apply_changes_nothing(self):
        self.run_cmd('--apply')
        before = self.watched()
        code, text = self.run_cmd('--apply')
        self.assertEqual(code, 0)
        self.assertEqual(self.watched(), before)
        self.assertIn('Nothing to change', text)

    def test_undo_restores_first_state_byte_for_byte(self):
        first = self.watched()
        self.run_cmd('--apply')
        code, _ = self.run_cmd('--undo')
        self.assertEqual(code, 0)
        self.assertEqual(self.watched(), first)

    def test_undo_without_apply_changes_nothing(self):
        before = self.watched()
        code, text = self.run_cmd('--undo')
        self.assertEqual(code, 1)
        self.assertIn('Nothing to undo', text)
        self.assertEqual(self.watched(), before)

    def test_node_without_netconsole_options_is_left_alone(self):
        self.write(self.options, b'options e1000e\n')
        before = self.watched()
        code, text = self.run_cmd('--apply')
        self.assertEqual(code, 1)
        self.assertIn('No netconsole options', text)
        self.assertEqual(self.watched(), before)

    def test_port_name_with_shell_characters_is_refused(self):
        self.write(self.options, b'options netconsole netconsole=6665@192.0.2.10/eth0;rm,6666@192.0.2.20/00:11:22:33:44:55\n')
        before = self.watched()
        code, text = self.run_cmd('--apply')
        self.assertEqual(code, 1)
        self.assertIn('not a plain interface name', text)
        self.assertEqual(self.watched(), before)

    def test_missing_rights_give_clear_message_and_change_nothing(self):
        before = self.watched()
        target = os.path.abspath(self.modules)
        code, text = self.run_cmd('--apply', writable=lambda p: os.path.abspath(p) != target)
        self.assertEqual(code, 1)
        self.assertIn('administrator rights', text)
        self.assertIn('Nothing was changed', text)
        self.assertEqual(self.watched(), before)

    def test_existing_backup_is_not_overwritten(self):
        os.makedirs(os.path.dirname(self.backup))
        self.write(self.backup, b'older original\n')
        before = self.watched()
        code, text = self.run_cmd('--apply')
        self.assertEqual(code, 1)
        self.assertIn('refusing to overwrite', text)
        self.assertEqual(self.watched(), before)


class ParseEdgeTest(unittest.TestCase):
    def test_first_address_part_without_slash_gives_none(self):
        text = 'options netconsole netconsole=6665@192.0.2.10,6666@192.0.2.20/eth1\n'
        self.assertIsNone(nc.parse_netconsole_device(text))

    def test_empty_device_after_slash_gives_none(self):
        text = 'options netconsole netconsole=6665@192.0.2.10/,6666@192.0.2.20/eth1\n'
        self.assertIsNone(nc.parse_netconsole_device(text))


class ModuleLineTest(unittest.TestCase):
    def test_strip_keeps_lines_that_only_contain_netconsole(self):
        data = b'netconsole-extra\nlo\n'
        self.assertEqual(nc.strip_module(data), data)

    def test_strip_removes_exact_line_with_surrounding_spaces(self):
        self.assertEqual(nc.strip_module(b'lo\n  netconsole  \next4\n'), b'lo\next4\n')

    def test_find_ignores_non_conf_files(self):
        with tempfile.TemporaryDirectory() as root:
            with open(os.path.join(root, 'netconsole.txt'), 'wb') as handle:
                handle.write(b'netconsole\n')
            self.assertIsNone(nc.find_module_file(root))

    def test_find_returns_none_for_missing_dir(self):
        with tempfile.TemporaryDirectory() as root:
            self.assertIsNone(nc.find_module_file(os.path.join(root, 'absent')))


class HookQuotingTest(unittest.TestCase):
    def test_hostile_port_name_is_shell_quoted_in_hook(self):
        text = nc.build_hook('eth0;touch x').decode('utf-8')
        self.assertIn("IFACE_WANTED='eth0;touch x'", text)
        self.assertNotIn('IFACE_WANTED=eth0;touch', text)

    def test_plain_port_name_is_written_as_is(self):
        text = nc.build_hook('eth0').decode('utf-8')
        self.assertIn('IFACE_WANTED=eth0\n', text)


if __name__ == '__main__':
    unittest.main()
