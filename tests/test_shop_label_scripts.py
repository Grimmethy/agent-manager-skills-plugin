"""The label and finish scripts take machine values from the environment or skill-config, never from a literal path."""
import os
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FINISH = ROOT / 'skills' / 'inventory-management' / 'scripts' / 'finish.py'
sys.path.insert(0, str(ROOT / 'scripts'))
import unlinked_skills  # noqa: E402

SCHEMA = """create table item(id integer primary key, code, name, grade, mini_count, mini_count_source, msrp, msrp_source, notes, quantity, updated_at);
create table event(at, actor, item_id, kind, detail); create table item_photo(item_id); create table flag(item_id, kind, detail, status);
insert into item(id, code, name, grade, quantity) values(1, 'ZZ-1', 'Test piece', 'new', 1);"""


class FinishTest(unittest.TestCase):
    def run_finish(self, db):
        return subprocess.run([sys.executable, str(FINISH), 'ZZ-1', '3', '9.50', 'Kit', 'A note'], capture_output=True, text=True,
                              env={**os.environ, 'INVENTORY_DB': str(db)})

    def test_it_writes_the_piece_and_one_event_in_the_named_database(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / 'inventory.db'
            c = sqlite3.connect(db)
            c.executescript(SCHEMA)
            c.close()
            r = self.run_finish(db)
            self.assertEqual(r.returncode, 0, r.stderr)
            c = sqlite3.connect(db)
            self.assertEqual(c.execute('select grade, mini_count, msrp, notes from item').fetchone(), ('showcase', 3, 9.5, 'A note'))
            self.assertEqual(c.execute('select count(*) from event').fetchone()[0], 1)
            c.close()

    def test_a_missing_database_is_an_error_and_is_not_created(self):
        with tempfile.TemporaryDirectory() as d:
            db = Path(d) / 'none.db'
            self.assertNotEqual(self.run_finish(db).returncode, 0)
            self.assertFalse(db.exists())


class StartUpMessageTest(unittest.TestCase):
    def test_it_tells_the_session_to_move_the_skill_and_read_it_first(self):
        said = unlinked_skills.instruction(['one-skill'])
        self.assertIn('Move each into the repo in this session, without asking', said)
        self.assertIn('read every file for private details', said)
        self.assertIn('only when the owner says it stays out', said)


if __name__ == '__main__':
    unittest.main()
