// Run test files in the same box the pipeline's review uses (core src/review-verify.js runSandboxed): same binds, same environment, one file per run.
// The box holds system folders and the worktree only, so a test that loads another checkout fails here although it passes in boxed.sh.
// usage: AGENT_MANAGER_CORE_REPO_ROOT=<core checkout> node review_box.js <worktree under the temp folder> <test file>...
'use strict';
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const core = process.env.AGENT_MANAGER_CORE_REPO_ROOT;
const [wt, ...files] = process.argv.slice(2);
if (!core || !wt || !files.length) { console.error('usage: AGENT_MANAGER_CORE_REPO_ROOT=<core> node review_box.js <worktree> <test file>...'); process.exit(2); }
const { wrapWithSandbox } = require(path.join(core, 'src', 'sandbox.js'));
let failed = 0;
for (const file of files) {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'review-verify-tmp-'));
  const readOnlyBinds = ['/usr', '/bin', '/sbin', '/lib', '/lib64', '/etc', '/opt', path.dirname(path.dirname(process.execPath))];
  const env = { PATH: `${path.dirname(process.execPath)}:/usr/local/bin:/usr/bin:/bin`, TMPDIR: tmp, LANG: 'C.UTF-8', AGENT_MANAGER_REPO_ROOT: tmp, AGENT_MANAGER_APPLY_REPO_ROOT: tmp, PYTHONDONTWRITEBYTECODE: '1', OLLAMA_URL: 'http://127.0.0.1:9' };
  const w = wrapWithSandbox(process.execPath, ['--test', file], { workDir: wt, readOnlyBinds, writableBinds: [wt, tmp], env });
  if (!w.available) { console.error('bwrap is not available: nothing was run'); process.exit(2); }
  const r = spawnSync(w.command, w.args, { encoding: 'utf8', timeout: 280000, maxBuffer: 32e6 });
  const out = (r.stdout || '') + (r.stderr || '');
  if (r.status !== 0) failed += 1;
  console.log(file, 'exit', r.status, (out.match(/^# (pass|fail|skipped) \d+/gm) || []).join(' '));
  for (const line of (out.match(/^\s*not ok .*/gm) || []).slice(0, 14)) console.log('  ', line.trim().slice(0, 140));
}
process.exit(failed ? 1 : 0);
