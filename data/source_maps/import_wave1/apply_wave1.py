#!/usr/bin/env python3
"""Replay the reviewed journal against the database and queues of one checkout."""
import argparse
import gzip
import hashlib
import json
import os
import sqlite3
import sys
import tempfile
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "phase2abc"))
from apply_phase2abc import fingerprint, require, write_rows
from packet import digest


def sha(data):
    return hashlib.sha256(data).hexdigest()


def journal():
    raw = gzip.decompress((HERE / "changes.jsonl.gz").read_bytes())
    require(sha(raw) == (HERE / "journal.sha256").read_text().strip(), "Journal checksum mismatch")
    header, *entries = map(json.loads, raw.splitlines())
    return header, entries


def write_database(db, header, entries, side):
    person, *letters = entries
    row = person["after"]
    if side == "after":
        for entry in letters:
            original = db.execute("SELECT * FROM letters WHERE id=?", (entry["id"],)).fetchone()
            require(original and all(digest(original[k]) == checksum
                    for k, checksum in entry["old_value_sha256"].items()), f"Old value mismatch: L{entry['id']}")
        db.execute(f"INSERT INTO authors ({','.join(row)}) VALUES ({','.join('?' for _ in row)})",
                   tuple(row.values()))
    write_rows(db, letters, side)
    if side == "before":
        db.execute("DELETE FROM authors WHERE id=?", (person["id"],))
        db.execute("UPDATE sqlite_sequence SET seq=? WHERE name='authors'", (header["author_sequence"],))


def queue_bytes(raw, remove, add):
    # These two queues contain one CSV record per physical line and are ordered by numeric ID.
    title, *lines = raw.decode().splitlines(keepends=True)
    rows = {int(line.split(",", 1)[0]): line for line in lines}
    require(len(rows) == len(lines), "Duplicate queue ID")
    for line in remove:
        require(rows.pop(int(line.split(",", 1)[0]), None) == line, "Unexpected removed queue row")
    for line in add:
        key = int(line.split(",", 1)[0])
        require(key not in rows, "Duplicate queue addition")
        rows[key] = line
    return (title + "".join(rows[i] for i in sorted(rows))).encode()


def publish_queue(path, raw):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(raw)
            os.fchmod(f.fileno(), path.stat().st_mode & 0o777)
            f.flush()
            os.fsync(f.fileno())
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def migrate(root, rollback):
    header, entries = journal()
    side, other = ("before", "after") if rollback else ("after", "before")
    dbpath = root / "data/roman_letters.db"
    with closing(sqlite3.connect(dbpath.resolve().as_uri() + "?mode=rw", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        state = fingerprint(db)
        require(state in (header["before"], header["after"]), "Database differs from both journal states")
        pending = {}
        for name, q in header["queues"].items():
            path = root / name
            raw = path.read_bytes()
            if sha(raw) == q[side]:
                continue
            require(sha(raw) == q[other], f"Unexpected queue state: {name}")
            remove, add = q["removed"], q["added"]
            pending[path] = queue_bytes(raw, add, remove) if rollback else queue_bytes(raw, remove, add)
            require(sha(pending[path]) == q[side], f"Queue replay mismatch: {name}")
        changed = state != header[side]
        if changed:
            write_database(db, header, entries, side)
            require(fingerprint(db) == header[side], "SQL replay mismatch")
            require(db.execute("PRAGMA integrity_check").fetchone()[0] == "ok" and
                    db.execute("PRAGMA foreign_key_check").fetchone() is None, "SQLite integrity failure")
        # Atomic file replacements precede the SQL commit under the same writer lock.
        # A retry after interruption recognizes either complete version of each CSV.
        for path, raw in pending.items():
            publish_queue(path, raw)
        return f"{side} state verified: {len(entries) if changed else 0} database rows changed, {len(pending)} queue files changed"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT, help="Checkout containing data/ and both queues")
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    try:
        print(migrate(args.root, args.rollback))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Refused: {error}\n")
