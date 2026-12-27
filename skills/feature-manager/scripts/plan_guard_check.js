#!/usr/bin/env node
// plan_guard_check.js <repo root> <tasks.json | record.json> [new text file] -- read-only.
// Runs agent-manager's own plan check (src/plan-target-guard.js) on a task's title and text BEFORE it is filed or amended, with a plan that names nothing.
// A stop here means: the text names a file that is not in the repo (a fixture, a pattern, a typo), and no plan of any builder can get past it.
// AM_REPO comes from the environment or is found beside the given repo root.
const fs = require('fs');
const path = require('path');
const [root, file, textFile] = process.argv.slice(2);
if (!root || !file) { console.error('usage: plan_guard_check.js <repo root> <tasks.json | record.json> [new text file]'); process.exit(2); }
const am = process.env.AM_REPO || path.join(path.dirname(path.resolve(root)), 'agent-manager');
const { planTargetGuard } = require(path.join(am, 'src', 'plan-target-guard.js'));
const { checkP4 } = require(path.join(am, 'src', 'plan-principles.js'));
const doc = JSON.parse(fs.readFileSync(file, 'utf8'));
let bad = 0;
for (const t of Array.isArray(doc) ? doc : [doc]) {
  const text = textFile ? fs.readFileSync(textFile, 'utf8') : (t.text || (t.promptContext || {}).rawText || '');
  const v = planTargetGuard({ title: t.title, revisionCount: 1, promptContext: { ...(t.promptContext || {}), rawText: text } }, '1. Make the change.', path.resolve(root));
  // The P-4 line the text tells the builder to copy must itself pass the plan's P-4 check.
  const p4 = (text.match(/^P-4:.*$/m) || [''])[0];
  const p4bad = p4 && !checkP4(`## Principles\n${p4}\n`).ok;
  if (p4bad) console.log(`P-4 LINE REFUSED (needs 'caught by ..., goes to ...' or 'no new failure state: ...'): ${p4.slice(0, 120)}`);
  if (v.blocked || p4bad) bad += 1;
  console.log(`${v.blocked ? 'STOPPED: ' + (v.missing || []).join(', ') : 'ok'} | ${String(t.title).slice(0, 90)}`);
}
process.exit(bad ? 1 : 0);
