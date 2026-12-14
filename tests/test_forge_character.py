'''Tests for the character fill script. Run with: python3 -m unittest tests.test_forge_character'''
import contextlib
import importlib.util
import io
import os
import unittest

PATH = os.path.join(os.path.dirname(__file__), '..', 'skills', 'character-forge', 'scripts', 'forge_character.py')
spec = importlib.util.spec_from_file_location('forge_character', PATH)
forge = importlib.util.module_from_spec(spec)
spec.loader.exec_module(forge)

MODEL = {'model': 'm', 'steps': '8', 'cfg': '4.5'}


class ForgeCharacterTests(unittest.TestCase):
    jobs = ()

    def run_main(self, argv, keywords, images=()):
        posted = []

        def api(url, body=None, method=None):
            if '/api/jobs?' in url:
                return {'jobs': list(self.jobs)}
            if method == 'PATCH':
                posted.append((url.rsplit('/', 1)[1], body))
                return {}
            if body is not None:
                posted.append(body)
                return {'job': {'id': f'job-{len(posted)}'}}
            return {'images': list(images)} if url.endswith('/images') else {'keywords': keywords}
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            forge.main(argv, api)
        return out.getvalue(), posted

    def test_check_names_the_trap_and_the_free_slots(self):
        out, posted = self.run_main(['check', 'X'], 'goat, two heads tall', [{'role': 'pose'}] * 9)
        self.assertIn('trap: "two heads tall"', out)
        self.assertIn('pose 1', out)
        self.assertEqual(posted, [])

    def test_a_trapped_card_or_a_missing_style_queues_nothing(self):
        for argv, words in ((['batch', 'X', '--style', 's'], 'two heads tall'), (['batch', 'X'], 'goat')):
            with self.assertRaises(ValueError):
                self.run_main(argv, words)

    def test_a_batch_queues_one_linked_job_per_role_with_a_free_slot(self):
        out, posted = self.run_main(['batch', 'X', '--style', 'flat colors'], 'goat', [{'role': 'pose'}] * forge.SLOTS)
        self.assertEqual(len(posted), len(forge.ROLES) - 1)
        self.assertIn('no free slot, not queued: pose', out)
        first = posted[0]
        self.assertEqual(first['destination'], {'kind': 'characterforge', 'slug': 'X', 'role': 'neutral-reference'})
        self.assertIn('flat colors', first['positive'])
        self.assertEqual(len(set(p['seeds'][0] for p in posted)), len(posted))

    def test_dry_run_queues_nothing_and_drop_leaves_a_card_word_out(self):
        _, posted = self.run_main(['batch', 'X', '--style', 's', '--dry-run'], 'goat')
        self.assertEqual(posted, [])
        job = forge.job({'keywords': 'goat, White Sticker Border'}, 'X', 'pose', 'b', 's', MODEL, drop='white sticker border')
        self.assertNotIn('Sticker', job['positive'])

    def test_shots_keep_their_names_and_never_overfill_a_role(self):
        shots = [{'role': 'expression', 'label': f'emote-{n}', 'words': f'(word{n}:1.3)'} for n in range(3)]
        jobs, full = forge.plan({'keywords': 'goat'}, 'X', [{'role': 'expression'}] * 7, shots, 'b', 's', MODEL,
                                waiting=['expression'])
        self.assertEqual([j['purpose'] for j in jobs], ['b: emote-0', 'b: emote-1'])
        self.assertEqual(full, ['emote-2'])
        self.assertTrue(jobs[0]['positive'].startswith(f'{forge.QUALITY}, (word0:1.3), goat'))
        self.assertNotEqual(jobs[0]['seeds'], jobs[1]['seeds'])

    def test_label_names_only_rendered_pictures_still_wearing_a_job_number(self):
        self.jobs = [{'id': 'job-1', 'purpose': 'b: emote-Wave'}]
        images = [{'id': 'a', 'tag': 'job-job-1-5', 'source': {'job': 'job-1'}},
                  {'id': 'b', 'tag': 'kept-name', 'source': {'job': 'job-1'}}, {'id': 'c', 'tag': 'job-x', 'source': None}]
        _, posted = self.run_main(['label', 'X'], 'goat', images)
        self.assertEqual(posted, [('a', {'tag': 'emote-Wave'})])

    def test_an_unknown_role_is_refused(self):
        with self.assertRaises(ValueError):
            self.run_main(['batch', 'X', '--style', 's', '--roles', 'hat'], 'goat')


if __name__ == '__main__':
    unittest.main()
