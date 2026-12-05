#!/usr/bin/env python3
"""Apply the two audited Libanius staging files to an existing Roman Letters database."""
import argparse
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Pin the corrected files, including their letter numbers, row IDs, and complete texts.
PACKETS = (
    ("half1/translations.jsonl", "060851763800ab4103bff0baa9872c691b2a786e52f66a42e8b7a728e07ab866"),
    ("half2/translations.jsonl", "02a054e6973db96e61d4ce8c699d2fbe7a61363a0a1d7623bb93c5ef9cef4209"),
)
PROVENANCE = (
    "Modern English translated from Eulogikon’s Greek text of Förster by Gemini 4 Neon "
    "for the Roman Letters project. OpenAI Codex audited the 331-letter batch in December 2026. "
    "The pre-correction sample had substantive errors in 4 of 50 letters. "
    "All six audit corrections were applied."
)
F515_SOURCE = "https://eulogikon.org/works/libanius-antioch-letters-letters-401-839-swk-gw"


def read_records():
    records = []
    for name, expected_hash in PACKETS:
        data = (HERE / name).read_bytes()
        if hashlib.sha256(data).hexdigest() != expected_hash:
            raise ValueError(f"{name} differs from the corrected and audited packet")
        records.extend(json.loads(line) for line in data.splitlines())
    return records


def import_letters(db, records):
    results = []
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys=ON")
    with db:
        db.execute("BEGIN IMMEDIATE")
        for record in records:
            number = record["foerster_no"]
            [row_id] = record["db_row_ids"]
            rows = db.execute(
                """SELECT id, ref_id, modern_english, translation_source, interesting_note,
                          latin_text, source_url
                   FROM letters WHERE collection='libanius' AND letter_number=?""",
                (number,),
            ).fetchall()
            if len(rows) != 1:
                raise ValueError(f"F{number}: expected one Libanius row, found {len(rows)}")
            row = rows[0]
            if row["id"] != row_id or row["ref_id"] != f"libanius.foerster.ep.{number}":
                raise ValueError(f"F{number}: expected ID {row_id} and its canonical Förster reference")

            note = row["interesting_note"] or ""
            if PROVENANCE not in note.split("\n\n"):
                note = "\n\n".join(filter(None, (note, PROVENANCE)))
            fields = dict(modern_english=record["english"], translation_source="roman_letters_project",
                          interesting_note=note)
            if number == 515:
                fields.update(latin_text=record["greek"], source_url=F515_SOURCE)
            changes = {key: value for key, value in fields.items() if value != row[key]}
            if changes:
                assignments = ", ".join(f"{key}=?" for key in changes)
                db.execute(f"UPDATE letters SET {assignments} WHERE id=?", (*changes.values(), row_id))
            results.append((number, row_id, tuple(changes)))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("database", type=Path, help="Path to the existing roman_letters.db to update")
    args = parser.parse_args()
    try:
        records = read_records()
        uri = args.database.resolve().as_uri() + "?mode=rw"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            results = import_letters(db, records)
    except (OSError, ValueError, sqlite3.Error) as error:
        parser.exit(1, f"Import failed: {error}\n")

    for number, row_id, changes in results:
        status = "changed " + ", ".join(changes) if changes else "unchanged"
        print(f"F{number} (id {row_id}): {status}")
    changed = sum(bool(changes) for _, _, changes in results)
    print(f"Matched {len(results)}; changed {changed}; unchanged {len(results) - changed}.")


if __name__ == "__main__":
    main()
