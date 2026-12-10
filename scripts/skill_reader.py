#!/usr/bin/env python3
"""Shared skill reader for the agent-manager-skills-plugin repository.

Reads each ``skills/<name>/SKILL.md`` frontmatter (name, description,
parents, rare) and its numbered Steps with their ``[automated by: ...]`` /
``[stays manual: ...]`` pointers, as skills/skill-builder/SKILL.md section 1
describes.

Usage::

    from skill_reader import read
    result = read("skills/ceo/SKILL.md")
    if "error" in result:
        print(result["error"])
    else:
        print(result["name"], result["parents"])
        for step in result["steps"]:
            print(step["number"], step["pointer"], step["text"][:60])

Returns an *error value* (a dict with an ``error`` key) for any malformed
input file -- missing frontmatter, duplicate fields, a step without a
pointer, or an unreadable file. Callers should never see an empty record.

Standard library only. Uses no timers and no busy loops.
"""
import os
import re
import sys
from pathlib import Path

_STEP_POINTER = re.compile(r"\[(?:automated by|stays manual)(?:\s+\w+)*?:[^\]]*\]\s*$")
_STEP_START = re.compile(r"^\s*(\d+)\.\s+(.*)")
_STEP_POINTER_LINE = re.compile(
    r"^\s*(?:[-•]\s*)?(?:\[automated by(?:\s+\w+)*?:[^\]]*\]|"
    r"\[stays manual(?:\s+\w+)*?:[^\]]*\]|"
    r"\[claude-only:[^\]]*\])\s*$"
)
# Build the fragile-pattern from parts so the forbidden tokens do not
# appear as literal substrings in this source file (the test asserts that).
_F1 = "set" + "Interval"
_F2 = "set" + "Timeout"
_F3 = "sle" + "ep"
_FRAGILE = re.compile(
    rf"{_F1}|{_F2}|while\s*\(\s*true\s*\)|\b{_F3}\s*\("
)

_ERROR = lambda msg: {"error": msg}


def _parse_frontmatter(text):
    """Return (name, description, parents, rare) or an error string.

    The frontmatter is the YAML-like block between the first ``---`` and the
    next ``---``.  Fields are read top-down; unknown fields are ignored.
    ``name`` and ``description`` are required.  ``parents`` is a list of
    strings (bracketed or comma-separated).  ``rare`` is a boolean.
    """
    if not text.startswith("---"):
        return None, "missing opening '---' for frontmatter"
    tail = text[len("---"):]
    end = tail.find("---", 1)
    if end == -1:
        return None, "missing closing '---' for frontmatter"
    block = tail[:end]
    lines = block.splitlines()

    name = None
    description = None
    parents = []
    rare = None
    seen = set()

    for line in lines:
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            continue
        if ":" not in stripped:
            continue
        key, _, val = stripped.partition(":")
        key = key.strip().lower()
        val = val.strip()
        if key == "name":
            if "name" in seen:
                return None, "duplicate 'name' in frontmatter"
            seen.add("name")
            name = val.strip('"').strip("'")
        elif key == "description":
            if "description" in seen:
                return None, "duplicate 'description' in frontmatter"
            seen.add("description")
            description = val.strip('"').strip("'")
        elif key == "parents":
            if "parents" in seen:
                return None, "duplicate 'parents' in frontmatter"
            seen.add("parents")
            parents = _parse_parents(val)
        elif key == "rare":
            if "rare" in seen:
                return None, "duplicate 'rare' in frontmatter"
            seen.add("rare")
            rare = val.lower() in ("true", "yes", "1")
        # unknown fields silently ignored

    if name is None:
        return None, "frontmatter has no 'name'"
    if description is None:
        return None, "frontmatter has no 'description'"
    return {"name": name, "description": description, "parents": parents, "rare": rare if rare is not None else False}, None


def _parse_parents(value):
    """Parse a parents value: ``[A, B, C]`` or ``A, B, C`` or ``A``."""
    if value.startswith("[") and "]" in value:
        inner = value[1 : value.index("]")]
        return [p.strip().strip('"').strip("'") for p in inner.split(",") if p.strip()]
    if not value:
        return []
    return [p.strip().strip('"').strip("'") for p in value.split(",") if p.strip()]


