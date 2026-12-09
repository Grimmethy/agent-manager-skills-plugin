import io, json, os, tempfile, unittest, urllib.error
from types import SimpleNamespace
from unittest import mock
import merge_branch as mb

SHA = 'd7dbad35aca4003e561cc19d094c482e824516ac'
ROW = {'branch': 'agent/x', 'project': {'repoRoot': '/r'}, 'headSha': SHA, 'stale': False, 'verdict': 'merge', 'source': 'chat', 'willConflict': False, 'mainBranch': 'main'}
SNAP = lambda: {'load1': 9.5, 'ioSome10': 40.0, 'ioSome60': 45.0, 'heavy': ['node --test']}


def http_error(code, body=b'boom'):
    return urllib.error.HTTPError('u', code, 'm', {}, io.BytesIO(body))


class Run:
    def __init__(self, rows=None, post=None, landed=False, wait='0', extra=()):
        self.dir = tempfile.mkdtemp()
        self.out = []
        self.posts = []
        self.remote_calls = []
        self.rows = rows if rows is not None else [dict(ROW)]
        self.post_fn = post
        self.landed = landed
        self.argv = ['agent/x', SHA, '--project', '/r', '--lock-wait', wait, *extra]

    def go(self, **kw):
        def post(url):
            self.posts.append(url)
            if self.post_fn is None:
                return {'succeeded': True, 'mainBranch': 'main', 'warnings': [], 'restartNeeded': []}
            r = self.post_fn()
            if isinstance(r, Exception):
                raise r
            return r

        def remote(project, sha, base):
            self.remote_calls.append((project, sha, base))
            return self.landed
        env = {'BUILD_LOOP_DIR': self.dir}
        self.rc = mb.main(self.argv, env=env, get=lambda p: self.rows, post=post, remote=remote, snapshot=SNAP, sleep=kw.get('sleep', lambda s: None), out=lambda *a: self.out.append(' '.join(str(x) for x in a)))
        return self

    def log(self):
        p = os.path.join(self.dir, 'merges.jsonl')
        if not os.path.exists(p):
            return []
        with open(p) as fh:
            return [json.loads(l) for l in fh]

    def text(self):
        return '\n'.join(self.out)


class Refusals(unittest.TestCase):
    def test_each_refusal_sends_nothing(self):
        cases = {
            'not listed': [],
            'sha moved': [dict(ROW, headSha='ffffffff' + SHA[8:])],
            'stale': [dict(ROW, stale=True)],
            'worker verdict': [dict(ROW, source='worker')],
            'hold': [dict(ROW, verdict='hold')],
            'conflict': [dict(ROW, willConflict=True)],
        }
        for name, rows in cases.items():
            r = Run(rows=rows).go()
            self.assertEqual(r.rc, 1, name)
            self.assertEqual(r.posts, [], name)
            self.assertIn('REFUSED', r.text(), name)

    def test_usage(self):
        out = []
        self.assertEqual(mb.main([], out=lambda *a: out.append(a)), 2)


class Merge(unittest.TestCase):
    def test_happy_path_posts_once_verifies_and_logs(self):
        r = Run(landed=True).go()
        self.assertEqual(r.rc, 0)
        self.assertEqual(len(r.posts), 1)
        self.assertIn('/api/git/branches/agent/x/merge?project=%2Fr', r.posts[0])
        self.assertIn('VERIFIED merged into origin/main', r.text())
        self.assertEqual(r.remote_calls, [('/r', SHA, 'main')])
        (e,) = r.log()
        self.assertEqual((e['result'], e['status'], e['branch'], e['sha']), ('merged', 200, 'agent/x', SHA[:8]))
        self.assertEqual((e['load1'], e['ioSome60'], e['heavy']), (9.5, 45.0, ['node --test']))
        self.assertEqual(e['waitedLockS'], 0.0)
        self.assertIsNotNone(e['requestS'])

    def test_a_200_whose_head_is_not_in_the_remote_is_not_verified(self):
        r = Run(landed=False).go()
        self.assertEqual(r.rc, 1)
        self.assertIn('NOT VERIFIED', r.text())
        self.assertEqual(r.log()[0]['result'], 'not-verified')

    def test_the_request_never_carries_force(self):
        seen = {}
        def fake(req, timeout=None):
            seen['data'], seen['method'] = req.data, req.get_method()
            return io.BytesIO(b'{"succeeded":true}')
        with mock.patch('urllib.request.urlopen', fake):
            mb.post_merge('http://localhost:7420/x')
        self.assertEqual((seen['data'], seen['method']), (b'{}', 'POST'))

    def test_5xx_that_landed_is_merged_and_not_repeated(self):
        for err in (http_error(503), http_error(500), TimeoutError('slow')):
            r = Run(post=lambda err=err: err, landed=True).go()
            self.assertEqual(r.rc, 0)
            self.assertIn('MERGED despite', r.text())
            self.assertEqual(len(r.posts), 1)
            self.assertEqual(r.log()[0]['result'], 'landed-despite-error')

    def test_5xx_that_did_not_land_is_exit_4_with_one_post(self):
        r = Run(post=lambda: http_error(503), landed=False).go()
        self.assertEqual(r.rc, 4)
        self.assertIn('NOT MERGED', r.text())
        self.assertEqual(len(r.posts), 1)
        self.assertEqual((r.log()[0]['result'], r.log()[0]['status']), ('not-landed', 503))

    def test_a_409_is_a_refusal_and_the_remote_is_not_consulted(self):
        r = Run(post=lambda: http_error(409, b'{"reason":"mid-apply"}'), landed=True).go()
        self.assertEqual(r.rc, 1)
        self.assertEqual(r.remote_calls, [])
        self.assertIn('MERGE REFUSED BY THE DASHBOARD 409', r.text())
        self.assertEqual(r.log()[0]['result'], 'refused')

    def test_base_branch_comes_from_the_listing_for_the_5xx_check(self):
        r = Run(rows=[dict(ROW, mainBranch='master')], post=lambda: http_error(503), landed=True).go()
        self.assertEqual(r.remote_calls[0][2], 'master')


