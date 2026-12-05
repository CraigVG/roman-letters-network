"""Integration test with the published pre-migration database as a fixture."""
from contextlib import closing
import hashlib
import json
import os
import shutil
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path

from fix_libanius_foerster_numbering import ROOT, PACKET, apply, body_without_address, read_csv

BASE = "25cc258f8565dbed3db5c1faf359346e038ae103"


class LibaniusMigrationTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT)
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "test.db"
        supplied = os.getenv("ROMAN_LETTERS_BASELINE")
        if supplied:
            shutil.copyfile(supplied, self.path)
        else:
            with self.path.open("wb") as f:
                subprocess.run(["git", "show", BASE+":data/roman_letters.db"], cwd=ROOT, stdout=f, check=True)

    def rows(self, sql):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            return conn.execute(sql).fetchall()

    def test_dry_run_apply_and_repeat(self):
        start = hashlib.sha256(self.path.read_bytes()).digest()
        self.assertTrue(apply(self.path, dry_run=True))
        self.assertEqual(start, hashlib.sha256(self.path.read_bytes()).digest())
        foreign = self.rows("PRAGMA foreign_key_check")
        xi = self.rows("SELECT id,ref_id,latin_text,english_text,modern_english FROM letters "
                       "WHERE collection='libanius' AND source_url LIKE '%2011_djvu.xml' ORDER BY id")
        self.assertEqual(len(xi), 186)
        original = {r[0]: r[1:] for r in self.rows("SELECT id,latin_text,modern_english FROM letters "
                                                   "WHERE source_url LIKE '%libanius_10.xml'")}
        self.assertTrue(apply(self.path))
        updated = {r[0]: r[1:] for r in self.rows("SELECT id,letter_number,latin_text,modern_english "
                                                  "FROM letters WHERE collection='libanius'")}
        checked = 0
        for row in read_csv("concordance.csv"):
            old_id = int(row["local_id"])
            if old_id in original and row["foerster"].isdigit():
                greek, modern = original[old_id]
                self.assertEqual(updated[old_id], (int(row["foerster"]), greek, body_without_address(modern)))
                checked += 1
        self.assertEqual(checked, 814)
        self.assertFalse(apply(self.path))
        self.assertEqual(xi, self.rows("SELECT id,ref_id,latin_text,english_text,modern_english FROM letters "
                                      "WHERE collection='libanius' AND source_url LIKE '%2011_djvu.xml' ORDER BY id"))
        self.assertEqual(foreign, self.rows("PRAGMA foreign_key_check"))
        self.assertEqual([(14, "Priscianus", 897)], self.rows(
            "SELECT letter_number,addressed_to,recipient_id FROM letters WHERE id=7768"))
        self.assertEqual([(689,)], self.rows("SELECT letter_number FROM letters JOIN people_mentioned "
                         "ON letters.id=letter_id WHERE people_mentioned.id=15645"))
        urls = json.loads((PACKET/"old-urls.json").read_text())
        self.assertEqual(urls["1035"], ["f493"])
        self.assertEqual(urls["libanius.foerster11.ep.1035"], ["f1035"])
        self.assertEqual(urls["13"], ["f15", "f16", "f17"])
        targets = {r[0] for r in self.rows("SELECT route_slug FROM letters WHERE collection='libanius'")}
        self.assertFalse(set(urls) & targets)
        self.assertTrue(all(set(slugs) <= targets for slugs in urls.values()))
        self.assertEqual([(3,)], self.rows("SELECT COUNT(*) FROM letters WHERE ref_id LIKE 'isidore_pelusium.capo%'"))

    def test_refuses_changed_translation_before_writing(self):
        with closing(sqlite3.connect(self.path)) as conn, conn:
            conn.execute("UPDATE letters SET modern_english='A later editorial change' WHERE id=7768")
        with self.assertRaisesRegex(ValueError, "Source drift"):
            apply(self.path)
        self.assertEqual([(12, "A later editorial change")], self.rows(
            "SELECT letter_number,modern_english FROM letters WHERE id=7768"))
        self.assertNotIn("route_slug", {r[1] for r in self.rows("PRAGMA table_info(letters)")})


if __name__ == "__main__":
    unittest.main()
