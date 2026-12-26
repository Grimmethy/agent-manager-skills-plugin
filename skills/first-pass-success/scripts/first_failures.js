#!/usr/bin/env node
'use strict';
// First-failure solver: the pool of failed first builds, which of them are analysed, the evidence of one, and the case ledger.
// Read-only for the pipeline: it writes only its own folder (FIRST_FAILURES_DIR, else <WORK>/first-failures). The definition of a first build and the evidence
// text are the yield loop's own (agent-manager-pipeline-ops src/yield-*.js); nothing here restates them.
//   scan [--days 7]                 read the task records once, write pool.json (about a minute; run it again to refresh)
//   groups [--all] [--min 1]        unanalysed failures by stop text, largest first (--all counts analysed ones too)
//   list <words>                    the unanalysed failures whose stop text or id holds every word
//   show <number or id> [--full]    one failure: first attempt only, then what became of it
//   log <case.json>                 append one case to cases.jsonl (fields checked, ids must be in the pool)
//   tasks [--text] [--n 15] <regex> ...  open tasks and those finished in the last 14 days whose name or title (--text: or request text) matches every regex
//   task <part of an id> [--chars n]  the state of a filed task in words: its text, why it is parked, its last steps (run tasks first)
//   stats                           counts: pool, analysed, by class
const fs = require('node:fs');
const path = require('node:path');
const { execFileSync } = require('node:child_process');

const cfg = (name) => execFileSync('skill-config', ['get', name], { encoding: 'utf8' }).trim();
const REPOS = process.env.FIRST_FAILURES_REPOS || cfg('REPOS');
const DIR = process.env.FIRST_FAILURES_DIR || path.join(cfg('WORK'), 'first-failures');
const OPS = path.join(REPOS, 'agent-manager-pipeline-ops', 'src');
const POOL = path.join(DIR, 'pool.json');
const CASES = path.join(DIR, 'cases.jsonl');
const CLASSES = ['model', 'task-text', 'bad-split', 'missing-access', 'pipeline-fault', 'waiting-on-other-work', 'reviewer-wrong', 'unknown'];
const OUTCOMES = ['filed', 'updated', 'already-fixed', 'already-filed', 'no-fix-found'];

const args = process.argv.slice(2);
const cmd = args.shift();
const flag = (n) => { const i = args.indexOf(n); if (i < 0) return false; args.splice(i, 1); return true; };
const opt = (n, d) => { const i = args.indexOf(n); return i < 0 ? d : args.splice(i, 2)[1]; };