class Stagger(unittest.TestCase):
    def test_a_busy_lock_means_nothing_is_sent_and_exit_3(self):
        r = Run(wait='0')
        fd, _, _ = mb.take_lock(r.dir, 0, 'other-branch')
        try:
            r.go()
        finally:
            os.close(fd)
        self.assertEqual(r.rc, 3)
        self.assertEqual(r.posts, [])
        self.assertTrue(r.text().startswith('WAITED'))
        self.assertIn('other-branch', r.text())
        e = r.log()[0]
        self.assertEqual(e['result'], 'waited')
        self.assertIn('other-branch', e['lockHolder'])
        self.assertEqual(e['load1'], 9.5)

    def test_waiting_for_the_lock_then_merging_rereads_the_listing(self):
        r = Run(landed=True, wait='60')
        fd, _, _ = mb.take_lock(r.dir, 0, 'other')
        gets = []
        orig = r.go
        released = []
        def sleep(s):
            if not released:
                os.close(fd); released.append(1)
        clock = iter(range(0, 1000, 5))
        def go():
            def get(p):
                gets.append(p); return r.rows
            r.rc = mb.main(r.argv, env={'BUILD_LOOP_DIR': r.dir}, get=get, post=lambda u: (r.posts.append(u) or {'succeeded': True, 'mainBranch': 'main'}), remote=lambda *a: True, snapshot=SNAP, sleep=sleep, now=lambda: next(clock), out=lambda *a: r.out.append(' '.join(map(str, a))))
        go()
        self.assertEqual(r.rc, 0)
        self.assertEqual(len(gets), 2)
        self.assertGreater(r.log()[0]['waitedLockS'], 0)

    def test_after_a_wait_a_changed_listing_refuses(self):
        r = Run(landed=True, wait='60')
        fd, _, _ = mb.take_lock(r.dir, 0, 'other')
        calls = []
        def get(p):
            calls.append(p)
            return [dict(ROW)] if len(calls) == 1 else [dict(ROW, headSha='ffffffff' + SHA[8:])]
        released = []
        def sleep(s):
            if not released:
                os.close(fd); released.append(1)
        clock = iter(range(0, 1000, 5))
        rc = mb.main(r.argv, env={'BUILD_LOOP_DIR': r.dir}, get=get, post=lambda u: r.posts.append(u), remote=lambda *a: True, snapshot=SNAP, sleep=sleep, now=lambda: next(clock), out=lambda *a: r.out.append(' '.join(map(str, a))))
        self.assertEqual(rc, 1)
        self.assertEqual(r.posts, [])
        self.assertEqual(r.log()[0]['result'], 'refused-after-wait')

    def _after_wait(self, change):
        r = Run(landed=True, wait='60')
        fd, _, _ = mb.take_lock(r.dir, 0, 'other')
        calls = []
        def get(p):
            calls.append(p)
            return [dict(ROW)] if len(calls) == 1 else [dict(ROW, **change)]
        released = []
        def sleep(s):
            if not released:
                os.close(fd); released.append(1)
        clock = iter(range(0, 1000, 5))
        rc = mb.main(r.argv, env={'BUILD_LOOP_DIR': r.dir}, get=get, post=lambda u: r.posts.append(u), remote=lambda *a: True, snapshot=SNAP, sleep=sleep, now=lambda: next(clock), out=lambda *a: r.out.append(' '.join(map(str, a))))
        return rc, r

    def test_after_a_wait_each_change_of_the_listing_refuses(self):
        for change in ({'stale': True}, {'verdict': 'hold'}, {'willConflict': True}):
            rc, r = self._after_wait(change)
            self.assertEqual((rc, r.posts), (1, []), change)

    def test_the_response_base_branch_wins_for_the_verification(self):
        r = Run(landed=True, post=lambda: {'succeeded': True, 'mainBranch': 'master'}).go()
        self.assertEqual(r.remote_calls[0][2], 'master')

    def test_a_shorter_holder_note_replaces_a_longer_one(self):
        d = tempfile.mkdtemp()
        fd, _, _ = mb.take_lock(d, 0, 'agent/' + 'x' * 200)
        os.close(fd)
        fd, _, _ = mb.take_lock(d, 0, 'a')
        with open(os.path.join(d, 'merge.lock')) as fh:
            self.assertEqual(json.load(fh)['who'], 'a')
        os.close(fd)

    def test_the_lock_is_released_after_every_outcome(self):
        for post, landed in ((None, True), (lambda: http_error(503), False), (lambda: http_error(409), False)):
            r = Run(post=post, landed=landed).go()
            fd, waited, holder = mb.take_lock(r.dir, 0, 'next')
            self.assertIsNotNone(fd)
            os.close(fd)

    def test_take_lock_records_who_holds_it(self):
        d = tempfile.mkdtemp()
        fd, waited, holder = mb.take_lock(d, 0, 'agent/y')
        self.assertIsNone(holder)
        with open(os.path.join(d, 'merge.lock')) as fh:
            self.assertIn('agent/y', fh.read())
        fd2, _, holder2 = mb.take_lock(d, 0, 'agent/z')
        self.assertIsNone(fd2)
        self.assertIn('agent/y', holder2)
        os.close(fd)


