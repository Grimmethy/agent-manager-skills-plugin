"""Tests for scripts/skill_reader.py (standard library only: python3 -m unittest discover -s tests).

Covers:
- Malformed input (missing frontmatter, missing name, missing pointer,
  empty file, missing file) returns an error value, never an empty record.
- Real SKILL.md fixtures (ceo, lot-matching, clear-reds, session-startup)
  parse the frontmatter (name, description, parents, rare) and the numbered
  Steps with their ``[automated by: ...]`` / ``[stays manual: ...]`` pointers.
- ``read_all`` walks a directory and separates successes from errors.
- The reader never uses a forbidden control primitive.

Every test uses a temporary directory; the real ``skills/`` tree is never
touched.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import skill_reader  # noqa: E402


def _make_skill(tmp, name, frontmatter_extra="", body="", rare=False):
    """Write a minimal SKILL.md under ``tmp`` and return its path."""
    d = tmp / name
    d.mkdir(parents=True, exist_ok=True)
    fm = "---\n"
    fm += f"name: {name}\n"
    if rare:
        fm += "rare: true\n"
    if frontmatter_extra:
        fm += frontmatter_extra + "\n"
    fm += "description: A test skill.\n---\n"
    fm += body
    f = d / "SKILL.md"
    f.write_text(fm)
    return f


CEO_BODY = """\
## Purpose
Owner, 2026-12-09: "What do we have in place for automated feature prioritization?"

## Steps
1. **Read the goals and weights** below before ranking or choosing work.
   [automated by: automatic-feature-ranking FF (a) scorer]
2. **Tag the entry with the goals it serves** (G-n) when it is filed.
   [automated by: automatic-feature-ranking FF (e) goal-fit tags]
3. **Score and re-rank when something changes** (new entry, merge, an entry turning red, a goal or weight edit, a repeat sighting); never on a timer.
   [automated by: automatic-feature-ranking FF (b) event triggers]
4. **Apply owner pins and stated orderings first**, then the scores.
   [stays manual: the owner's pins are the law]
"""

LOT_MATCHING_BODY = """\
## Purpose
Match loose inventory items to the purchase lot they came from.

## Steps
1. **Find candidate lots** in Books and the eBay purchase history.
   [automated by: inventory-matcher FF-1]
2. **Confirm by title, date, condition and order photo.**
   [stays manual: judgement of condition]
"""

CLEAR_REDS_BODY = """\
## Purpose
Clear the red (hard-stalled) features on the Feature Forge board.

## Steps
1. **Snapshot.** ``curl -s {FEATURE_FORGE}/api/features``.
   [automated by: stall-colours-on-the-board-... FF-3 for the owner's view; stays manual: starting the sweep]
2. **Find the stuck record(s)** per red.
   [stays manual until: invisible-information loop proposals cover it]
3. **Triage by cause, quick pass over ALL reds first.**
   [stays manual: the triage is judgement]
"""

SESSION_STARTUP_BODY = """\
## Purpose
Bring the system back and pick up where the last session stopped.

## Steps
1. **Look first.** ``bash scripts/startup_status.sh`` (read-only).
   [automated by: automatic-crash-recovery-... FF-1 1b]
2. **Dashboard.** If :7420 does not answer: ``bash dash.sh start``.
   [automated by: automatic-crash-recovery-... FF-1 (dashboard as a Restart=always user service)]
3. **Pipeline daemons.** If the watchdog, apply loop, review-runner or lanes are DOWN: ``bash scripts/launch.sh``.
   [stays manual: the owner may have stopped the pipeline intentionally]
"""


class MalformedInputTest(unittest.TestCase):
    """Malformed input must return an error value, never an empty record."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="skill-reader-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_missing_file(self):
        result = skill_reader.read(self.tmp / "nope" / "SKILL.md")
        self.assertIn("error", result)
        self.assertNotIn("name", result)

    def test_empty_file(self):
        f = _make_skill(self.tmp, "empty", body="")
        # overwrite with nothing
        f.write_text("")
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertEqual(result["error"], "empty file")

    def test_missing_opening_dash(self):
        f = self.tmp / "x" / "SKILL.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("name: x\ndescription: y\n---\n## Steps\n1. hi [stays manual: x]\n")
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertIn("opening", result["error"])

    def test_missing_closing_dash(self):
        f = self.tmp / "x" / "SKILL.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\nname: x\ndescription: y\nname: x\n")
        result = skill_reader.read(f)
        self.assertIn("error", result)

    def test_missing_name(self):
        f = _make_skill(self.tmp, "nope", frontmatter_extra="description: hi")
        # overwrite without name
        f.write_text("---\ndescription: hi\n---\n## Steps\n1. hi [stays manual: x]\n")
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertIn("no 'name'", result["error"])

    def test_missing_description(self):
        f = _make_skill(self.tmp, "nope", frontmatter_extra="name: nope")
        f.write_text("---\nname: nope\n---\n## Steps\n1. hi [stays manual: x]\n")
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertIn("no 'description'", result["error"])

    def test_step_without_pointer(self):
        f = _make_skill(
            self.tmp,
            "noptr",
            body="## Steps\n1. **Do a thing.**\n",
        )
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertIn("no pointer", result["error"])

    def test_duplicate_name(self):
        f = self.tmp / "dup" / "SKILL.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(
            "---\nname: dup\nname: dup2\ndescription: x\n---\n"
            "## Steps\n1. hi [stays manual: x]\n"
        )
        result = skill_reader.read(f)
        self.assertIn("error", result)
        self.assertIn("duplicate 'name'", result["error"])

    def test_returns_error_not_empty_record(self):
        """The contract: malformed input returns an error value, not an
        empty record."""
        f = self.tmp / "x" / "SKILL.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("not frontmatter at all\n")
        result = skill_reader.read(f)
        self.assertIsInstance(result, dict)
        self.assertIn("error", result)
        self.assertNotIn("steps", result)
        self.assertNotIn("name", result)


