"""Exercise a fresh import from Git, no-op replay, dry run and rollback on drift."""
import json
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from fix_integrity_phase1 import ROOT, PACKET, migrate


class IntegrityMigrationTest(unittest.TestCase):
    def test_baseline_and_replay(self):
        with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
            path = Path(tmp) / "corpus.db"
            with path.open("wb") as output:
                subprocess.run(["git", "show", "a0b1bc9:data/roman_letters.db"],
                               cwd=ROOT, stdout=output, check=True)
            db = sqlite3.connect(path)
            ids = list(db.execute("SELECT id FROM letters ORDER BY id"))
            self.assertEqual(len(list(db.execute("PRAGMA foreign_key_check"))), 75)
            self_links = "SELECT id FROM letters WHERE sender_id=recipient_id"
            original_self_links = set(db.execute(self_links))
            expected = len((PACKET / "changes.jsonl").read_text().splitlines())
            self.assertEqual(migrate(path, True), expected)
            self.assertEqual(len(list(db.execute("PRAGMA foreign_key_check"))), 75)
            self.assertEqual(migrate(path), expected)
            self.assertEqual(ids, list(db.execute("SELECT id FROM letters ORDER BY id")))
            self.assertEqual(list(db.execute("PRAGMA foreign_key_check")), [])
            self.assertFalse(set(db.execute(self_links)) - original_self_links)
            self.assertEqual(db.execute("PRAGMA integrity_check").fetchone(), ("ok",))
            for change in map(json.loads, (PACKET / "changes.jsonl").read_text().splitlines()):
                fields = change["after"] or change["before"]
                actual = db.execute(f"SELECT {','.join(fields)} FROM {change['table']} WHERE id=?",
                                    (change["id"],)).fetchone()
                self.assertEqual(dict(zip(fields, actual)) if actual else None, change["after"])
            self.assertEqual(migrate(path), 0)
            db.execute("UPDATE letters SET latin_text='Recovered edition witness' WHERE id=7621")
            db.commit()
            with self.assertRaisesRegex(ValueError, "differs from the reviewed baseline"):
                migrate(path)
            self.assertEqual(db.execute("SELECT latin_text FROM letters WHERE id=7621").fetchone(),
                             ("Recovered edition witness",))
            db.close()


if __name__ == "__main__":
    unittest.main()
