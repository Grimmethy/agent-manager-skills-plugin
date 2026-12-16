#!/usr/bin/env node
'use strict';
// Print what the yield investigator is shown for failed first builds (worker-tuning step 2, no model call).
//   yield_packs.js <record id or start> ...          the full evidence pack of each record
//   yield_packs.js --group "<words of the group key>" one line per record of that group (question, options)
// Reads the same records the first-pass report reads. The repo path comes from skill-config (REPOS), never a literal.
const { execFileSync } = require('node:child_process');
const path = require('node:path');
const REPOS = execFileSync('skill-config', ['get', 'REPOS'], { encoding: 'utf8' }).trim();
const PO = path.join(REPOS, 'agent-manager-pipeline-ops');
const src = require(path.join(PO, 'src/yield-records.js'));
const measure = require(path.join(PO, 'src/yield-measure.js'));
const groups = require(path.join(PO, 'src/yield-groups.js'));
const inv = require(path.join(PO, 'src/yield-investigate.js'));
const report = require(path.join(PO, 'src/yield-report.js'));
const s = report.settings(process.env);
const from = process.env.PACK_FROM || '2026-12-09';
const { records } = src.loadRecords(src.projectQueues(src.readProjects(s.projectsPath)), { sinceMs: Date.parse(from) });
const builds = measure.firstBuilds(records, [], { from, to: new Date(Date.now() + 864e5).toISOString() });
const key = (b) => { try { return groups.groupKey(groups.stopFacts(b)); } catch { return ''; } };
const args = process.argv.slice(2);
if (args[0] === '--group') {
  const words = args.slice(1);
  for (const b of builds.filter((x) => x.result !== 'pass' && x.result !== 'pending' && words.every((w) => key(x).includes(w)))) {
    const q = inv.evidenceOf(b).filter((l) => /^(question|stop reason|draft answer)$/.test(l.label)).map((l) => l.text);
    const ask = q.find((t) => /\?$|Open question|Choose|Should|Which|Where|How/i.test(t)) || '';
    const opts = q.filter((t) => /^\d\. /.test(t)).map((t) => t.slice(3, 60)).join(' / ');
    console.log(`${b.id.slice(0, 48)} | ${ask.slice(0, 150)} | ${opts.slice(0, 150)}`);
  }
} else {
  for (const id of args) {
    const b = builds.find((x) => x.id.startsWith(id));
    if (!b) { console.log(`NOT FOUND ${id}`); continue; }
    const lines = inv.evidenceOf(b);
    console.log(`=== ${b.id} result=${b.result} lines=${lines.length}`);
    for (const l of lines) console.log(`[${l.label}] ${l.text.slice(0, 260)}`);
  }
}
