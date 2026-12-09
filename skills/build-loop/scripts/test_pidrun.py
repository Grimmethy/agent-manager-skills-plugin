import os, sys, tempfile, unittest, time, json
os.environ['BUILD_LOOP_DIR'] = tempfile.mkdtemp()
sys.path.insert(0, os.path.dirname(__file__)); import pidrun
class T(unittest.TestCase):
    def test_start_stop_exact_pid(self):
        pid = pidrun.start('a', ['sleep', '60']); self.assertIsNotNone(pidrun.cmdline(pid))
        self.assertEqual(pidrun.stop('a'), 'stopped %d' % pid); time.sleep(0.3)
        self.assertFalse(os.path.exists(os.path.join(pidrun.D, 'a.json')))
    def test_refuses_when_pid_reused_by_another_command(self):
        pid = pidrun.start('b', ['sleep', '60'])
        f = os.path.join(pidrun.D, 'b.json'); json.dump({'pid': pid, 'cmdline': 'something else'}, open(f, 'w'))
        self.assertTrue(pidrun.stop('b').startswith('NOT KILLED')); self.assertIsNotNone(pidrun.cmdline(pid))
        os.kill(pid, 15)
    def test_missing_and_gone(self):
        self.assertTrue(pidrun.stop('nope').startswith('no pid file'))
        pid = pidrun.start('c', ['true']); time.sleep(0.5); self.assertEqual(pidrun.stop('c'), 'already gone')
unittest.main() if __name__ == '__main__' else None
