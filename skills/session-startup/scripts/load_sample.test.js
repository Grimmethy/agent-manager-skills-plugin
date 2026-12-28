const { test } = require('node:test');
const assert = require('node:assert');
const { spawnSync, spawn } = require('node:child_process');
const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const script = path.join(__dirname, 'load_sample.sh');

test('no folder argument exits non-zero and writes nothing', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'load-sample-noarg-'));
  const r = spawnSync('sh', [script], { cwd: dir, encoding: 'utf8' });
  assert.notStrictEqual(r.status, 0);
  assert.deepStrictEqual(fs.readdirSync(dir), []);
  fs.rmSync(dir, { recursive: true, force: true });
});

test('one interval writes a sample with load, memory, pressure and process fields', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'load-sample-'));
  const child = spawn('sh', [script, dir], { stdio: 'ignore' });
  await new Promise((resolve) => setTimeout(resolve, 1500));
  child.kill('SIGTERM');
  await new Promise((resolve) => child.once('exit', resolve));
  const files = fs.readdirSync(dir).filter((f) => f.startsWith('load-'));
  assert.strictEqual(files.length, 1);
  const text = fs.readFileSync(path.join(dir, files[0]), 'utf8');
  assert.match(text, /^== \d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}/m);
  assert.match(text, /^\d+\.\d+ \d+\.\d+ \d+\.\d+$/m);
  assert.match(text, /^Mem:/m);
  assert.match(text, /avg10=/);
  assert.match(text, /%CPU/);
  fs.rmSync(dir, { recursive: true, force: true });
});
