#!/usr/bin/env python3
"""Apply or reverse the wave 3 source-text journal and its queue changes."""

import argparse
import gzip
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "import_wave1"))
from apply_wave1 import (
    digest,
    fingerprint,
    publish_queue,
    queue_bytes,
    require,
    sha,
    write_rows,
)


def journal():
    raw = gzip.decompress((HERE / "changes.jsonl.gz").read_bytes())
    require(
        sha(raw) == (HERE / "journal.sha256").read_text().strip(),
        "Journal checksum mismatch",
    )
    header, *entries = map(json.loads, raw.splitlines())
    for name, key in (
        ("synesius_recheck.jsonl", "scans_sha256"),
        ("retranslation.csv", "worklist_sha256"),
    ):
        require(
            sha((HERE / name).read_bytes()) == header[key],
            f"Packet checksum mismatch: {name}",
        )
    return header, entries


def write_database(db, entries, side):
    if side == "after":
        for entry in entries:
            row = db.execute(
                "SELECT * FROM letters WHERE id=?", (entry["id"],)
            ).fetchone()
            require(
                row
                and all(
                    digest(row[k]) == h for k, h in entry["old_value_sha256"].items()
                ),
                f"Old value mismatch: L{entry['id']}",
            )
    write_rows(db, entries, side)


def migrate(root, rollback):
    header, entries = journal()
    side, other = ("before", "after") if rollback else ("after", "before")
    path = (root / "data/roman_letters.db").resolve()
    with closing(sqlite3.connect(path.as_uri() + "?mode=rw", uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        state = fingerprint(db)
        require(
            state in (header["before"], header["after"]),
            "Database differs from both journal states",
        )
        pending = {}
        for name, queue in header["queues"].items():
            path = root / name
            raw = path.read_bytes()
            if sha(raw) == queue[side]:
                continue
            require(sha(raw) == queue[other], f"Unexpected queue state: {name}")
            remove, add = queue["removed"], queue["added"]
            pending[path] = (
                queue_bytes(raw, add, remove)
                if rollback
                else queue_bytes(raw, remove, add)
            )
            require(sha(pending[path]) == queue[side], f"Queue replay mismatch: {name}")
        changed = state != header[side]
        if changed:
            write_database(db, entries, side)
            require(fingerprint(db) == header[side], "SQL replay mismatch")
            require(
                db.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
                and db.execute("PRAGMA foreign_key_check").fetchone() is None,
                "SQLite integrity failure",
            )
        # The writer lock covers queue publication. A retry accepts either complete version of each file.
        for path, raw in pending.items():
            publish_queue(path, raw)
        return f"{side} state verified: {len(entries) if changed else 0} database rows changed, {len(pending)} queue files changed"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    try:
        print(migrate(args.root, args.rollback))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Refused: {error}")
