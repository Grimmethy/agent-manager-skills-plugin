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

test('wrong argument count exits 2 with usage on stderr', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'load-sample-argc-'));
  const none = spawnSync('sh', [script], { cwd: dir, encoding: 'utf8' });
  assert.strictEqual(none.status, 2);
  assert.match(none.stderr, /usage: load_sample\.sh <folder>/);
  const two = spawnSync('sh', [script, dir, dir], { cwd: dir, encoding: 'utf8' });
  assert.strictEqual(two.status, 2);
  assert.match(two.stderr, /usage: load_sample\.sh <folder>/);
  assert.deepStrictEqual(fs.readdirSync(dir), []);
  fs.rmSync(dir, { recursive: true, force: true });
});

test('a missing path or a regular file exits 2 with not-a-directory on stderr', () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'load-sample-notdir-'));
  const file = path.join(dir, 'plain.txt');
  fs.writeFileSync(file, 'x\n');
  const missing = path.join(dir, 'does-not-exist');
  for (const target of [missing, file]) {
    const r = spawnSync('sh', [script, target], { cwd: dir, encoding: 'utf8', timeout: 5000 });
    assert.strictEqual(r.status, 2, target);
    assert.match(r.stderr, /load_sample\.sh: not a directory: /, target);
  }
  assert.deepStrictEqual(fs.readdirSync(dir).sort(), ['plain.txt']);
  fs.rmSync(dir, { recursive: true, force: true });
});

test('the log is written with no group or other permission bits', async () => {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'load-sample-mode-'));
  const child = spawn('sh', [script, dir], { stdio: 'ignore' });
  await new Promise((resolve) => setTimeout(resolve, 1500));
  child.kill('SIGTERM');
  await new Promise((resolve) => child.once('exit', resolve));
  const files = fs.readdirSync(dir).filter((f) => f.startsWith('load-'));
  assert.strictEqual(files.length, 1);
  const mode = fs.statSync(path.join(dir, files[0])).mode & 0o777;
  assert.strictEqual(mode & 0o077, 0, `mode is ${mode.toString(8)}`);
  fs.rmSync(dir, { recursive: true, force: true });
});
