"""Tests for mutate.py. Runs on a temp copy only; no network, no real repo files."""
import json, os, stat, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
MUTATE = os.path.join(HERE, "mutate.py")


class MutateTest(unittest.TestCase):
    def test_two_mutations_report_and_restore(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as home:
            # mutate.py wraps every test run in ~/.claude/.../boxed.sh; stub it under a temp HOME.
            box_dir = os.path.join(home, ".claude", "skills", "feature-manager", "scripts")
            os.makedirs(box_dir)
            box = os.path.join(box_dir, "boxed.sh")
            with open(box, "w") as fh:
                fh.write('#!/bin/sh\nexec "$@"\n')
            os.chmod(box, stat.S_IRWXU)

            target = os.path.join(work, "target.py")
            original = "x = 1\ny = 2\n"
            with open(target, "w") as fh:
                fh.write(original)

            muts_path = os.path.join(work, "muts.json")
            with open(muts_path, "w") as fh:
                json.dump([["x = 1", "x = 3"], ["y = 2", "y = 4"]], fh)

            # Fails (catches) only when the 'x = 3' mutant is on disk; passes for the 'y = 4' mutant.
            cmd = "! grep -q 'x = 3' target.py"
            env = dict(os.environ, HOME=home)
            r = subprocess.run(
                [sys.executable, MUTATE, "--dir", work, "--file", "target.py",
                 "--cmd", cmd, "--muts", muts_path],
                capture_output=True, text=True, env=env, timeout=120,
            )

            lines = r.stdout.strip().splitlines()
            self.assertEqual(lines[0], "caught    'x = 1'")
            self.assertEqual(lines[1], "SURVIVED  'y = 2'")
            self.assertEqual(lines[2], "mutations applied=2 survivors=1 missing=0")
            self.assertEqual(r.returncode, 1)
            # The file is restored after the run.
            with open(target) as fh:
                self.assertEqual(fh.read(), original)


    def _stub_env(self, home):
        box_dir = os.path.join(home, ".claude", "skills", "feature-manager", "scripts")
        os.makedirs(box_dir)
        box = os.path.join(box_dir, "boxed.sh")
        with open(box, "w") as fh:
            fh.write('#!/bin/sh\nexec "$@"\n')
        os.chmod(box, stat.S_IRWXU)

    def _run(self, work, home, cmd, muts_path):
        env = dict(os.environ, HOME=home)
        return subprocess.run(
            [sys.executable, MUTATE, "--dir", work, "--file", "target.py",
             "--cmd", cmd, "--muts", muts_path],
            capture_output=True, text=True, env=env, timeout=120,
        )

    def test_three_applied_mutations_report_each_and_restore(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as home:
            self._stub_env(home)
            target = os.path.join(work, "target.py")
            original = "x = 1\ny = 2\nz = 3\n"
            with open(target, "w") as fh:
                fh.write(original)
            muts_path = os.path.join(work, "muts.json")
            with open(muts_path, "w") as fh:
                json.dump([["x = 1", "x = 3"], ["y = 2", "y = 4"], ["z = 3", "z = 5"]], fh)

            # Fails (catches) when the 'x = 3' or 'y = 4' mutant is on disk; passes for the 'z = 5' mutant.
            cmd = "! grep -qE 'x = 3|y = 4' target.py"
            r = self._run(work, home, cmd, muts_path)

            lines = r.stdout.strip().splitlines()
            self.assertEqual(lines[0], "caught    'x = 1'")
            self.assertEqual(lines[1], "caught    'y = 2'")
            self.assertEqual(lines[2], "SURVIVED  'z = 3'")
            self.assertEqual(lines[3], "mutations applied=3 survivors=1 missing=0")
            self.assertEqual(r.returncode, 1)
            with open(target) as fh:
                self.assertEqual(fh.read(), original)

    def test_all_patterns_missing_exits_2(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as home:
            self._stub_env(home)
            target = os.path.join(work, "target.py")
            original = "x = 1\n"
            with open(target, "w") as fh:
                fh.write(original)
            muts_path = os.path.join(work, "muts.json")
            with open(muts_path, "w") as fh:
                json.dump([["nope = 1", "x = 2"], ["also absent", "y = 1"]], fh)

            # Nothing applies, so the test command never runs.
            r = self._run(work, home, "false", muts_path)

            lines = r.stdout.strip().splitlines()
            self.assertEqual(lines[0], "MISSING   'nope = 1'")
            self.assertEqual(lines[1], "MISSING   'also absent'")
            self.assertEqual(lines[2], "mutations applied=0 survivors=0 missing=2")
            self.assertEqual(r.returncode, 2)
            with open(target) as fh:
                self.assertEqual(fh.read(), original)


if __name__ == "__main__":
    unittest.main()
