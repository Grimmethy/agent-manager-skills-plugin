#!/usr/bin/env node
'use strict';
// Every stored stop by ONE check, and what each task did afterwards. Run it before a check is made less strict. Read-only.
//   node check_blocks.js '<regex on the stop text>' [--days 60] [--ids] [--project agent-manager]
// "wrote code later" = a draft after the stop was implemented; "merged later" = the task was merged after the stop. Either one means the stop may have been RIGHT,
// whatever reason it gave. "same stop again" = letting it through changed nothing.
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');
const args = process.argv.slice(2);
const opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : args.splice(i, 2)[1]; };
const flag = (n) => { const i = args.indexOf(n); if (i < 0) return false; args.splice(i, 1); return true; };
const days = Number(opt('--days', 60));
const project = opt('--project', 'agent-manager');
const ids = flag('--ids');
if (!args[0]) { console.error("usage: check_blocks.js '<regex>' [--days 60] [--ids] [--project agent-manager]"); process.exit(2); }
const re = new RegExp(args[0], 'i');
const repos = process.env.FIRST_FAILURES_REPOS || execFileSync('skill-config', ['get', 'REPOS'], { encoding: 'utf8' }).trim();
const root = [path.join(repos, `${project}-pipeline`, 'queue'), path.join(repos, project, 'queue')].find((d) => fs.existsSync(d));
if (!root) { console.error(`no queue folder for ${project}`); process.exit(2); }
const since = Date.now() - days * 86400000;
const text = (e) => String(e.detail || e.note || '');
const dirs = [];
for (const d of fs.readdirSync(root, { withFileTypes: true })) if (d.isDirectory()) {
  dirs.push(path.join(root, d.name));
  for (const s of fs.readdirSync(path.join(root, d.name), { withFileTypes: true })) if (s.isDirectory()) dirs.push(path.join(root, d.name, s.name));
}
const seen = new Set(); const rows = []; const files = [];
for (const dir of dirs) for (const f of fs.readdirSync(dir)) if (f.endsWith('.json')) files.push([dir, f]);
// Waiting on the disk is nearly all of the time, so sixteen files are read at once.
async function readOne([dir, f]) {
  const p = path.join(dir, f); let r;
  try { if ((await fs.promises.stat(p)).mtimeMs < since) return; const s = await fs.promises.readFile(p, 'utf8'); if (!re.test(s)) return; r = JSON.parse(s); } catch { return; }
  const h = Array.isArray(r.history) ? r.history : [];
  const i = h.findIndex((e) => ['blocked', 'needs-clarification'].includes(e.stage) && Date.parse(e.at) >= since && re.test(text(e)));
  if (i < 0 || seen.has(f)) return;
  seen.add(f); const rest = h.slice(i + 1);
  rows.push({ id: f.slice(0, -5), at: h[i].at, stop: text(h[i]).replace(/\s+/g, ' '),
    code: rest.some((e) => e.stage === 'draft-done' && /resolution=implemented/.test(text(e))), merged: !!r.mergedAt && r.mergedAt > h[i].at,
    again: rest.some((e) => e.stage === 'blocked' && re.test(text(e))), draft: !!(r.implementResponse || (r.draftAttempts || []).length) });
}
async function main() {
let next = 0;
await Promise.all(Array.from({ length: 16 }, async () => { while (next < files.length) await readOne(files[next++]); }));
const n = (k) => rows.filter((r) => r[k]).length;
console.log(`${rows.length} tasks stopped in ${days} days | wrote code later ${n('code')} | merged later ${n('merged')} | same stop again ${n('again')} | draft text kept ${n('draft')}`);
if (ids) for (const r of rows.sort((a, b) => (a.at < b.at ? 1 : -1))) console.log([r.at.slice(0, 10), r.id.slice(-40), r.merged ? 'merged' : r.code ? 'code-later' : r.again ? 'again' : '-', r.stop.slice(0, 160)].join(' | '));
}
main();
