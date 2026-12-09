#!/usr/bin/env node
// Read-only reader for Ask Cletus conversations through the internal admin route
//   GET /admin/cletus/sessions?rating=up|down&days=1..90&limit=1..200
// (pf-backend src/routes/adminCletus.js; internal backend only, admin token required).
// Token: PF_ADMIN_TOKEN, else the first line of ~/.config/property-forager/admin-token (same as pf-feedback.mjs).
// Base URL: PF_ADMIN_API (default http://<NODE2_HOST>:3001 from skill-config, the internal backend, tailnet only).
// Never prints the token. Output is client data: summarise it, never paste it into repos, tasks or brain dumps.
//
//   node pf-cletus-chats.mjs                 # last 30 days, 50 conversations, readable
//   node pf-cletus-chats.mjs --rating down   # only conversations with a thumbs-down
//   node pf-cletus-chats.mjs --days 7 --json # raw JSON
// Exit codes: 2 no/odd token, 3 server unreachable, 4 token rejected, 5 other HTTP error (404 = route not deployed).
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
// Machine values come from skill-config (agent-manager-skills-plugin, principle P-22): the repo copy first, else the installed link.
const NODE2_HOST = (() => {
  for (const cmd of [new URL('../../../scripts/skill_config.py', import.meta.url).pathname, `${os.homedir()}/.local/bin/skill-config`]) {
    try { return execFileSync('python3', [cmd, 'get', 'NODE2_HOST'], { encoding: 'utf8', stdio: ['ignore', 'pipe', 'ignore'] }).trim(); } catch {}
  }
  return '{NODE2_HOST}';
})();

const BASE = (process.env.PF_ADMIN_API || `http://${NODE2_HOST}:3001`).replace(/\/+$/, '');
const TOKEN_FILE = path.join(os.homedir(), '.config', 'property-forager', 'admin-token');
const args = process.argv.slice(2);
const opt = (name) => { const i = args.indexOf(`--${name}`); return i >= 0 ? args[i + 1] : undefined; };
const asJson = args.includes('--json');

function token() {
  let t = process.env.PF_ADMIN_TOKEN;
  if (!t) { try { t = fs.readFileSync(TOKEN_FILE, 'utf8'); } catch { t = ''; } }
  t = String(t || '').replace(/\s+/g, '');
  if (!t || t.split('.').length !== 3 || !t.startsWith('eyJ')) {
    console.error(`No usable admin token (need PF_ADMIN_TOKEN or ${TOKEN_FILE}, three dot-separated parts starting eyJ).`);
    process.exit(2);
  }
  return t;
}

const qs = new URLSearchParams();
for (const k of ['rating', 'days', 'limit']) if (opt(k)) qs.set(k, opt(k));
const url = `${BASE}/admin/cletus/sessions${qs.toString() ? `?${qs}` : ''}`;

let res;
try {
  res = await fetch(url, { headers: { Authorization: `Bearer ${token()}` }, signal: AbortSignal.timeout(20000) });
} catch (e) {
  console.error(`Cannot reach ${BASE} (${e.name}). Tailnet up? Internal backend running?`);
  process.exit(3);
}
if (res.status === 401 || res.status === 403) { console.error(`Token rejected (${res.status}). Get a fresh admin token.`); process.exit(4); }
if (!res.ok) { console.error(`HTTP ${res.status} from ${url}${res.status === 404 ? ' (route not deployed on this backend)' : ''}`); process.exit(5); }
const body = await res.json();
if (asJson) { console.log(JSON.stringify(body, null, 2)); process.exit(0); }

const sessions = body.sessions || [];
console.log(`${sessions.length} conversation(s) from ${BASE}`);
for (const s of sessions) {
  console.log(`\n=== session ${s.id}  client ${s.clientId}  ${s.startedAt} -> ${s.lastAt}`);
  for (const m of s.messages || []) {
    const rating = m.rating ? ` [${m.rating}]` : '';
    const src = Array.isArray(m.sources) && m.sources.length ? `  sources: ${m.sources.map((x) => (x && (x.title || x.id)) || x).join(', ')}` : '';
    console.log(`--- ${m.role}${rating} ${m.createdAt} (message ${m.id})`);
    console.log(String(m.content || '').trim());
    if (src) console.log(src);
  }
}
