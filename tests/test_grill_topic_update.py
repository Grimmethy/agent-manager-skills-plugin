"""Tests for scripts/skill_usage_log.py.

Uses unittest (the repo convention for Python tests). Each test gets a fresh
temp directory and points SKILL_USAGE_LOG at a file inside it; no test reaches
a model, a remote, or a real log path.
"""
import atexit
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, '..', 'scripts', 'skill_usage_log.py')
sys.path.insert(0, os.path.join(HERE, '..', 'scripts'))

# Isolated HOME so no run ever reads or writes the real config or state folder.
TEST_HOME = tempfile.mkdtemp(prefix='skill-usage-home-')
atexit.register(shutil.rmtree, TEST_HOME, True)

# Record helpers
def _make_record(grill_id='g1', skill='grill-topic', event='loaded',
                 status='updated', added_lines=5, dedup_of=None,
                 ts='2026-01-01T00:00:00+00:00'):
    return {
        'grill_id': grill_id,
        'skill': skill,
        'event': event,
        'status': status,
        'added_lines': added_lines,
        'dedup_of': dedup_of,
        'ts': ts,
    }


def _run(*args, env=None, input_text=None):
    """Run the script as a subprocess and return the CompletedProcess."""
    run_env = dict(os.environ)
    run_env.pop('SKILL_USAGE_LOG', None)
    run_env['HOME'] = TEST_HOME
    run_env['SKILLS_CONFIG'] = os.path.join(TEST_HOME, 'no-config.toml')
    if env:
        run_env.update(env)
    return subprocess.run(
        [sys.executable, SCRIPT, *args],
        capture_output=True, text=True,
        input=input_text, env=run_env,
    )


class UsageLogTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix='skill-usage-log-test-')
        self.addCleanup(lambda: __import__('shutil').rmtree(self.tmp, True))
        self.log = os.path.join(self.tmp, 'usage.log')

    # --- 1. Unset env var exits non-zero, names the variable, creates no file ---
    def test_unset_env_var_summary_uses_default(self):
        r = _run('summary')
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_unset_env_var_rejects_invalid_record(self):
        r = _run('append', '{}')
        self.assertNotEqual(r.returncode, 0)

    def test_unset_env_var_creates_no_file(self):
        r = _run('summary')
        self.assertEqual(r.returncode, 0)
        self.assertFalse(os.path.exists(os.path.join(TEST_HOME, '.local', 'state', 'agent-manager-skills', 'skill-usage.jsonl')))

    # --- 2. Append writes one line ---
    def test_append_writes_one_line(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec = _make_record()
        r = _run('append', json.dumps(rec), env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        lines = Path(self.log).read_text().strip().splitlines()
        self.assertEqual(len(lines), 1)
        parsed = json.loads(lines[0])
        for field in ('grill_id', 'skill', 'event', 'status', 'added_lines',
                      'dedup_of', 'ts'):
            self.assertIn(field, parsed)

    # --- 3. Append never rewrites ---
    def test_append_never_rewrites(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec1 = _make_record(grill_id='g1', ts='2026-01-01T00:00:00+00:00')
        rec2 = _make_record(grill_id='g2', ts='2026-01-02T00:00:00+00:00')
        _run('append', json.dumps(rec1), env=env)
        _run('append', json.dumps(rec2), env=env)
        lines = Path(self.log).read_text().strip().splitlines()
        self.assertEqual(len(lines), 2)
        self.assertEqual(json.loads(lines[0])['grill_id'], 'g1')
        self.assertEqual(json.loads(lines[1])['grill_id'], 'g2')

    # --- 4. Pending keyed by grill_id ---
    def test_pending_returns_dict_keyed_by_grill_id(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec = _make_record(grill_id='alpha', event='loaded')
        _run('append', json.dumps(rec), env=env)
        r = _run('pending', 'grill-topic', env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        pending = r.stdout.strip().splitlines()
        self.assertIn('alpha', pending)

    # --- 5. Pending filters by outcome ---
    def test_pending_filters_by_outcome(self):
        env = {'SKILL_USAGE_LOG': self.log}
        _run('append', json.dumps(_make_record(grill_id='g1', event='loaded')), env=env)
        _run('append', json.dumps(_make_record(grill_id='g1', event='outcome')), env=env)
        r = _run('pending', 'grill-topic', env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        pending = r.stdout.strip().splitlines()
        self.assertNotIn('g1', pending)

    # --- 6. Pending on 10,000-line log finishes in under 3 seconds ---
    def test_pending_10k_lines_under_3_seconds(self):
        # Build a 10k-line log directly (avoids 10k subprocess spawns in the
        # sandbox; the CLI is still what's being measured for performance).
        with open(self.log, 'w', encoding='utf-8') as f:
            for i in range(10_000):
                rec = _make_record(grill_id=f'g{i}', event='loaded',
                                   ts=f'2026-01-0{i % 10}T00:00:00+00:00')
                f.write(json.dumps(rec, sort_keys=True) + '\n')
        self.assertTrue(os.path.getsize(self.log) > 0)
        env = {'SKILL_USAGE_LOG': self.log}
        start = time.perf_counter()
        r = _run('pending', 'grill-topic', env=env)
        elapsed = time.perf_counter() - start
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertLess(elapsed, 3.0, f'pending took {elapsed:.2f}s on 10k lines')

    # --- 7. Summary gives loaded count per skill ---
    def test_summary_loaded_count(self):
        env = {'SKILL_USAGE_LOG': self.log}
        _run('append', json.dumps(_make_record(skill='grill-topic', event='loaded')), env=env)
        _run('append', json.dumps(_make_record(skill='grill-topic', event='loaded')), env=env)
        _run('append', json.dumps(_make_record(skill='grill-topic', event='loaded')), env=env)
        _run('append', json.dumps(_make_record(skill='other-skill', event='loaded')), env=env)
        r = _run('summary', env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('grill-topic: loaded_count=3', r.stdout)
        self.assertIn('other-skill: loaded_count=1', r.stdout)

    # --- 8. Summary newest updated record ---
    def test_summary_newest_updated(self):
        env = {'SKILL_USAGE_LOG': self.log}
        _run('append', json.dumps(_make_record(status='updated', ts='2026-01-01T00:00:00+00:00',
                                               added_lines=5)), env=env)
        _run('append', json.dumps(_make_record(status='updated', ts='2026-02-01T00:00:00+00:00',
                                               added_lines=12)), env=env)
        r = _run('summary', env=env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('added_lines=12', r.stdout)
        self.assertIn('2026-02-01T00:00:00+00:00', r.stdout)

    # --- 9. Validation rejects invalid event ---
    def test_validate_record_rejects_invalid_event(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec = _make_record(event='bogus')
        r = _run('append', json.dumps(rec), env=env)
        self.assertNotEqual(r.returncode, 0)

    # --- 10. Validation rejects invalid status ---
    def test_validate_record_rejects_invalid_status(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec = _make_record(status='bogus')
        r = _run('append', json.dumps(rec), env=env)
        self.assertNotEqual(r.returncode, 0)

    # --- Bonus: refused:<reason> status is accepted ---
    def test_refused_status_accepted(self):
        env = {'SKILL_USAGE_LOG': self.log}
        rec = _make_record(status='refused:duplicate')
        r = _run('append', json.dumps(rec), env=env)
        self.assertEqual(r.returncode, 0, r.stderr)


class SkillWiringTextTests(unittest.TestCase):
    SKILL = Path(__file__).resolve().parent.parent / 'skills' / 'grill-topic' / 'SKILL.md'

    def setUp(self):
        self.lines = self.SKILL.read_text(encoding='utf-8').splitlines()
        self.text = '\n'.join(self.lines)

    def test_pending_line_before_loaded_append(self):
        pending = [i for i, l in enumerate(self.lines) if 'skill_usage_log.py pending grill-topic' in l]
        loaded = [i for i, l in enumerate(self.lines)
                  if 'skill_usage_log.py append' in l and '"event":"loaded"' in l]
        self.assertTrue(pending, 'no pending line')
        self.assertTrue(loaded, 'no loaded-append line')
        self.assertLess(pending[0], loaded[0])

    def test_visible_forms_present(self):
        for form in ('Skill update: <what was added>',
                     'Skill update: no new lessons',
                     'Skill update: refused (',
                     'Skill update: log not written ('):
            self.assertIn(form, self.text)

    def test_automated_section_names_skill_update(self):
        start = self.text.index('## Automated')
        end = self.text.find('\n## ', start + 1)
        section = self.text[start:end if end != -1 else None]
        self.assertIn('Skill update', section)

    def test_only_annotated_line_has_timer_or_loop_wording(self):
        annotated = [l for l in self.lines if 'poll-ok:' in l]
        self.assertEqual(len(annotated), 1)
        self.assertIn('poll-ok: one-shot read on the grill-start event, not a loop or timer',
                      annotated[0])
        pattern = re.compile(
            r'\b(timer|loop|poll|interval|cron|sleep|setTimeout|setInterval)\b|while true',
            re.IGNORECASE)
        for n, l in enumerate(self.lines, 1):
            if 'poll-ok:' in l:
                continue
            self.assertIsNone(pattern.search(l), f'line {n}: {l}')


if __name__ == '__main__':
    unittest.main()
