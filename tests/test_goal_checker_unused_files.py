"""unused_files.py on a small real git repo in a temporary folder."""
import contextlib, importlib.util, io, os, subprocess, tempfile, unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "goal-checker" / "scripts" / "unused_files.py"
spec = importlib.util.spec_from_file_location("unused_files", SCRIPT)
uf = importlib.util.module_from_spec(spec)
spec.loader.exec_module(uf)


class UnusedFilesTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = tmp.name
        self.git("init", "-q", "-b", "main")

    def git(self, *args, date="2026-06-02T12:00:00"):
        env = {**os.environ, "GIT_AUTHOR_DATE": date, "GIT_COMMITTER_DATE": date}
        subprocess.run(["git", "-C", self.repo, "-c", "user.name=t", "-c", "user.email=t", *args], check=True, env=env, capture_output=True)

    def commit(self, files, date="2026-06-02T12:00:00"):
        for name, text in files.items():
            path = Path(self.repo, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "x", date=date)

    def test_only_a_new_file_that_no_code_names_is_listed(self):
        self.commit({"src/old-dead.js": "", "src/app.js": ""}, date="2026-01-01T12:00:00")
        self.commit({"src/app.js": "require('./used-part.js')", "src/used-part.js": "", "src/lonely.js": "// lonely",
                     "src/lonely.test.js": "require('./lonely.js')", "tests/test_lonely.py": "lonely", "README.md": "lonely"})
        new, dead = uf.unused(self.repo, "2026-06-01")
        self.assertEqual(new, ["src/lonely.js", "src/used-part.js"])
        self.assertEqual(dead, ["src/lonely.js"])

    def test_a_longer_name_does_not_count_as_a_use(self):
        self.commit({"src/gate.js": "", "src/app.js": "gate_keeper()"})
        self.assertIn("src/gate.js", uf.unused(self.repo, "2026-06-01")[1])

    def test_a_folder_that_is_no_repo_is_reported_and_fails(self):
        with tempfile.TemporaryDirectory() as empty, contextlib.redirect_stderr(io.StringIO()) as err:
            self.assertEqual(uf.main([empty, "--since", "2026-06-01"]), 1)
        self.assertIn("could not check", err.getvalue())


if __name__ == "__main__":
    unittest.main()
