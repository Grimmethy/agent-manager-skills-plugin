// Human-style driver: one action per call against the dashboard, state kept in a persistent browser profile.
import { createRequire } from 'node:module';
import { execFileSync } from 'node:child_process';
import { homedir } from 'node:os';
// Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo's scripts/ folder when this skill
// is the repo copy, else the installed link; a machine without config gets the placeholder text back.
const REPOS = (() => {
  for (const cmd of [new URL('../../../scripts/skill_config.py', import.meta.url).pathname, `${homedir()}/.local/bin/skill-config`]) {
    try { return execFileSync('python3', [cmd, 'get', 'REPOS'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); } catch {}
  }
  return '{REPOS}';
})();
const require = createRequire(`${REPOS}/uxforge/package.json`);
const { chromium } = require('playwright-core');
const SP = process.env.BP_DIR || process.cwd(); // working dir for profiles/results (set BP_DIR)
const EXE = process.env.HOME + '/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
const steps = process.argv.slice(2); // each step "cmd|arg|arg"
const ctx = await chromium.launchPersistentContext(SP + '/profile', { headless: true, executablePath: EXE, viewport: { width: 1366, height: 900 } });
const page = ctx.pages()[0] || await ctx.newPage();
await page.goto(process.env.UI_URL || 'http://localhost:7420/', { waitUntil: 'domcontentloaded' });
await page.waitForTimeout(1800);
for (const st of steps) {
  const [cmd, ...args] = st.split('|');
  try {
    if (cmd === 'shot') await page.screenshot({ path: `${SP}/${args[0] || 'shot'}.png` });
    else if (cmd === 'text') console.log((await page.innerText(args[0] || 'body')).slice(0, Number(args[1] || 6000)));
    else if (cmd === 'click') { await page.getByText(args[0], { exact: args[1] === 'exact' }).first().click(); await page.waitForTimeout(Number(args[2] || 1500)); }
    else if (cmd === 'clicksel') { await page.locator(args[0]).first().click(); await page.waitForTimeout(1200); }
    else if (cmd === 'fill') { await page.locator(args[0]).first().fill(args[1]); }
    else if (cmd === 'press') { await page.keyboard.press(args[0]); await page.waitForTimeout(800); }
    else if (cmd === 'wait') await page.waitForTimeout(Number(args[0]));
    else if (cmd === 'eval') console.log(JSON.stringify(await page.evaluate(args.join('|'))));
    else if (cmd === 'goto') { await page.goto(args[0], { waitUntil: 'domcontentloaded' }); await page.waitForTimeout(1500); }
  } catch (e) { console.log('ERR', cmd, e.message.split('\n')[0]); }
}
await ctx.close();
