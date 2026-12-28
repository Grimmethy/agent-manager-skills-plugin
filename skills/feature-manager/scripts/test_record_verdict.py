"""Tests for record_verdict.py. No network: the script runs in a child process whose
urllib.request.urlopen is replaced by a recorder, so the real dashboard on 127.0.0.1:7420 is never reached."""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'record_verdict.py')
SIX_KEYS = {'branch', 'project', 'sha', 'verdict', 'reasons', 'source'}

WRAPPER = r'''
import json, os, sys, runpy, urllib.request
captured = {}
reply = json.loads(os.environ['FAKE_REPLY'])
class _Resp:
    def __init__(self, data):
        self._d = data
    def read(self):
        return self._d
def fake_urlopen(req, timeout=None):
    captured['url'] = req.full_url
    captured['body'] = json.loads(req.data.decode())
    return _Resp(json.dumps(reply).encode())
urllib.request.urlopen = fake_urlopen
script = sys.argv[1]
sys.argv = [script] + sys.argv[2:]
code = 0
try:
    runpy.run_path(script, run_name='__main__')
except SystemExit as e:
    code = e.code
sys.stdout.write('\n@@CAPTURED@@' + json.dumps(captured) + '\n')
sys.exit(code)
'''


def run_script(extra_env, reply, args=None):
    env = dict(os.environ)
    env.pop('REPLACES_TIME', None)
    env.pop('SUPERSEDE_REASON', None)
    env.update(extra_env)
    env['FAKE_REPLY'] = json.dumps(reply)
    argv = args or ['/repo', 'agent/some-branch', 'a' * 40, 'merge', 'checked the diff', 'ran the tests']
    proc = subprocess.run([sys.executable, '-I', '-c', WRAPPER, SCRIPT] + argv,
                          env=env, capture_output=True, text=True)
    out, _, tail = proc.stdout.rpartition('@@CAPTURED@@')
    captured = json.loads(tail.strip())
    return proc.returncode, out, captured


OK_REPLY = {'results': [{'succeeded': True}]}


class RecordVerdictTests(unittest.TestCase):
    def test_both_set_sends_both_keys(self):
        code, out, cap = run_script(
            {'REPLACES_TIME': '2026-12-20T10:00:00Z', 'SUPERSEDE_REASON': 'the hold was for a fixed bug'}, OK_REPLY)
        self.assertEqual(code, 0, out)
        item = cap['body']['verdicts'][0]
        self.assertEqual(item['replaces_time'], '2026-12-20T10:00:00Z')
        self.assertEqual(item['supersede_reason'], 'the hold was for a fixed bug')
        self.assertEqual(set(item), SIX_KEYS | {'replaces_time', 'supersede_reason'})

    def test_neither_set_sends_only_six_keys(self):
        code, out, cap = run_script({}, OK_REPLY)
        self.assertEqual(code, 0, out)
        item = cap['body']['verdicts'][0]
        self.assertEqual(set(item), SIX_KEYS)
        self.assertEqual(item['source'], 'chat')
        self.assertEqual(item['reasons'], ['checked the diff', 'ran the tests'])

    def test_only_replaces_time_set_omits_supersede_reason(self):
        code, out, cap = run_script({'REPLACES_TIME': '2026-12-20T10:00:00Z'}, OK_REPLY)
        item = cap['body']['verdicts'][0]
        self.assertEqual(item['replaces_time'], '2026-12-20T10:00:00Z')
        self.assertNotIn('supersede_reason', item)

    def test_empty_values_are_ignored(self):
        code, out, cap = run_script({'REPLACES_TIME': '', 'SUPERSEDE_REASON': ''}, OK_REPLY)
        item = cap['body']['verdicts'][0]
        self.assertEqual(set(item), SIX_KEYS)

    def test_request_goes_to_local_verdict_route(self):
        _, _, cap = run_script({}, OK_REPLY)
        self.assertEqual(cap['url'], 'http://127.0.0.1:7420/api/git/branches/verdicts')

    def test_refusal_text_is_cut_at_900_characters(self):
        reply = {'results': [{'branch': 'agent/some-branch', 'succeeded': False, 'error': 'x' * 2000}]}
        code, out, _ = run_script({}, reply)
        self.assertEqual(code, 1)
        line = [l for l in out.splitlines() if l.startswith('verdict REFUSED: ')]
        self.assertEqual(len(line), 1, out)
        payload = line[0][len('verdict REFUSED: '):]
        self.assertEqual(len(payload), 900)


if __name__ == '__main__':
    unittest.main()
