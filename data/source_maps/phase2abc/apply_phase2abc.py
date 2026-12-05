#!/usr/bin/env python3
"""Apply or roll back the audited ABC packet. Run with Python 3.9+."""

import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import sqlite3
import tempfile
from pathlib import Path

from packet import HERE, ROOT, compile_plan, require

BASE = "57d4400865b042c1ce3106c121850bd1725e2f02846be76e89f5b246e13f84cf"
TABLES = ("authors", "letters", "collections", "sqlite_sequence")


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def fingerprint(db):
    h = hashlib.sha256()
    for table in TABLES:
        for r in db.execute(f"select * from {table} order by rowid"):
            h.update(encoded(tuple(r)))
    return h.hexdigest()


def publish(path, data):
    if path.exists():
        require(path.read_bytes() == data, f"Packet or journal mismatch: {path.name}")
        return
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as file:
        temp = Path(file.name)
        try:
            file.write(data)
            file.flush()
            os.fsync(file.fileno())
            os.link(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def input_hashes():
    files = sorted(
        [
            *HERE.glob("[ABC]/*"),
            HERE / "decisions.json",
            HERE / "AUDIT.md",
            HERE.parent / "translation_quarantine/changes.jsonl",
            ROOT / "RETRANSLATE_QUEUE.csv",
        ]
    )
    hashes = {str(p.relative_to(ROOT)): hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    audit = (HERE / "AUDIT.md").read_text()
    for path in sorted(HERE.glob("[ABC]/*")):
        key = "2" + path.parent.name + "_" + path.stem
        match = re.search(r"`" + key + r"`: `([a-f0-9]{64})`", audit)
        require(match and hashes[str(path.relative_to(ROOT))] == match[1], f"Audited input changed: {key}")
    return hashes


def write_rows(db, entries, side):
    other = "before" if side == "after" else "after"
    for e in entries:
        table = e["table"]
        require(table in ("letters", "collections"), "Unknown journal table")
        before, after = e[other], e[side]
        fields = list((before or after).keys())
        actual = db.execute(f"select {','.join(fields)} from {table} where id=?", (e["id"],)).fetchone()
        require((dict(actual) if actual else None) == before, f"{table}/{e['id']}: unexpected {other} state")
        if after is None:
            db.execute(f"delete from {table} where id=?", (e["id"],))
        elif before is None:
            db.execute(
                f"insert into {table} ({','.join(after)}) values ({','.join('?' for _ in after)})",
                tuple(after.values()),
            )
        else:
            setters = ",".join(f"{field}=?" for field in after)
            db.execute(f"update {table} set {setters} where id=?", (*after.values(), e["id"]))


def migrate(path, dest, rollback):
    journal = dest / "changes.jsonl.gz"
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        state = fingerprint(db)
        hashes = input_hashes()
        saved = None
        if journal.exists():
            saved = gzip.decompress(journal.read_bytes()).splitlines()
            header = json.loads(saved[0])
            require(header["inputs"] == hashes and header["before"] == BASE, "Packet fingerprint mismatch")
            require(
                hashlib.sha256(b"\n".join(saved[1:]) + b"\n").hexdigest() == header["entries_sha256"],
                "Damaged journal entries",
            )
            for name, checksum in header["sidecars"].items():
                require(hashlib.sha256((dest / name).read_bytes()).hexdigest() == checksum, f"Damaged {name}")
            if state == header["after"]:
                if not rollback:
                    return "Already applied: 0 changes"
                write_rows(db, (json.loads(line) for line in reversed(saved[1:])), "before")
                db.execute(
                    "update sqlite_sequence set seq=? where name='letters'", (header["sequence_before"],)
                )
                require(fingerprint(db) == BASE, "Rollback did not reproduce the base")
                db.commit()
                return "Rolled back: original catalogue, texts and sequence verified"
        require(state == BASE, "Database differs from the audited base and recorded after-state")
        if rollback:
            require(saved is not None, "Rollback requires the changes journal")
            return "Already rolled back: 0 changes"
        seq = db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
        entries, queue, receipts, stats = compile_plan(db)
        data = b"".join(encoded(e) for e in entries)
        queue_file = io.StringIO(newline="")
        writer = csv.DictWriter(queue_file, fieldnames=list(queue[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(queue)
        sidecars = {
            "retranslation_queue.csv": queue_file.getvalue().encode(),
            "cleanups.jsonl": b"".join(encoded(e) for e in receipts),
            "counts.json": (json.dumps(stats, indent=2) + "\n").encode(),
        }
        write_rows(db, entries, "after")
        require(
            db.execute("pragma integrity_check").fetchone()[0] == "ok"
            and not db.execute("pragma foreign_key_check").fetchone(),
            "SQLite integrity check",
        )
        header = dict(
            before=BASE,
            after=fingerprint(db),
            sequence_before=seq,
            inputs=hashes,
            entries_sha256=hashlib.sha256(data).hexdigest(),
            sidecars={name: hashlib.sha256(content).hexdigest() for name, content in sidecars.items()},
        )
        raw = encoded(header) + data
        if saved:
            require(saved == raw.splitlines(), "Recompiled journal differs")
        for name, content in sidecars.items():
            publish(dest / name, content)
        if not saved:
            publish(journal, gzip.compress(raw, mtime=0))
        fd = os.open(dest, os.O_RDONLY)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        db.commit()
        return json.dumps(stats, indent=2)
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data/roman_letters.db")
    parser.add_argument("--journal-dir", type=Path, default=HERE)
    parser.add_argument("--rollback", action="store_true")
    args = parser.parse_args()
    try:
        print(migrate(args.db, args.journal_dir, args.rollback))
    except (ValueError, OSError, sqlite3.Error) as error:
        parser.exit(1, f"Refused: {error}\n")
