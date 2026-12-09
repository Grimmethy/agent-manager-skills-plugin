// Stateless asks: each item {id, msg} goes to a FRESH chat in its own browser profile. usage: PROFILE=x ITEMS=file.json node ask.mjs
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
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
const require = createRequire(`${REPOS}/uxforge/package.json`);
const { chromium } = require('playwright-core');
const SP = process.env.BP_DIR || process.cwd(); // working dir for profiles/results (set BP_DIR)
const EXE = process.env.HOME + '/.cache/ms-playwright/chromium_headless_shell-1243/chrome-headless-shell-linux64/chrome-headless-shell';
mkdirSync(SP + '/results', { recursive: true });
const items = JSON.parse(readFileSync(process.env.ITEMS, 'utf8'));
const ctx = await chromium.launchPersistentContext(SP + '/profile-' + (process.env.PROFILE || 'ask'), { headless: true, executablePath: EXE, viewport: { width: 700, height: 1000 } });
const page = ctx.pages()[0] || await ctx.newPage();
await page.goto('http://localhost:7420/api/plugins/agent-manager-chat-plugin/proxy/chat', { waitUntil: 'domcontentloaded' });
await page.waitForSelector('.chat-input', { timeout: 30000 }); await page.waitForTimeout(1500);
for (const it of items) {
  const t0 = Date.now();
  await page.getByText('+', { exact: true }).first().click();
  await page.waitForTimeout(2500);
  const k = (await page.locator('.chat-input').count()) - 1;
  const input = page.locator('.chat-input').nth(k), send = page.locator('.chat-send-btn').nth(k);
  await input.scrollIntoViewIfNeeded(); await input.fill(it.msg); await send.click();
  while (Date.now() - t0 < (it.maxMs || 600000)) { await page.waitForTimeout(4000); if ((await send.textContent()).trim() === 'Send') break; }
  const dt = Math.round((Date.now() - t0) / 1000);
  const host = page.locator('.chat-transcript-host').nth(k);
  await host.evaluate((h) => h.querySelectorAll('details').forEach((d) => (d.open = true)));
  const text = await host.innerText();
  const idx = text.indexOf('YOU');
  writeFileSync(SP + `/results/${it.id}.txt`, `# ${it.id}\n# elapsed ${dt}s\n${text.slice(idx >= 0 ? idx : 0)}`);
  console.log(`done ${it.id} in ${dt}s`);
}
await ctx.close();
