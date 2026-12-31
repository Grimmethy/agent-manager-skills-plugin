"""Play a game page at phone size with two fingers and report faults.

Usage: playtest.py URL [--picture FILE] [--stick SELECTOR] [--tap SELECTOR]

Opens the page in headless Chromium at 812 by 375 with touch. One finger holds the
--stick element; a second finger taps the --tap element. Prints one JSON object with:
whether the tapped element listens for pointerdown and whether pointerdown reached it
while the stick was held ("pressed"), page errors, failed requests and responses
with status 400 or more.

Exit codes: 0 clean; 1 a page error, a failed load or a selector not found;
2 Playwright is not installed or Chromium could not start.
"""
import argparse
import json
import sys

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    print("playtest: Playwright is not installed; run: pip install playwright && playwright install chromium")
    sys.exit(2)

VIEW = {"width": 812, "height": 375}

# Runs before any page script: remembers which event types each element gets a listener for.
LISTEN_HOOK = """
(() => {
  const seen = new WeakMap();
  const add = EventTarget.prototype.addEventListener;
  EventTarget.prototype.addEventListener = function (type, fn, opts) {
    let set = seen.get(this);
    if (!set) { set = new Set(); seen.set(this, set); }
    set.add(type);
    return add.call(this, type, fn, opts);
  };
  window.__listeners = seen;
})();
"""

SETUP = """([tapSel]) => {
  window.__pt = {held: false, hits: 0};
  document.addEventListener('pointerdown', e => {
    const tap = document.querySelector(tapSel);
    if (window.__pt.held && tap && (e.target === tap || tap.contains(e.target))) window.__pt.hits++;
  }, true);
}"""

CENTER = """(sel) => {
  const e = document.querySelector(sel);
  if (!e) return null;
  const r = e.getBoundingClientRect();
  return [r.x + r.width / 2, r.y + r.height / 2];
}"""

TAP_STATE = """(sel) => {
  const el = document.querySelector(sel);
  const set = window.__listeners && window.__listeners.get(el);
  return {
    hits: window.__pt.hits,
    listens: !!(el.onpointerdown || (set && set.has('pointerdown'))),
  };
}"""


def first_line(err):
    text = str(err).strip().splitlines()
    return (text[0] if text else type(err).__name__)[:300]


def touch_round(page, report, stick, tap):
    """Hold one finger on the stick and tap with a second finger; record what happened."""
    s = page.evaluate(CENTER, stick)
    t = page.evaluate(CENTER, tap)
    report["stick"]["found"] = s is not None
    report["tap"]["found"] = t is not None
    if s is None or t is None:
        report["selector_error"] = "selector not found: " + ", ".join(
            name for name, pt in (("--stick " + stick, s), ("--tap " + tap, t)) if pt is None)
        return
    page.evaluate(SETUP, [tap])
    cdp = page.context.new_cdp_session(page)
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart",
             "touchPoints": [{"x": s[0], "y": s[1], "id": 1}]})
    page.evaluate("window.__pt.held = true")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchStart",
             "touchPoints": [{"x": s[0], "y": s[1], "id": 1}, {"x": t[0], "y": t[1], "id": 2}]})
    page.evaluate("window.__pt.held = false")
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd",
             "touchPoints": [{"x": s[0], "y": s[1], "id": 1}]})
    cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
    state = page.evaluate(TAP_STATE, tap)
    report["tap"]["listens_pointerdown"] = state["listens"]
    report["tap"]["pressed"] = bool(state["listens"] and state["hits"] > 0)


def play(url, stick, tap, picture):
    report = {
        "url": url,
        "viewport": VIEW,
        "page_errors": [],
        "failed_requests": [],
        "load_error": None,
        "selector_error": None,
        "stick": {"selector": stick, "found": None},
        "tap": {"selector": tap, "found": None, "listens_pointerdown": False, "pressed": False},
    }
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch()
        except Exception as e:
            print("playtest: Chromium could not start: " + first_line(e))
            sys.exit(2)
        try:
            context = browser.new_context(viewport=VIEW, has_touch=True, is_mobile=False)
            context.add_init_script(LISTEN_HOOK)
            page = context.new_page()
            page.on("pageerror", lambda e: report["page_errors"].append(str(e)[:300]))
            page.on("requestfailed", lambda r: report["failed_requests"].append(
                {"url": r.url, "error": r.failure or ""}))
            page.on("response", lambda r: report["failed_requests"].append(
                {"url": r.url, "status": r.status}) if r.status >= 400 else None)
            try:
                page.goto(url, wait_until="load")
            except Exception as e:
                report["load_error"] = first_line(e)
            else:
                if stick and tap:
                    touch_round(page, report, stick, tap)
                if picture:
                    page.screenshot(path=picture)
        finally:
            browser.close()
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="Play a game page at 812 by 375 with two fingers.")
    ap.add_argument("url")
    ap.add_argument("--picture", help="write a screenshot of the final state to this file")
    ap.add_argument("--stick", help="CSS selector held by the first finger")
    ap.add_argument("--tap", help="CSS selector tapped by the second finger")
    args = ap.parse_args(argv)
    report = play(args.url, args.stick, args.tap, args.picture)
    print(json.dumps(report))
    faulty = report["page_errors"] or report["load_error"] or report["selector_error"]
    return 1 if faulty else 0


if __name__ == "__main__":
    sys.exit(main())
