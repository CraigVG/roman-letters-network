#!/usr/bin/env python3
"""Exercise the importer on the actual pre-import database in an isolated directory."""
import hashlib
import json
import sqlite3
import subprocess
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from import_libanius_foerster11_translations import INPUT, ROOT, apply
from scholarly_validate import validate_translation

BASE = "c29481c76c4d5732114af9a07b689000bf9bce2d"


class ImportTest(unittest.TestCase):
    def test_glossed_greek_variants(self):
        original = next(r["english"] for r in map(json.loads, INPUT.read_text().splitlines())
                        if r["foerster_no"] == 1525)
        def errors(text):
            return [issue for severity, issue in validate_translation(text, "", "", "", "")
                    if severity == "ERROR"]
        self.assertEqual(errors(original), [])
        for text in (original+" σπουδάς σπονδάς", "[untranslated σπουδάς σπονδάς]",
                     'σπουδάς, “exertions,” and σπονδάς, “treaty”'):
            self.assertTrue(errors(text))

    def test_import_and_replay(self):
        records = [json.loads(line) for line in INPUT.read_text().splitlines()]
        with tempfile.TemporaryDirectory(dir=ROOT) as folder:
            path = Path(folder) / "letters.db"
            with path.open("wb") as stream:
                subprocess.run(["git", "show", BASE+":data/roman_letters.db"],
                               cwd=ROOT, stdout=stream, check=True)
            original_hash = hashlib.sha256(path.read_bytes()).digest()
            self.assertEqual(apply(path, INPUT, True), (504, []))
            self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), original_hash)

            partial = Path(folder) / "input.jsonl"
            def write_records(*items):
                partial.write_text("".join(json.dumps(item)+"\n" for item in items))

            with closing(sqlite3.connect(path)) as db:
                before = list(db.execute("SELECT * FROM letters WHERE collection='libanius' ORDER BY id"))
                violations = list(db.execute("PRAGMA foreign_key_check"))
                # Roll back an earlier insert if a later input is invalid.
                write_records(records[0], records[0])
                with self.assertRaisesRegex(ValueError, "repeated"):
                    apply(path, partial)
                self.assertEqual(hashlib.sha256(path.read_bytes()).digest(), original_hash)
                # Earlier XI imports use both bare numeric and edition-qualified routes.
                write_records(dict(records[0], foerster_no=910), dict(records[0], foerster_no=1454))
                self.assertEqual(apply(path, partial), (0, [910, 1454]))
                self.assertEqual(apply(path, INPUT), (504, []))
                self.assertEqual(apply(path, INPUT), (0, [r["foerster_no"] for r in records]))
                self.assertEqual(list(db.execute("SELECT * FROM letters WHERE collection='libanius' AND id<=? "
                                                 "ORDER BY id", (before[-1][0],))), before)
                self.assertEqual(list(db.execute("PRAGMA foreign_key_check")), violations)
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0], "ok")
                self.assertEqual(db.execute("SELECT letter_count FROM collections WHERE slug='libanius'")
                                 .fetchone()[0], 1546)
                self.assertEqual([r[0] for r in db.execute("SELECT letter_number FROM letters WHERE "
                                 "collection='libanius' AND typeof(letter_number)='integer' ORDER BY letter_number")],
                                 list(range(1, 1545)))
                for item in records:
                    n = item["foerster_no"]
                    row = db.execute("SELECT letter_number,route_slug,addressed_to,latin_text,modern_english,"
                                     "english_text,translation_source FROM letters WHERE ref_id=?",
                                     (f"libanius.foerster.ep.{n}",)).fetchone()
                    self.assertEqual(row, (n, f"f{n}", item["addressee"], item["greek"], item["english"],
                                           None, "roman_letters_project"))
                self.assertEqual(db.execute("SELECT year_approx,year_min,year_max FROM letters "
                                            "WHERE route_slug='f1123'").fetchone(), (None, 363, 364))
                self.assertEqual(db.execute("SELECT a.name FROM letters l LEFT JOIN authors a ON a.id=l.recipient_id "
                                            "WHERE route_slug IN ('f1171','f1255') ORDER BY letter_number")
                                 .fetchall(), [("Domninus, law teacher",), (None,)])


if __name__ == "__main__":
    unittest.main()
