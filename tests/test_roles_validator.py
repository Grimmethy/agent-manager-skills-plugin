"""Tests for skills/roles/validate_roles.py."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
VALIDATE = ROOT / "skills" / "roles" / "validate_roles.py"


def _monkeypatch_vr(tmp: Path):
    """Monkeypatch validate_roles module to point at a temp dir.

    Returns a cleanup callable that restores the originals.
    """
    import skills.roles.validate_roles as vr

    original_root = vr.ROOT
    original_roles_file = vr.ROLES_FILE
    original_skills_dir = vr.SKILLS_DIR

    vr.ROOT = tmp
    vr.ROLES_FILE = tmp / "skills" / "roles" / "ROLES.md"
    vr.SKILLS_DIR = tmp / "skills"

    def cleanup():
        vr.ROOT = original_root
        vr.ROLES_FILE = original_roles_file
        vr.SKILLS_DIR = original_skills_dir

    return cleanup


class TestValidateRoles(unittest.TestCase):
    """Test the roles validator."""

    def test_valid_roles_exit_zero(self):
        """Running validate_roles.py against the current repo should exit 0."""
        result = subprocess.run(
            [sys.executable, str(VALIDATE)],
            capture_output=True,
            text=True,
        )
        self.assertEqual(
            result.returncode, 0,
            msg=f"Expected exit 0, got {result.returncode}\nstderr: {result.stderr}\nstdout: {result.stdout}",
        )

    def test_missing_roles_file(self):
        """If ROLES.md is missing, the validator should fail."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            # Create a fake repo structure WITHOUT ROLES.md
            skills_dir = tmp / "skills"
            skills_dir.mkdir()
            (skills_dir / "test-skill").mkdir()
            (skills_dir / "test-skill" / "SKILL.md").write_text("# Test")

            # Create roles dir but do NOT create ROLES.md
            roles_dir = skills_dir / "roles"
            roles_dir.mkdir()

            cleanup = _monkeypatch_vr(tmp)
            try:
                import skills.roles.validate_roles as vr
                errors = vr.validate()
                self.assertTrue(
                    any("not found" in e.lower() for e in errors),
                    msg=f"Expected 'not found' error, got: {errors}",
                )
            finally:
                cleanup()

    def test_broken_parent_reference(self):
        """A parent ID that does not exist should be caught."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            skills_dir = tmp / "skills"
            skills_dir.mkdir()

            # Create two skill dirs
            (skills_dir / "skill-a").mkdir()
            (skills_dir / "skill-a" / "SKILL.md").write_text("# A")
            (skills_dir / "skill-b").mkdir()
            (skills_dir / "skill-b" / "SKILL.md").write_text("# B")

            roles_content = """
- id: skill-a
  role: Skill A
  parents: [nonexistent-parent]
  state: ready

- id: skill-b
  role: Skill B
  parents: []
  state: ready
"""
            roles_dir = skills_dir / "roles"
            roles_dir.mkdir()
            (roles_dir / "ROLES.md").write_text(roles_content)

            cleanup = _monkeypatch_vr(tmp)
            try:
                import skills.roles.validate_roles as vr
                errors = vr.validate()
                self.assertTrue(
                    any("unknown parent" in e for e in errors),
                    msg=f"Expected 'unknown parent' error, got: {errors}",
                )
            finally:
                cleanup()

    def test_missing_skill_md(self):
        """A skill without SKILL.md should be caught."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            skills_dir = tmp / "skills"
            skills_dir.mkdir()

            # Create a skill dir WITHOUT SKILL.md
            (skills_dir / "bare-skill").mkdir()

            roles_content = """
- id: bare-skill
  role: Bare Skill
  parents: []
  state: ready
"""
            roles_dir = skills_dir / "roles"
            roles_dir.mkdir()
            (roles_dir / "ROLES.md").write_text(roles_content)

            cleanup = _monkeypatch_vr(tmp)
            try:
                import skills.roles.validate_roles as vr
                errors = vr.validate()
                self.assertTrue(
                    any("Missing SKILL.md" in e for e in errors),
                    msg=f"Expected 'Missing SKILL.md' error, got: {errors}",
                )
            finally:
                cleanup()

    def test_circular_dependency(self):
        """A circular parent chain should be caught."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            skills_dir = tmp / "skills"
            skills_dir.mkdir()

            # Create skill dirs
            for sid in ["alpha", "beta", "gamma"]:
                (skills_dir / sid).mkdir()
                (skills_dir / sid / "SKILL.md").write_text(f"# {sid}")

            roles_content = """
- id: alpha
  role: Alpha
  parents: [gamma]
  state: ready

- id: beta
  role: Beta
  parents: [alpha]
  state: ready

- id: gamma
  role: Gamma
  parents: [beta]
  state: ready
"""
            roles_dir = skills_dir / "roles"
            roles_dir.mkdir()
            (roles_dir / "ROLES.md").write_text(roles_content)

            cleanup = _monkeypatch_vr(tmp)
            try:
                import skills.roles.validate_roles as vr
                errors = vr.validate()
                self.assertTrue(
                    any("Circular dependency" in e for e in errors),
                    msg=f"Expected 'Circular dependency' error, got: {errors}",
                )
            finally:
                cleanup()

    def test_feature_request_handler_under_developer(self):
        """ROLES.md should list feature-request-handler under developer."""
        import skills.roles.validate_roles as vr

        text = vr.ROLES_FILE.read_text(encoding="utf-8")
        entries = [e for e in vr.parse_roles(text) if e.get("id") == "feature-request-handler"]
        self.assertEqual(len(entries), 1, msg=f"Expected one feature-request-handler entry, got: {entries}")
        entry = entries[0]
        self.assertEqual(entry.get("role"), "Feature Request Handler")
        self.assertEqual(entry.get("parents"), ["developer"])
        self.assertEqual(entry.get("state"), "draft")
        self.assertEqual(vr.validate(), [])


if __name__ == "__main__":
    unittest.main()