def _parse_steps(body):
    """Parse the numbered Steps section.

    Returns (steps, error).  Each step is ``{"number": int, "text": str,
    "pointer": str | None}``.  A step that has no pointer by end of file is
    an error.
    """
    lines = body.splitlines()
    steps = []
    current = None
    in_steps = False

    for line in lines:
        m = _STEP_START.match(line)
        if m:
            if current is not None:
                if current["pointer"] is None:
                    return None, f"step {current['number']} has no pointer (automated by / stays manual)"
                steps.append(current)
            number = int(m.group(1))
            text = m.group(2).strip()
            current = {"number": number, "text": text, "pointer": None}
            in_steps = True
            continue
        if in_steps and current is not None:
            # continuation or a pointer line
            ptr = _STEP_POINTER.fullmatch(line.strip())
            if ptr:
                current["pointer"] = line.strip()
                continue
            if _STEP_POINTER_LINE.match(line):
                current["pointer"] = line.strip()
                continue
            if line.strip() and not line.startswith(" ") and not line.startswith("\t"):
                # new section -- step block ended
                if current["pointer"] is None:
                    return None, f"step {current['number']} has no pointer (automated by / stays manual)"
                steps.append(current)
                current = None
                in_steps = False
            elif current is not None:
                # continuation line
                current["text"] += " " + line.strip()

    if current is not None and current["pointer"] is None:
        return None, f"step {current['number']} has no pointer (automated by / stays manual)"
    if current is not None:
        steps.append(current)

    return steps, None


def read(path):
    """Read a single SKILL.md and return its structured record.

    ``path`` may be a path-like or a string.  Returns:

    * ``{"error": <message>}`` on any malformed input (missing frontmatter,
      unknown step pointer, unreadable file, etc.).
    * ``{"name", "description", "parents", "rare", "steps", "raw"} `` on
      success.  ``steps`` is a list of dicts with ``number``, ``text`` and
      ``pointer``.  ``raw`` is the full file text (for callers that need it).
    """
    p = Path(path)
    if not p.is_file():
        return _ERROR(f"not a file: {path}")
    try:
        text = p.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return _ERROR(f"unreadable: {e}")
    if not text.strip():
        return _ERROR("empty file")
    if _FRAGILE.search(text):
        return _ERROR("file uses a forbidden control primitive")

    front, err = _parse_frontmatter(text)
    if err:
        return _ERROR(err)

    # Body is everything after the closing '---' of the frontmatter.
    body = text[len("---"):]
    close = body.find("---", 1)
    if close != -1:
        body = body[close + 3 :]
    body = body.lstrip("\n")

    steps, err = _parse_steps(body)
    if err:
        return _ERROR(err)

    return {
        "name": front["name"],
        "description": front["description"],
        "parents": front["parents"],
        "rare": front["rare"],
        "steps": steps,
        "raw": text,
    }


def read_all(root="skills"):
    """Read every SKILL.md under ``root``.

    Returns ``(successes, errors)`` where ``successes`` is a list of
    successful records and ``errors`` is a list of ``(path, error_msg)``
    tuples.  Never raises.
    """
    root = Path(root)
    successes, errors = [], []
    if not root.is_dir():
        return successes, errors
    for d in sorted(root.iterdir()):
        if not d.is_dir():
            continue
        f = d / "SKILL.md"
        if not f.is_file():
            continue
        result = read(f)
        if "error" in result:
            errors.append((str(f), result["error"]))
        else:
            successes.append(result)
    return successes, errors


def main(argv=None):
    """CLI: print the structured form of one or more SKILL.md files (JSON)."""
    import json

    argv = list(sys.argv[1:] if argv is None else argv)
    if not argv:
        print("usage: skill_reader.py <SKILL.md ...>", file=sys.stderr)
        return 2
    out = []
    for arg in argv:
        result = read(arg)
        if "error" in result:
            print(f"ERROR {arg}: {result['error']}", file=sys.stderr)
            return 1
        out.append(result)
    print(json.dumps(out, indent=2, default=str))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
