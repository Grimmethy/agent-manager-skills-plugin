"""file_friction.py --check keeps going when the dedupe gate hangs or exits without an answer: every entry is still printed with
its own search matches and the gate line says the gate did not answer. Standard library only (needs node for the stand-in gate):
python3 -m unittest tests/test_file_friction_gate.py
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILER = ROOT / 'skills' / 'friction-report' / 'scripts' / 'file_friction.py'


@unittest.skipUnless(shutil.which('node'), 'node is needed for the stand-in gate')
class GateDoesNotAnswer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        am, proj, work = self.tmp / 'am', self.tmp / 'proj', self.tmp / 'work'
        for d in (am, proj / 'queue' / 'pending', work / 'friction', self.tmp / 'home'):
            d.mkdir(parents=True)
        (am / 'projects.json').write_text(json.dumps([{'label': 'proj', 'repoRoot': str(proj), 'pipelineDir': str(proj)}]))
        (proj / 'queue' / 'pending' / 'adhoc-open-one.json').write_text('{"rawText": "about zz one and zz two"}')
        config = self.tmp / 'config.toml'
        config.write_text(f'[placeholders]\nAM_REPO = "{am}"\nWORK = "{work}"\nREPOS = "{self.tmp}"\n')
        self.env = {k: v for k, v in os.environ.items() if not k.startswith('AGENT_MANAGER_')}
        self.env.update(SKILLS_CONFIG=str(config), HOME=str(self.tmp / 'home'), DEDUPE_GATE_TIMEOUT='2')
        entries = [dict(repo='proj', title=f'entry {n}', premium=False, why='t', keys=['zz one', 'zz two'], text='SAW') for n in (1, 2)]
        (self.tmp / 'tasks.json').write_text(json.dumps(entries))

    def check(self, gate_js):
        gate = self.tmp / 'gate.js'
        gate.write_text(gate_js)
        self.env['DEDUPE_GATE_BIN'] = str(gate)
        run = subprocess.run([sys.executable, str(FILER), '--check', str(self.tmp / 'tasks.json')], env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        return run.stdout

    def test_a_hanging_gate_is_reported_on_every_entry_with_the_matches(self):
        out = self.check('setTimeout(() => {}, 30000);')
        self.assertNotIn('Traceback', out)
        for n in (1, 2):
            self.assertIn(f'entry {n}', out)
        self.assertEqual(out.count('did not answer'), 2, out)
        self.assertEqual(out.count('adhoc-open-one'), 2, out)

    def test_a_gate_that_exits_without_an_answer_is_reported(self):
        out = self.check('process.exit(3);')
        self.assertEqual(out.count('entry '), 2, out)
        self.assertIn('gate:', out)

    def file(self, gate_js, **extra):
        am = self.tmp / 'am' / 'src'
        am.mkdir(exist_ok=True)
        (am / 'queue-adhoc-task.js').write_text(
            "const fs=require('fs'),p=require('path');const f=p.join(process.env.AGENT_MANAGER_PIPELINE_DIR,'queue','pending','adhoc-new.json');"
            "fs.writeFileSync(f,JSON.stringify({argv:process.argv.slice(2)}));console.log('queued adhoc task: '+f);")
        entry = dict(repo='proj', title='entry', premium=False, why='t', keys=['zz one', 'zz two'], text='SAW', **extra)
        (self.tmp / 'tasks.json').write_text(json.dumps([entry]))
        gate = self.tmp / 'gate.js'
        gate.write_text(gate_js)
        self.env['DEDUPE_GATE_BIN'] = str(gate)
        run = subprocess.run([sys.executable, str(FILER), str(self.tmp / 'tasks.json')], env=self.env, capture_output=True, text=True, timeout=60)
        self.assertEqual(run.returncode, 0, run.stderr)
        new = self.tmp / 'proj' / 'queue' / 'pending' / 'adhoc-new.json'
        return run.stdout, json.loads(new.read_text())['argv'] if new.exists() else None

    def test_replaces_reaches_the_gate_and_the_filing(self):
        seen = self.tmp / 'seen.json'
        out, argv = self.file("if(process.argv[2]==='check')require('fs').writeFileSync(%s,process.argv[3]);console.log(JSON.stringify({action:'file',fingerprint:'fp:a|b'}))" % json.dumps(str(seen)),
                              replaces=['adhoc-open-one'])
        self.assertEqual(json.loads(seen.read_text())['replaces'], ['adhoc-open-one'])
        self.assertEqual(argv[argv.index('--replaces') + 1], 'adhoc-open-one', out)

    def test_an_unknown_kind_files_nothing(self):
        out, argv = self.file("console.log(JSON.stringify({error:'gate: unknown finding kind x'}));process.exit(2)", kind='x')
        self.assertIsNone(argv, out)
        self.assertIn('not filed', out)

    def test_a_gate_that_cannot_answer_files_and_says_so(self):
        out, argv = self.file('process.exit(3);')
        self.assertIsNotNone(argv, out)
        self.assertIn('duplicate gate NOT run', out)


if __name__ == '__main__':
    unittest.main()
