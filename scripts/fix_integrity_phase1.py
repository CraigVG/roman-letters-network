"""Apply the reviewed Phase 1 changes to an exact corpus snapshot."""
import argparse
import hashlib
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / "data/source_maps/integrity_phase1"
TABLES = ("authors", "collections", "letters", "people_mentioned", "places_mentioned")


def fingerprint(db):
    """Logical fingerprint, stable across SQLite file layouts and journaling modes."""
    digest = hashlib.sha256()
    for table in TABLES:
        digest.update(table.encode())
        for row in db.execute(f"SELECT * FROM {table} ORDER BY id"):
            digest.update(json.dumps(tuple(row), ensure_ascii=False, separators=(",", ":")).encode())
            digest.update(b"\n")
    return digest.hexdigest()


def apply_record(db, change):
    table, key = change["table"], change["id"]
    before, after = change["before"], change["after"]
    columns = {row[1] for row in db.execute(f"PRAGMA table_info({table})")} if table in TABLES else set()
    fields = list(before or after)
    if not set(fields) <= columns or not fields:
        raise ValueError(f"Invalid fields for {table} #{key}")
    current = db.execute(f"SELECT {','.join(fields)} FROM {table} WHERE id=?", (key,)).fetchone()
    if (dict(zip(fields, current)) if current else None) != before:
        raise ValueError(f"Changed baseline for {table} #{key}")
    if before is None:
        marks = ",".join("?" for _ in fields)
        db.execute(f"INSERT INTO {table} ({','.join(fields)}) VALUES ({marks})", tuple(after.values()))
    elif after is None:
        if table not in ("authors", "people_mentioned"):
            raise ValueError(f"Unsupported deletion in {table}")
        db.execute(f"DELETE FROM {table} WHERE id=?", (key,))
    else:
        assignments = ",".join(f"{field}=?" for field in fields)
        db.execute(f"UPDATE {table} SET {assignments} WHERE id=?", (*[after[f] for f in fields], key))


def migrate(path, dry_run=False, packet=PACKET):
    db = sqlite3.connect(f"{path.resolve().as_uri()}?mode={'ro' if dry_run else 'rw'}", uri=True)
    if dry_run:
        copy = sqlite3.connect(":memory:")
        db.backup(copy)
        db.close()
        db = copy
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        state = fingerprint(db)
        expected = json.loads((packet / "fingerprints.json").read_text())
        if state == expected["after"]:
            db.rollback()
            return 0
        if state != expected["before"]:
            raise ValueError("Database differs from the reviewed baseline and result")
        count = 0
        with (packet / "changes.jsonl").open() as records:
            for line in records:
                apply_record(db, json.loads(line))
                count += 1
        if db.execute("PRAGMA foreign_key_check").fetchone() or fingerprint(db) != expected["after"]:
            raise ValueError("Migrated corpus failed readback")
        db.commit()
        return count
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data/roman_letters.db")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--quarantine", action="store_true", help="Apply the reviewed translation quarantine packet")
    args = parser.parse_args()
    count = migrate(args.db, args.dry_run, PACKET.with_name("translation_quarantine") if args.quarantine else PACKET)
    print(f"{'Dry run' if args.dry_run else 'Applied'}: {count} row changes")
