"""Replay or reverse the amended wave 28 packet in one transaction."""
import argparse
from contextlib import closing
import gzip
import json
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / "import_wave27"))
from apply_wave27 import fingerprint, require, digest, sha


def migrate(root, rollback=False, packet=HERE):
    raw = gzip.decompress((packet / "changes.jsonl.gz").read_bytes())
    require(sha(raw) == (packet / "journal.sha256").read_text().strip(), "Journal checksum")
    header, *ops = map(json.loads, raw.splitlines())
    source, target = ("after", "before") if rollback else ("before", "after")
    uri = (root / "data/roman_letters.db").resolve().as_uri() + "?mode=rw"
    with closing(sqlite3.connect(uri, uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute("pragma foreign_keys=on")
        db.execute("begin immediate")
        state = fingerprint(db)
        if state == header[target]:
            return 0
        require(state == header[source], "Unexpected catalogue fingerprint")
        for g in header["read_guards"]:
            value = db.execute(f"select {g['field']} from {g['table']} where id=?", (g["id"],)).fetchone()
            require(value and value[0] == g["value"] and digest(value[0]) == g["sha256"], f"Read guard {g['id']}")
        for op in reversed(ops) if rollback else ops:
            table, ident = op["table"], op["id"]
            old, new = op[source], op[target]
            fields = list((old or new).keys())
            row = db.execute(f"select {','.join(fields)} from {table} where id=?", (ident,)).fetchone()
            require((dict(row) if row else None) == old, f"Value guard {table} {ident}")
            for side, key in (("before", "old_sha256"), ("after", "new_sha256")):
                if op[side] is not None:
                    require({k: digest(v) for k, v in op[side].items()} == op[key], f"Hash guard {table} {ident}")
            if new is None:
                db.execute(f"delete from {table} where id=?", (ident,))
            elif old is None:
                for key in op["absent"]:
                    clause = " and ".join(f"{k}=?" for k in key)
                    require(not db.execute(f"select 1 from {table} where {clause}", tuple(key.values())).fetchone(),
                            f"Absence guard {table} {key}")
                db.execute(f"insert into {table} ({','.join(fields)}) values ({','.join('?' for _ in fields)})", tuple(new.values()))
            else:
                db.execute(f"update {table} set {','.join(k+'=?' for k in fields)} where id=?", (*new.values(), ident))
        if rollback:
            for table in ("letters", "authors"):
                db.execute("update sqlite_sequence set seq=? where name=?", (header["sequence"][table], table))
        require(fingerprint(db) == header[target], "Catalogue replay mismatch")
        require(db.execute("pragma integrity_check").fetchone()[0] == "ok" and
                db.execute("pragma foreign_key_check").fetchone() is None, "SQLite integrity")
        return len(ops)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--rollback", action="store_true")
    parser.add_argument("--packet", type=Path, default=HERE)
    args = parser.parse_args()
    print(f"{migrate(args.root, args.rollback, args.packet)} records changed")
