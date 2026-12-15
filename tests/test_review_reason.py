"""review_reason.py: what carry.sh prints when a review did not approve. python3 -m unittest tests.test_review_reason"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'skills' / 'feature-manager' / 'scripts'))
import review_reason  # noqa: E402


class ReviewReason(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def files(self, record, log):
        r, lg = self.dir / 'rec.json', self.dir / 'review.log'
        r.write_text(json.dumps(record))
        lg.write_text(log)
        return str(r), str(lg)

    def test_the_log_reason_is_used_when_the_record_has_none(self):
        log = 'noise line\n' + json.dumps({'verdict': 'needs-work', 'blockedReason': 'Principle review: P-2 not cited'}) + '\n'
        self.assertEqual(review_reason.reason(*self.files({'status': 'review'}, log)), 'Principle review: P-2 not cited')

    def test_the_record_reason_wins(self):
        log = json.dumps({'blockedReason': 'from the log'}) + '\n'
        self.assertEqual(review_reason.reason(*self.files({'blockedReason': 'from the record'}, log)), 'from the record')

    def test_only_the_last_json_line_counts_and_a_text_tail_is_skipped(self):
        log = json.dumps({'blockedReason': 'old'}) + '\n' + json.dumps({'blockedReason': 'newest'}) + '\nplain text after\n'
        self.assertEqual(review_reason.reason(*self.files({}, log)), 'newest')

    def test_nothing_anywhere_says_to_read_the_log(self):
        self.assertEqual(review_reason.reason(*self.files({}, 'no json here\n')), review_reason.NONE)
        self.assertEqual(review_reason.reason(str(self.dir / 'missing.json'), str(self.dir / 'missing.log')), review_reason.NONE)


if __name__ == '__main__':
    unittest.main()
