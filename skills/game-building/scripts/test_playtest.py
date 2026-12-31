"""Tests of playtest.py. Run from this directory: python3 -B -m unittest test_playtest

The test pages are written to a temp folder and loaded from file:// URLs, so no network is used.
The browser tests are skipped when Playwright or its Chromium is not installed.
"""
import json
import pathlib
import subprocess
import sys
import tempfile
import unittest

HERE = pathlib.Path(__file__).resolve().parent
SCRIPT = HERE / "playtest.py"

PAGE = """<!doctype html><html><body style="margin:0">
<div id="stick" style="position:absolute;left:20px;top:120px;width:80px;height:80px;background:#aaa"></div>
<button id="pd" style="position:absolute;left:300px;top:120px;width:120px;height:80px">pointer</button>
<button id="ck" style="position:absolute;left:500px;top:120px;width:120px;height:80px">click</button>
<script>
document.getElementById('pd').addEventListener('pointerdown', () => {});
document.getElementById('ck').addEventListener('click', () => {});
</script></body></html>"""

ERROR_PAGE = """<!doctype html><html><body>
<button id="pd">pointer</button>
<script>throw new Error('boom from test page');</script>
</body></html>"""


def playwright_usable():
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            p.chromium.launch().close()
        return True
    except Exception:
        return False


HAS_BROWSER = playwright_usable()


def run_script(*args, code=None):
    if code is None:
        cmd = [sys.executable, str(SCRIPT), *args]
    else:
        cmd = [sys.executable, "-c", code, *args]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=180)


@unittest.skipUnless(HAS_BROWSER, "Playwright with Chromium is not installed")
class PlaytestBrowser(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        root = pathlib.Path(cls.tmp.name)
        (root / "page.html").write_text(PAGE, encoding="utf-8")
        (root / "error.html").write_text(ERROR_PAGE, encoding="utf-8")
        cls.page_url = (root / "page.html").as_uri()
        cls.error_url = (root / "error.html").as_uri()

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_pointerdown_button_pressed_click_only_not(self):
        pressed = run_script(self.page_url, "--stick", "#stick", "--tap", "#pd")
        self.assertEqual(pressed.returncode, 0, pressed.stdout + pressed.stderr)
        self.assertTrue(json.loads(pressed.stdout)["tap"]["pressed"])
        click_only = run_script(self.page_url, "--stick", "#stick", "--tap", "#ck")
        self.assertEqual(click_only.returncode, 0, click_only.stdout + click_only.stderr)
        self.assertFalse(json.loads(click_only.stdout)["tap"]["pressed"])

    def test_page_error_exit_1_and_reported(self):
        proc = run_script(self.error_url, "--stick", "#stick", "--tap", "#pd")
        self.assertEqual(proc.returncode, 1, proc.stdout + proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(any("boom from test page" in e for e in report["page_errors"]))

    def test_test_page_loads_from_file_url(self):
        self.assertTrue(self.page_url.startswith("file://"))
        proc = run_script(self.page_url, "--stick", "#stick", "--tap", "#pd")
        report = json.loads(proc.stdout)
        self.assertTrue(report["url"].startswith("file://"))
        self.assertIsNone(report["load_error"])


class PlaytestNoPlaywright(unittest.TestCase):
    def test_missing_playwright_exit_2_plain_message(self):
        code = (
            "import runpy, sys\n"
            "sys.modules['playwright'] = None\n"
            "sys.modules['playwright.sync_api'] = None\n"
            "sys.argv = [sys.argv[1], 'file:///nonexistent.html']\n"
            "runpy.run_path(sys.argv[0], run_name='__main__')\n"
        )
        proc = run_script(str(SCRIPT), code=code)
        self.assertEqual(proc.returncode, 2, proc.stdout + proc.stderr)
        self.assertIn("Playwright is not installed", proc.stdout)
        self.assertNotIn("Traceback", proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