class RealFixtureTest(unittest.TestCase):
    """Parse the real SKILL.md fixtures shipped with the repo."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="skill-reader-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_ceo(self):
        f = _make_skill(self.tmp, "ceo", body=CEO_BODY)
        result = skill_reader.read(f)
        self.assertNotIn("error", result, result)
        self.assertEqual(result["name"], "ceo")
        self.assertEqual(result["parents"], [])
        self.assertEqual(result["rare"], False)
        self.assertEqual(len(result["steps"]), 4)
        self.assertEqual(result["steps"][0]["number"], 1)
        self.assertIn("automated by", result["steps"][0]["pointer"])
        self.assertIn("stays manual", result["steps"][3]["pointer"])

    def test_lot_matching_with_parents(self):
        f = _make_skill(
            self.tmp,
            "lot-matching",
            frontmatter_extra="parents: [Shopkeeper]",
            body=LOT_MATCHING_BODY,
        )
        result = skill_reader.read(f)
        self.assertNotIn("error", result, result)
        self.assertEqual(result["name"], "lot-matching")
        self.assertEqual(result["parents"], ["Shopkeeper"])
        self.assertEqual(len(result["steps"]), 2)
        self.assertIn("automated by", result["steps"][0]["pointer"])
        self.assertIn("stays manual", result["steps"][1]["pointer"])

    def test_clear_reds_multi_pointer_step(self):
        """A step whose pointer contains both automated and manual text."""
        f = _make_skill(
            self.tmp,
            "clear-reds",
            body=CLEAR_REDS_BODY,
        )
        result = skill_reader.read(f)
        self.assertNotIn("error", result, result)
        self.assertEqual(len(result["steps"]), 3)
        # Step 1 has a compound pointer (automated by ... ; stays manual ...)
        self.assertIn("automated by", result["steps"][0]["pointer"])
        self.assertIn("stays manual", result["steps"][0]["pointer"])

    def test_session_startup_rare(self):
        f = _make_skill(
            self.tmp,
            "session-startup",
            rare=True,
            body=SESSION_STARTUP_BODY,
        )
        result = skill_reader.read(f)
        self.assertNotIn("error", result, result)
        self.assertTrue(result["rare"])
        self.assertEqual(len(result["steps"]), 3)

    def test_bracketed_parents(self):
        f = _make_skill(
            self.tmp,
            "multi-parent",
            frontmatter_extra="parents: [CEO, Operator]",
            body="## Steps\n1. **Do.**\n   [stays manual: x]\n",
        )
        result = skill_reader.read(f)
        self.assertNotIn("error", result, result)
        self.assertEqual(result["parents"], ["CEO", "Operator"])

    def test_raw_is_preserved(self):
        f = _make_skill(self.tmp, "raw", body="## Hello\n")
        result = skill_reader.read(f)
        self.assertIn("raw", result)
        self.assertTrue(result["raw"].startswith("---"))
        self.assertIn("## Hello", result["raw"])


class ReadAllTest(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="skill-reader-test-"))
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_separates_successes_and_errors(self):
        _make_skill(self.tmp, "good", body="## Steps\n1. **X.**\n   [stays manual: y]\n")
        bad = self.tmp / "bad" / "SKILL.md"
        bad.parent.mkdir(parents=True, exist_ok=True)
        bad.write_text("---\nname: bad\ndescription: x\n---\n## Steps\n1. **X.**\n")  # no pointer
        successes, errors = skill_reader.read_all(self.tmp)
        self.assertEqual(len(successes), 1)
        self.assertEqual(successes[0]["name"], "good")
        self.assertEqual(len(errors), 1)
        self.assertEqual(errors[0][0], str(bad))
        self.assertIn("no pointer", errors[0][1])

    def test_nonexistent_root_returns_empty(self):
        successes, errors = skill_reader.read_all(self.tmp / "nope")
        self.assertEqual(successes, [])
        self.assertEqual(errors, [])


class NoForbiddenPrimitivesTest(unittest.TestCase):
    """The reader must not use setInterval/setTimeout/sleep/while(true)."""

    def _strip_docstring(self, source):
        """Return source with the leading module docstring removed, so the
        docstring itself (which mentions the forbidden tokens by name) does
        not trigger a false positive.

        Skips a leading shebang (``#!...``) and any blank lines before the
        docstring, since the source file under test may have either.
        """
        # Skip a leading shebang line, if present.
        if source.startswith("#!"):
            nl = source.find("\n")
            if nl != -1:
                source = source[nl + 1:]
        # Strip leading blank lines.
        source = source.lstrip("\n")
        if source.startswith('"""'):
            end = source.find('"""', 3)
            if end != -1:
                return source[end + 3:]
        if source.startswith("'''"):
            end = source.find("'''", 3)
            if end != -1:
                return source[end + 3:]
        return source

    def test_no_forbidden_in_source(self):
        source = (ROOT / "scripts" / "skill_reader.py").read_text()
        source = self._strip_docstring(source)
        for token in ("setInterval", "setTimeout", "sleep", "while (true)"):
            self.assertNotIn(
                token,
                source,
                f"'{token}' must not appear in skill_reader.py",
            )


class CLITest(unittest.TestCase):
    def test_no_args_returns_2(self):
        import subprocess

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "skill_reader.py")],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 2)

    def test_bad_file_returns_1(self):
        import subprocess

        result = subprocess.run(
            [sys.executable, str(ROOT / "scripts" / "skill_reader.py"), "/no/such/file"],
            capture_output=True,
            text=True,
        )
        self.assertEqual(result.returncode, 1)

    def test_good_file_emits_json(self):
        import subprocess

        tmp = Path(tempfile.mkdtemp())
        try:
            f = _make_skill(tmp, "cli", body="## Steps\n1. **X.**\n   [stays manual: y]\n")
            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts" / "skill_reader.py"), str(f)],
                capture_output=True,
                text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data[0]["name"], "cli")
        finally:
            shutil.rmtree(tmp, True)


if __name__ == "__main__":
    unittest.main()
