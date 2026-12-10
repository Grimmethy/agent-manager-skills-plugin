"""Validate the skills/roles/ROLES.md hierarchy.

Rules enforced:
  1. Every parent ID in ROLES.md references an existing skill directory
     under skills/<id>/.
  2. No circular dependencies in the parent chain.
  3. Each skill referenced in ROLES.md has a SKILL.md file.

Exit code 0 = valid; non-zero with an error message on stderr otherwise.
"""

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent
ROLES_FILE = ROOT / "skills" / "roles" / "ROLES.md"
SKILLS_DIR = ROOT / "skills"


def parse_roles(text: str) -> list[dict]:
    """Parse the YAML-like entries from ROLES.md into a list of dicts."""
    entries = []
    current: dict | None = None
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- id:"):
            if current is not None:
                entries.append(current)
            current = {"id": stripped.split(":", 1)[1].strip().strip('"').strip("'")}
        elif current is not None and stripped.startswith("role:"):
            current["role"] = stripped.split(":", 1)[1].strip().strip('"').strip("'")
        elif current is not None and stripped.startswith("parents:"):
            parents_str = stripped.split(":", 1)[1].strip()
            # Parse array like [ceo, principles] or []
            parents_str = parents_str.strip("[]")
            if parents_str:
                current["parents"] = [
                    p.strip().strip('"').strip("'")
                    for p in parents_str.split(",")
                    if p.strip()
                ]
            else:
                current["parents"] = []
        elif current is not None and stripped.startswith("state:"):
            current["state"] = stripped.split(":", 1)[1].strip().strip('"').strip("'")
    if current is not None:
        entries.append(current)
    return entries


def validate() -> list[str]:
    """Return a list of error strings; empty means valid."""
    errors: list[str] = []

    if not ROLES_FILE.exists():
        return [f"ROLES.md not found at {ROLES_FILE}"]

    text = ROLES_FILE.read_text(encoding="utf-8")
    entries = parse_roles(text)

    if not entries:
        return ["ROLES.md contains no skill entries"]

    seen_ids = {e["id"] for e in entries}

    for entry in entries:
        skill_dir = SKILLS_DIR / entry["id"]
        if not skill_dir.is_dir():
            errors.append(
                f"Skill directory missing for '{entry['id']}' "
                f"(expected {skill_dir})"
            )
        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            errors.append(
                f"Missing SKILL.md for skill '{entry['id']}' "
                f"({skill_md})"
            )
        for parent in entry.get("parents", []):
            if parent not in seen_ids:
                errors.append(
                    f"Skill '{entry['id']}' references unknown parent '{parent}'"
                )

    # Check for circular dependencies via DFS
    adj: dict[str, list[str]] = {}
    for entry in entries:
        adj[entry["id"]] = entry.get("parents", [])

    def has_cycle(node: str, visited: set[str], stack: set[str]) -> bool:
        visited.add(node)
        stack.add(node)
        for neighbor in adj.get(node, []):
            if neighbor not in visited:
                if has_cycle(neighbor, visited, stack):
                    return True
            elif neighbor in stack:
                return True
        stack.discard(node)
        return False

    visited: set[str] = set()
    for node in adj:
        if node not in visited:
            if has_cycle(node, visited, set()):
                errors.append(f"Circular dependency detected involving '{node}'")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for err in errors:
            print(f"ERROR: {err}", file=sys.stderr)
        return 1
    print("ROLES.md: valid")
    return 0


if __name__ == "__main__":
    sys.exit(main())