class Snapshot(unittest.TestCase):
    def test_parses_load_pressure_and_heavy_commands(self):
        files = {'/proc/loadavg': '12.39 15.14 16.97 3/1276 99', '/proc/pressure/io': 'some avg10=43.93 avg60=48.21 avg300=43.06 total=1\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=2'}
        s = mb.host_snapshot(read=lambda p: files[p], ps=lambda: 'git push origin HEAD\nnode --test a.test.js\nnode --test b.test.js\nvim notes\nps -eo args\n')
        self.assertEqual((s['load1'], s['ioSome10'], s['ioSome60']), (12.39, 43.93, 48.21))
        self.assertEqual(s['heavy'], ['git push', 'node --test'])

    def test_unreadable_sources_give_empty_fields_not_errors(self):
        def boom(p): raise OSError(p)
        def boomps(): raise OSError('ps')
        s = mb.host_snapshot(read=boom, ps=boomps)
        self.assertEqual(s, {'load1': None, 'ioSome10': None, 'ioSome60': None, 'heavy': []})


class RemoteHas(unittest.TestCase):
    def fake(self, ls='abc123\trefs/heads/main\n', anc=0, fetch_raises=False):
        calls = []
        def run(cmd, t=120):
            calls.append(cmd[3])
            if cmd[3] == 'fetch' and fetch_raises: raise OSError('lock')
            if cmd[3] == 'ls-remote': return SimpleNamespace(stdout=ls, returncode=0)
            if cmd[3] == 'merge-base': return SimpleNamespace(stdout='', returncode=anc)
            return SimpleNamespace(stdout='', returncode=0)
        return run, calls

    def test_true_only_when_the_branch_is_an_ancestor_of_the_remote_head(self):
        run, calls = self.fake(anc=0)
        self.assertTrue(mb.remote_has('/r', SHA, 'main', run=run))
        self.assertEqual(calls, ['fetch', 'ls-remote', 'merge-base'])
        run, _ = self.fake(anc=1)
        self.assertFalse(mb.remote_has('/r', SHA, 'main', run=run))

    def test_a_failed_fetch_does_not_stop_the_check_and_a_failed_ls_remote_is_false(self):
        run, calls = self.fake(fetch_raises=True)
        self.assertTrue(mb.remote_has('/r', SHA, 'main', run=run))
        run, _ = self.fake(ls='')
        self.assertFalse(mb.remote_has('/r', SHA, 'main', run=run))


if __name__ == '__main__':
    unittest.main()
