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


if __name__ == "__main__":
    unittest.main()