const readCases = () => (fs.existsSync(CASES) ? fs.readFileSync(CASES, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l)) : []);
const analysedIds = () => new Set(readCases().flatMap((c) => c.ids));
const readPool = () => JSON.parse(fs.readFileSync(POOL, 'utf8'));
// Numbers, ids and quoted names made alike, so two builds that stopped the same way read the same.
const shape = (t) => String(t || '').replace(/\s+/g, ' ').replace(/`[^`]*`/g, '`x`').replace(/\b[0-9a-f]{7,}\b/g, '#').replace(/\d+/g, '#').trim();
const local = (iso) => (iso ? new Date(iso).toLocaleString('sv').slice(5, 16) : '-');

function scan() {
  const measure = require(path.join(OPS, 'yield-measure.js'));
  const source = require(path.join(OPS, 'yield-records.js'));
  const ev = require(path.join(OPS, 'yield-build-evidence.js'));
  const days = Number(opt('--days', 7));
  const from = new Date(Date.now() - days * 86400000).toISOString();
  const queues = source.projectQueues(source.readProjects(path.join(REPOS, 'agent-manager', 'projects.json')));
  const { records } = source.loadRecords(queues, { sinceMs: Date.parse(from) });
  const calls = source.loadModelCalls(queues, from, []);
  const dirs = new Map(queues.map((q) => [q.label, q.queue]));
  const builds = measure.firstBuilds(records, calls, { from }).filter(measure.isCodeBuild);
  const failed = builds.filter((b) => b.result !== 'pass' && b.result !== 'pending');
  const rows = failed.map((b) => {
    const h = b.rec.history;
    const later = h.slice((b.j || 0) + 1).filter((e) => e.stage !== 'advisory');
    return {
      id: b.id, project: b.rec._project, queue: dirs.get(b.rec._project), title: b.rec.title, startedAt: h[b.k].at, endedAt: b.endedAt, result: b.result, model: b.model, lane: b.lane,
      source: b.rec.source, stop: b.text, response: measure.firstResponse(b).response || '', evidence: ev.evidenceOf(b),
      later: later.map((e) => ({ at: e.at, stage: e.stage, detail: String(e.detail || e.note || '').slice(0, 400) })), merged: measure.recordMerged(b.rec),
    };
  }).sort((a, b) => (a.endedAt < b.endedAt ? 1 : -1));
  fs.mkdirSync(DIR, { recursive: true });
  fs.writeFileSync(`${POOL}.tmp`, JSON.stringify({ at: new Date().toISOString(), from, finished: builds.length, failed: rows.length, rows }));
  fs.renameSync(`${POOL}.tmp`, POOL);
  console.log(`first builds since ${from.slice(0, 16)}: ${builds.length}; failed ${rows.length}; analysed ${rows.filter((r) => analysedIds().has(r.id)).length}`);
}

function open(all) {
  const done = analysedIds();
  return readPool().rows.filter((r) => all || !done.has(r.id));
}

function groups() {
  const min = Number(opt('--min', 1));
  const width = Number(opt('--width', 110));
  const g = new Map();
  for (const r of open(flag('--all'))) {
    const k = `${r.result} | ${shape(r.stop).slice(0, width)}`;
    if (!g.has(k)) g.set(k, []);
    g.get(k).push(r);
  }
  for (const [k, rows] of [...g].sort((a, b) => b[1].length - a[1].length)) {
    if (rows.length < min) continue;
    console.log(`${String(rows.length).padStart(4)} | ${local(rows[rows.length - 1].endedAt)}..${local(rows[0].endedAt)} | ${k}`);
  }
}

function find(word) {
  const hits = readPool().rows.filter((r) => r.id === word || r.id.endsWith(word) || r.id.startsWith(word));
  if (hits.length !== 1) throw new Error(`${hits.length} failures match ${word}`);
  return hits[0];
}

function show() {
  const full = flag('--full');
  const r = find(args[0]);
  const cut = (t, n) => (full || t.length <= n ? t : `${t.slice(0, n)} [+${t.length - n}]`);
  console.log(`${r.id}\n${r.project} | ${r.model} | ${r.lane} | ${local(r.startedAt)} -> ${local(r.endedAt)} | ${r.result} | merged now: ${r.merged}`);
  for (const l of r.evidence) console.log(`${l.label}: ${cut(l.text, 700)}`);
  console.log(`STOP: ${cut(r.stop, 2500)}`);
  console.log('AFTERWARDS:');
  for (const e of r.later.slice(0, full ? 99 : 12)) console.log(`  ${local(e.at)} ${e.stage} ${cut(e.detail, 200)}`);
}

function log() {
  for (const c of [].concat(JSON.parse(fs.readFileSync(args[0], 'utf8')))) logOne(c);
}

function logOne(c) {
  const bad = [];
  const pool = new Set(readPool().rows.map((r) => r.id));
  const done = analysedIds();
  // `match`: a regular expression over the stop text; every unanalysed failure it fits joins `ids` (read a sample before using it).
  if (c.match) c.ids = [...new Set([...(c.ids || []), ...open(false).filter((r) => new RegExp(c.match, 'i').test(r.stop)).map((r) => r.id)])];
  if (!Array.isArray(c.ids) || !c.ids.length) bad.push('ids');
  else {
    c.ids = c.ids.map((i) => (pool.has(i) ? i : find(i).id));
    const twice = c.ids.filter((i) => done.has(i));
    if (twice.length) bad.push(`already analysed: ${twice.join(', ')}`);
  }
  for (const k of ['title', 'cause', 'proof', 'wrong_if', 'searched']) if (!c[k]) bad.push(k);
  if (!CLASSES.includes(c.class)) bad.push(`class (${CLASSES.join('|')})`);
  if (!OUTCOMES.includes(c.outcome)) bad.push(`outcome (${OUTCOMES.join('|')})`);
  if (c.outcome !== 'no-fix-found' && !(Array.isArray(c.tasks) && c.tasks.length)) bad.push('tasks');
  if (bad.length) { console.error(`not logged (${c.title}), missing or wrong: ${bad.join('; ')}`); process.exitCode = 1; return; }
  const n = readCases().length + 1;
  fs.appendFileSync(CASES, `${JSON.stringify({ case: n, at: new Date().toISOString(), ...c })}\n`);
  console.log(`case ${n}: ${c.ids.length} build(s), ${c.class}, ${c.outcome}`);
}

function stats() {
  const p = readPool();
  const cases = readCases();
  const done = analysedIds();
  const by = (k) => cases.reduce((o, c) => { o[c[k]] = (o[c[k]] || 0) + c.ids.length; return o; }, {});
  console.log(JSON.stringify({ scanned: p.at, finished: p.finished, failed: p.failed, analysed: p.rows.filter((r) => done.has(r.id)).length, cases: cases.length, byClass: by('class'), byOutcome: by('outcome') }, null, 1));
}

function list() {
  const words = args.map((w) => w.toLowerCase());
  for (const r of open(flag('--all'))) {
    if (words.every((w) => `${r.id} ${r.stop} ${r.project}`.toLowerCase().includes(w))) console.log(`${local(r.endedAt)} | ${r.project} | ${r.model} | ${r.id} | ${shape(r.stop).slice(0, 160)}`);
  }
}

// Is it already filed? A cached index (index.json) of every open record and those finished in the last 14 days: name, title, request text, state. A record is
// read again only when its file changed. Feature Forge checklists are searched by line.
const INDEX = path.join(DIR, 'index.json');
function refreshIndex() {
  const source = require(path.join(OPS, 'yield-records.js'));
  let old = {}; try { old = JSON.parse(fs.readFileSync(INDEX, 'utf8')); } catch { /* first run */ }
  const out = {};
  const since = Date.now() - 14 * 86400000;
  const walk = (dir, depth, done) => {
    let es; try { es = fs.readdirSync(dir, { withFileTypes: true }); } catch { return; }
    for (const e of es) {
      const f = path.join(dir, e.name);
      if (e.isDirectory()) { if (depth < 3 && !['worklogs', 'derived', 'node-packages', 'concerns'].includes(e.name)) walk(f, depth + 1, done || e.name === 'done' || e.name === 'archived'); continue; }
      if (!/^(adhoc|HUB|decompose|concern)/.test(e.name) || !e.name.endsWith('.json')) continue;
      let m; try { m = fs.statSync(f).mtimeMs; } catch { continue; }
      if (done && m < since) continue;
      if (old[f] && old[f].m === m) { out[f] = old[f]; continue; }
      try {
        const j = JSON.parse(fs.readFileSync(f, 'utf8'));
        const last = (j.history || []).filter((x) => x.stage !== 'advisory').slice(-1)[0] || {};
        out[f] = { m, title: j.title || '', text: String((j.promptContext || {}).rawText || '').slice(0, 6000), premium: !!j.premiumPriority, last: `${local(last.at)} ${last.stage || ''}`, merged: j.mergedAt || null, done };
      } catch { /* moving */ }
    }
  };
  for (const q of source.projectQueues(source.readProjects(path.join(REPOS, 'agent-manager', 'projects.json')))) walk(q.queue, 0, false);
  fs.writeFileSync(`${INDEX}.tmp`, JSON.stringify(out));
  fs.renameSync(`${INDEX}.tmp`, INDEX);
  return out;
}
function tasks() {
  const nameOnly = !flag('--text');
  const n = Number(opt('--n', 15));
  const res = args.map((a) => new RegExp(a, 'i'));
  const hits = Object.entries(refreshIndex()).filter(([f, t]) => res.every((r) => r.test(nameOnly ? `${path.basename(f)} ${t.title}` : `${path.basename(f)} ${t.title} ${t.text}`))).sort((a, b) => b[1].m - a[1].m);
  console.log(`${hits.length} task(s)`);
  for (const [f, t] of hits.slice(0, n)) console.log(`${path.relative(REPOS, f).replace('/queue/', ' ').replace(/\.json$/, '').slice(0, 190)} | premium ${t.premium} | ${t.last}${t.merged ? ` | merged ${local(t.merged)}` : ''}`);
  const ff = path.join(REPOS, 'feature-forge', 'features');
  let shown = 0;
  for (const slug of fs.readdirSync(ff)) {
    let t; try { t = fs.readFileSync(path.join(ff, slug, 'checklist.md'), 'utf8'); } catch { continue; }
    for (const l of t.split('\n').filter((x) => res.every((r) => r.test(x))).slice(0, 2)) if (shown++ < 8) console.log(`FF ${slug.slice(0, 60)}: ${l.trim().slice(0, 160)}`);
  }
}

function task() {
  const chars = Number(opt('--chars', 1500));
  const index = JSON.parse(fs.readFileSync(INDEX, 'utf8'));
  for (const f of Object.keys(index).filter((x) => path.basename(x).includes(args[0])).slice(0, 4)) {
    let r; try { r = JSON.parse(fs.readFileSync(f, 'utf8')); } catch { console.log(`moved since the last search: ${f}`); continue; }
    console.log(`== ${path.relative(REPOS, f)}\npremium ${!!r.premiumPriority} | dependsOn ${JSON.stringify(r.dependsOn || null)} | merged ${r.mergedAt || '-'}\nTEXT: ${String((r.promptContext || {}).rawText || '').slice(0, chars)}`);
    if (r.needsClarification) console.log(`PARKED: ${r.needsClarification.reason} | ${JSON.stringify(r.needsClarification.openQuestions || '').slice(0, chars)}`);
    if (r.blockedReason) console.log(`BLOCKED: ${String(r.blockedReason).slice(0, chars)}`);
    for (const e of (r.history || []).filter((x) => x.stage !== 'advisory').slice(-10)) console.log(`  ${local(e.at)} ${e.stage} ${String(e.detail || '').replace(/\s+/g, ' ').slice(0, 260)}`);
  }
}

const run = { scan, groups, show, log, stats, list, tasks, task }[cmd];
if (!run) { console.error('scan | groups | list <words> | show <id> [--full] | log <case.json> | tasks <regex> | task <id part> | stats'); process.exit(2); }
run();
