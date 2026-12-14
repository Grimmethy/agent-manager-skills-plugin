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
    def run_main(self, argv, keywords, images=()):
        posted = []

        def api(url, body=None):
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
        self.assertIn('full, nothing queued for: pose', out)
        first = posted[0]
        self.assertEqual(first['destination'], {'kind': 'characterforge', 'slug': 'X', 'role': 'neutral-reference'})
        self.assertIn('flat colors', first['positive'])
        self.assertEqual(len(set(p['seeds'][0] for p in posted)), len(posted))

    def test_dry_run_queues_nothing_and_drop_leaves_a_card_word_out(self):
        _, posted = self.run_main(['batch', 'X', '--style', 's', '--dry-run'], 'goat')
        self.assertEqual(posted, [])
        job = forge.job({'keywords': 'goat, White Sticker Border'}, 'X', 'pose', 'b', 's', MODEL, drop='white sticker border')
        self.assertNotIn('Sticker', job['positive'])

    def test_an_unknown_role_is_refused(self):
        with self.assertRaises(ValueError):
            self.run_main(['batch', 'X', '--style', 's', '--roles', 'hat'], 'goat')


if __name__ == '__main__':
    unittest.main()
