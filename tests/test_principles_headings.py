"""Structural check: one stable heading per principle, summary line first."""
import re
import unittest
from pathlib import Path

PAGE = Path(__file__).resolve().parent.parent / "skills" / "principles" / "SKILL.md"
HEADING = re.compile(r"^## P-(\d+) (\S.*)$")


class PrinciplesHeadings(unittest.TestCase):
    def setUp(self):
        self.lines = PAGE.read_text(encoding="utf-8").splitlines()
        self.heads = []
        for i, line in enumerate(self.lines):
            m = HEADING.match(line)
            if m:
                self.heads.append((i, int(m.group(1))))

    def test_no_bold_titles_remain(self):
        self.assertEqual([l for l in self.lines if l.startswith("**P-")], [])

    def test_headings_p1_to_p24_in_order(self):
        self.assertEqual([n for _, n in self.heads], list(range(1, 25)))

    def test_summary_and_bullets(self):
        for i, n in self.heads:
            end = next((j for j in range(i + 1, len(self.lines))
                        if self.lines[j].startswith("## ")), len(self.lines))
            block = self.lines[i + 1:end]
            summary = block[0].strip() if block else ""
            self.assertTrue(summary, f"P-{n}: summary line missing under heading")
            self.assertFalse(summary.startswith(("- ", "#", "**")),
                             f"P-{n}: first line is not a summary")
            self.assertTrue(any(l.startswith("- Plan question:") for l in block),
                            f"P-{n}: Plan question line missing")
            self.assertTrue(any(l.startswith("- Review check:") for l in block),
                            f"P-{n}: Review check line missing")


if __name__ == "__main__":
    unittest.main()
