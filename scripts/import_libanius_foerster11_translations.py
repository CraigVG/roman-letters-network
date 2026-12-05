#!/usr/bin/env python3
"""Import the audited Förster XI translations without replacing existing letters."""
import argparse
import json
import re
import sqlite3
from contextlib import closing
from pathlib import Path

from fix_libanius_foerster_numbering import PROJECT, ROOT, dates, store

DATABASE = ROOT / "data/roman_letters.db"
INPUT = ROOT / "data/source_maps/libanius_xi/final_import.jsonl"
SCAN = ("https://archive.org/details/foerster-libanii-opera/"
        "Foerster%20%281922%29%2C%20Libanii%20opera%2011/page/{}/mode/1up")
PROVENANCE = ("Greek from Eulogikon’s digitization of Förster (1922). English translated by "
              "Gemini 4 Neon, revised by Gemini 4 Carbon and audited in two rounds by OpenAI Codex. "
              "The second audit found substantive errors in 4 of 60 freshly sampled letters (6.7%). "
              "The reported corrections were applied.")

# Reviewed links by letter. Edition headings alone do not distinguish homonyms.
# The 388 court letters continue the dossier for Eusebius the sophist (F918–919).
# The other links have identified offices, named DataLib persons or a cross-reference
# to an identified correspondent in the supplied notes. F1255, for example, names
# a governor Domninus, while F1171 addresses the law teacher.
RECIPIENTS = {
    ("Eusebius", "Eusebius, correspondent of Libanius"): (902, 904),
    ("Theodorus", "Theodorus, correspondent of Libanius"): (903, 905),
    ("Proclus", "Proclus, correspondent of Libanius"): (906,),
    ("Tatianus", "Tatianus, correspondent of Libanius"): (909,),
    ("Themistius", "Themistius, philosopher in Constantinople"):
        (1186, 1193, 1296, 1304, 1430, 1452, 1455, 1477, 1489, 1495),
    ("Salutius", "Saturninus Secundus Salutius"): (1185, 1224, 1298, 1426, 1429),
    ("Ulpianus", "Ulpianus, governor of Arabia"): (1155, 1159, 1219, 1273, 1281),
    ("Domitianus", "Domitianus, governor of Euphratensis"): (1291,),
    ("Priscianus", "Priscianus"): (1158, 1244, 1248, 1250, 1251, 1253, 1254, 1280),
    ("Datianus", "Datianus, consular"):
        (1115, 1150, 1173, 1184, 1197, 1215, 1259, 1277, 1297, 1446),
    ("Domninus", "Domninus, law teacher"): (1171,),
    ("Atarbius", "Atarbius, governor"): (1229, 1404, 1407),
}


def import_letters(db, records):
    people = dict(db.execute("SELECT name,id FROM authors"))
    links = {number: (heading, people[person]) for (heading, person), numbers in RECIPIENTS.items()
             for number in numbers}
    existing = {r[0] for r in db.execute("SELECT letter_number FROM letters WHERE collection='libanius'")}
    seen = set()
    skipped = []
    for record in records:
        n = record["foerster_no"]
        if type(n) is not int or not 840 <= n <= 1544 or n in seen:
            raise ValueError(f"Invalid or repeated Förster XI number: {n}")
        seen.add(n)
        if n in existing:
            skipped.append(n)
            continue

        name, greek, english = (record[k] for k in ("addressee", "greek", "english"))
        sheet = "840-1112-swk-gx" if n <= 1112 else "1113-1544-swk-gy"
        pages = re.fullmatch(r"Förster XI, pp?\. (\d+)(?:[-–]\d+)?", record["volume_pages"])
        if (not pages or sheet not in record["source"] or not all(s.strip() for s in
                (name, greek, english, record["greek_incipit"])) or
                " ".join(record["greek_incipit"].split()) not in " ".join(greek.split())):
            raise ValueError(f"Incomplete or mismatched source for F{n}")
        heading, person_id = links.get(n, (name, None))
        if heading != name:
            raise ValueError(f"Reviewed recipient differs from the edition at F{n}")
        note = (f"{record['volume_pages']}. Wolf {record['wolf_no']}. Edition date: {record['date']}. "
                f"{PROVENANCE}\n\n{record['notes']}")
        store(db, dict(collection="libanius", sender_id=people["Libanius"], recipient_id=person_id,
                       addressed_to=name, ref_id=f"libanius.foerster.ep.{n}", route_slug=f"f{n}",
                       letter_number=n, **dates(str(record["date"])), subject_summary="Letter to "+name,
                       latin_text=greek, modern_english=english, translation_source=PROJECT,
                       source_url="https://eulogikon.org/works/libanius-antioch-letters-letters-"+sheet,
                       scan_url=SCAN.format(pages[1]), interesting_note=note))
    inserted = len(seen) - len(skipped)
    if inserted:
        db.execute("UPDATE collections SET letter_count=(SELECT count(*) FROM letters WHERE collection='libanius') "
                   "WHERE slug='libanius'")
    return inserted, skipped


def apply(database, source, dry_run=False):
    uri = database.resolve().as_uri()
    with closing(sqlite3.connect(":memory:" if dry_run else uri+"?mode=rw", uri=True)) as db:
        if dry_run:
            with closing(sqlite3.connect(uri+"?mode=ro", uri=True)) as original:
                original.backup(db)
        db.execute("PRAGMA foreign_keys=ON")
        with db, source.open(encoding="utf-8") as stream:
            db.execute("BEGIN IMMEDIATE")
            return import_letters(db, (json.loads(line) for line in stream))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=INPUT)
    parser.add_argument("--database", type=Path, default=DATABASE)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    inserted, skipped = apply(args.database, args.input, args.dry_run)
    print(f"{'Dry run. ' if args.dry_run else ''}Inserted: {inserted}. Skipped-existing: {len(skipped)}.")
    print("Skipped numbers:", ", ".join(f"F{n}" for n in sorted(skipped)) or "none")
