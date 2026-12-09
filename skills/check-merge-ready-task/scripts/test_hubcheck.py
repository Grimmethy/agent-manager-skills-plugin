#!/usr/bin/env python3
"""Tests for hubcheck.py. Real throwaway git repos in a temp dir; nothing outside it is touched."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hubcheck as hc  # noqa: E402


def sh(repo, *a):
    return subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True)


class Hub:
    """base: a.txt with 5 lines. A hub branch with piece commits; master can move; merges can be conflicted."""

    def __init__(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = os.path.join(self.tmp.name, 'repo')
        self.pipe = os.path.join(self.tmp.name, 'pipe')
        self.state = os.path.join(self.tmp.name, 'state')
        os.makedirs(os.path.join(self.pipe, 'queue', 'done'))
        os.makedirs(self.repo)
        sh(self.repo, 'init', '-q', '-b', 'master')
        sh(self.repo, 'config', 'user.email', 't@x')
        sh(self.repo, 'config', 'user.name', 'T')
        self.write('a.txt', '1\n2\n3\n4\n5\n')
        self.commit('base')
        sh(self.repo, 'checkout', '-q', '-b', 'hub')

    def write(self, name, text):
        with open(os.path.join(self.repo, name), 'w') as f:
            f.write(text)

    def commit(self, msg):
        sh(self.repo, 'add', '-A')
        sh(self.repo, 'commit', '-q', '-m', msg)
        return sh(self.repo, 'rev-parse', 'HEAD').stdout.strip()

    def piece(self, tid, name, text, record=True, tamper=None):
        self.write(name, text)
        sha = self.commit(f'piece {tid}\n\nTask: {tid} (adhoc/manual)')
        if record:
            diff = sh(self.repo, 'show', sha, '--format=').stdout
            if tamper:
                diff = tamper(diff)
            with open(os.path.join(self.pipe, 'queue', 'done', tid + '.json'), 'w') as f:
                json.dump({'id': tid, 'rawDiff': diff}, f)
        return sha

    def master_commit(self, name, text):
        sh(self.repo, 'checkout', '-q', 'master')
        self.write(name, text)
        sha = self.commit('master change')
        sh(self.repo, 'checkout', '-q', 'hub')
        return sha

    def merge_master(self, resolve=None):
        r = sh(self.repo, 'merge', '--no-ff', '-m', 'merge master', 'master')
        if r.returncode != 0:
            resolve()
            sh(self.repo, 'add', '-A')
            sh(self.repo, 'commit', '-q', '--no-edit')
        return sh(self.repo, 'rev-parse', 'HEAD').stdout.strip()

    def check(self):
        return hc.check_hub_commits(self.repo, 'master', 'hub', self.pipe, self.state)

    def evidence(self, sha, verdict='approved', digest=None):
        os.makedirs(self.state, exist_ok=True)
        delta = hc.merge_delta(self.repo, sha)
        with open(hc.merge_review_path(sha, self.state), 'w') as f:
            json.dump({'mergeSha': sha, 'verdict': verdict, 'deltaDigest': digest or hc.digest(delta)}, f)

    def conflicted_merge(self):
        self.piece('P-00', 'a.txt', '1\n2\nhub-edit\n4\n5\n')
        self.master_commit('a.txt', '1\n2\nmaster-edit\n4\n5\n')
        return self.merge_master(resolve=lambda: self.write('a.txt', '1\n2\nresolved\n4\n5\n'))


def kinds(res):
    return [(k, c) for k, c, _ in res]


class HubCheck(unittest.TestCase):
    def test_pieces_match_their_records(self):
        h = Hub()
        h.piece('P-01', 'b.txt', 'b\n')
        h.piece('P-02', 'c.txt', 'c\n')
        res = h.check()
        self.assertEqual(kinds(res), [('PASS', 'reviewed-diff')])
        self.assertIn('2 piece commit(s) match', res[0][2])

    def test_piece_that_differs_from_its_record_fails(self):
        h = Hub()
        h.piece('P-01', 'b.txt', 'b\n')
        sha = h.piece('P-02', 'c.txt', 'c\n', tamper=lambda d: d.replace('+c', '+other'))
        res = h.check()
        self.assertEqual(kinds(res), [('FAIL', 'reviewed-diff')])
        self.assertIn(sha[:8], res[0][2])

    def test_context_lines_do_not_matter(self):
        h = Hub()
        h.piece('P-01', 'a.txt', '1\n2\n3\n4\n5\nsix\n', tamper=lambda d: d.replace(' 5\n', ' FIVE\n'))
        self.assertEqual(kinds(h.check()), [('PASS', 'reviewed-diff')])

    def test_commit_without_record_or_trailer_is_a_note(self):
        h = Hub()
        h.piece('P-01', 'b.txt', 'b\n', record=False)
        h.write('c.txt', 'c\n')
        h.commit('no trailer here')
        res = h.check()
        self.assertEqual(kinds(res), [('NOTE', 'reviewed-diff'), ('PASS', 'reviewed-diff')])
        self.assertIn('2 hub commit(s)', res[0][2])

    def test_clean_merge_passes_without_a_review(self):
        h = Hub()
        h.piece('P-01', 'b.txt', 'b\n')
        h.master_commit('m.txt', 'm\n')
        sha = h.merge_master()
        self.assertEqual(hc.changed_lines(hc.merge_delta(h.repo, sha)), [])
        res = h.check()
        self.assertEqual(kinds(res), [('PASS', 'reviewed-diff')])
        self.assertIn('1 clean', res[0][2])

    def test_conflicted_merge_without_a_review_fails(self):
        h = Hub()
        sha = h.conflicted_merge()
        self.assertTrue(hc.changed_lines(hc.merge_delta(h.repo, sha)))
        res = [r for r in h.check() if r[0] == 'FAIL']
        self.assertEqual(len(res), 1)
        self.assertIn(sha[:8], res[0][2])
        self.assertIn('no recorded review', res[0][2])

    def test_conflicted_merge_with_a_matching_approved_review_passes(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha)
        res = h.check()
        self.assertEqual(kinds(res), [('PASS', 'reviewed-diff')])
        self.assertIn('1 with a recorded review', res[0][2])

    def test_review_that_was_not_approved_fails(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha, verdict='rejected')
        res = h.check()
        self.assertEqual(kinds(res), [('FAIL', 'reviewed-diff')])
        self.assertIn('not approved', res[0][2])

    def test_review_of_a_different_delta_fails(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha, digest='0' * 64)
        res = h.check()
        self.assertEqual(kinds(res), [('FAIL', 'reviewed-diff')])
        self.assertIn('different delta', res[0][2])

    def test_review_stored_under_another_sha_is_ignored(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha)
        os.rename(hc.merge_review_path(sha, h.state), hc.merge_review_path('f' * 40, h.state))
        self.assertEqual(kinds(h.check()), [('FAIL', 'reviewed-diff')])

    def test_a_later_edit_after_the_reviewed_merge_is_still_caught(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha)
        h.piece('P-09', 'z.txt', 'z\n', tamper=lambda d: d.replace('+z', '+y'))
        res = h.check()
        self.assertEqual([k for k, _, _ in res], ['FAIL'])

    def test_digest_ignores_headers_and_context_but_not_content(self):
        a = 'diff --git a/x b/x\nindex 1..2\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n ctx\n-old\n+new\n'
        b = 'diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -9 +9 @@\n other ctx\n-old\n+new\n'
        c = a.replace('+new', '+newer')
        self.assertEqual(hc.digest(a), hc.digest(b))
        self.assertNotEqual(hc.digest(a), hc.digest(c))

    def test_review_whose_recorded_merge_sha_is_another_commit_fails(self):
        h = Hub()
        sha = h.conflicted_merge()
        h.evidence(sha)
        path = hc.merge_review_path(sha, h.state)
        ev = json.load(open(path))
        ev['mergeSha'] = 'e' * 40
        json.dump(ev, open(path, 'w'))
        self.assertEqual(kinds(h.check()), [('FAIL', 'reviewed-diff')])

    def test_same_changed_lines_in_another_file_is_a_different_delta(self):
        a = 'diff --git a/x.js b/x.js\nindex 1..2\n--- a/x.js\n+++ b/x.js\n@@ -1 +1 @@\n-old\n+new\n'
        b = a.replace('x.js', 'y.js')
        self.assertNotEqual(hc.digest(a), hc.digest(b))

    def test_conflict_marker_labels_do_not_change_the_digest(self):
        a = 'diff --git a/x b/x\n--- a/x\n+++ b/x\n@@ -1 +1 @@\n-<<<<<<< abc123\n-=======\n->>>>>>> def456\n+ok\n'
        b = a.replace('abc123', 'HEAD^1').replace('def456', 'HEAD^2')
        c = a.replace('+ok', '+other')
        self.assertEqual(hc.digest(a), hc.digest(b))
        self.assertNotEqual(hc.digest(a), hc.digest(c))

    def test_task_id_of(self):
        self.assertEqual(hc.task_id_of('subject\n\nTask: HUB0330-05-x (adhoc/manual)\n'), 'HUB0330-05-x')
        self.assertIsNone(hc.task_id_of('no trailer'))


class RecordMergeReview(unittest.TestCase):
    def setUp(self):
        import record_merge_review as rmr
        self.rmr = rmr
        self.h = Hub()
        self.sha = self.h.conflicted_merge()
        self.rec_path = os.path.join(self.h.tmp.name, 'rec.json')
        self.env = dict(os.environ, BUILD_LOOP_MERGE_REVIEWS=self.h.state)

    def write_rec(self, **over):
        rec = {'id': 'REVIEW-ONLY-1', 'status': 'approved', 'localVotes': [{'v': 1}, {'v': 2}], 'rawDiff': hc.merge_delta(self.h.repo, self.sha), 'reviewedAt': 'now'}
        rec.update(over)
        json.dump(rec, open(self.rec_path, 'w'))

    def run_cli(self):
        old = os.environ.get('BUILD_LOOP_MERGE_REVIEWS')
        os.environ['BUILD_LOOP_MERGE_REVIEWS'] = self.h.state
        try:
            return self.rmr.main(['x', self.rec_path, self.sha, '--repo', self.h.repo])
        finally:
            if old is None:
                os.environ.pop('BUILD_LOOP_MERGE_REVIEWS')
            else:
                os.environ['BUILD_LOOP_MERGE_REVIEWS'] = old

    def test_approved_matching_record_is_stored_and_makes_the_check_pass(self):
        self.write_rec()
        self.assertEqual(self.run_cli(), 0)
        self.assertEqual(kinds(self.h.check()), [('PASS', 'reviewed-diff')])

    def test_not_approved_is_refused(self):
        self.write_rec(status='rejected')
        self.assertEqual(self.run_cli(), 1)
        self.assertFalse(os.path.exists(hc.merge_review_path(self.sha, self.h.state)))

    def test_fewer_than_two_votes_is_refused(self):
        self.write_rec(localVotes=[{'v': 1}])
        self.assertEqual(self.run_cli(), 1)

    def test_record_for_another_delta_is_refused(self):
        self.write_rec(rawDiff='diff --git a/q b/q\n--- a/q\n+++ b/q\n@@ -1 +1 @@\n-a\n+b\n')
        self.assertEqual(self.run_cli(), 1)
        self.assertFalse(os.path.exists(hc.merge_review_path(self.sha, self.h.state)))

    def test_a_non_merge_commit_is_refused(self):
        self.write_rec()
        piece = self.h.piece('P-77', 'k.txt', 'k\n')
        old = self.sha
        self.sha = piece
        self.assertEqual(self.run_cli(), 1)
        self.sha = old


if __name__ == '__main__':
    unittest.main()
