#!/usr/bin/env python3
"""Apply the audited Phase 2D packet, or verify a previously applied packet."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile

HERE = Path(__file__).resolve().parent
DATABASE = HERE.parents[1] / "roman_letters.db"
FIELDS = set("sender_id recipient_id addressed_to year_approx year_min year_max "
             "origin_place origin_lat origin_lon origin_confidence dest_place dest_lat "
             "dest_lon dest_confidence distance_km".split())
PAPAL_KEY = "boniface-first-defensor-and-deacon-later-pope-boniface-iii"
IDENTIFICATION = ("Gregory I, MGH XIII.41 (letters.id=727), identifies the first defensor "
                  "as the deacon he sent to Constantinople.")


def read_lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def load_packet():
    """Retain the verbatim v2 packet on disk and apply its sole reviewed amendment."""
    patches = read_lines(HERE / "patches.jsonl")
    people = read_lines(HERE / "new_people.jsonl")
    by_key = {p["key"]: p for p in people}
    if len(people) != len(by_key):
        raise ValueError("Repeated person key")
    keys = ("boniface-first-defensor-under-gregory-i", "boniface-deacon-at-constantinople-under-gregory-i")
    first, deacon = [by_key.pop(key) for key in keys]
    for number, letter, key in zip((567, 586), (579, 735), keys):
        patch = patches[number - 1]
        if (patch["letter_id"], patch["field"], patch["new"]) != (letter, "recipient_id", {"new_person": key}):
            raise ValueError(f"Unexpected Boniface record at v2#{number}")
        patch["new"] = {"new_person": PAPAL_KEY}
    by_key[PAPAL_KEY] = dict(first, key=PAPAL_KEY,
        name="Boniface, first defensor and deacon under Gregory I (later Pope Boniface III)",
        role="first defensor, then deacon", letter_ids=first["letter_ids"] + deacon["letter_ids"],
        attestations=first["attestations"] + deacon["attestations"])
    return patches, sorted(by_key.values(), key=lambda p: p["key"])


def plan(patches, people, sequence):
    """Make a reversible, deterministic journal. Bind it to both unamended inputs."""
    hashes = {f: hashlib.sha256((HERE / f).read_bytes()).hexdigest()
              for f in ("patches.jsonl", "new_people.jsonl")}
    header = dict(table="sqlite_sequence", name="authors", before=sequence,
                  after=sequence + len(people), sha256=hashes)
    ids = {}
    journal = [header]
    for i, p in enumerate(people, sequence + 1):
        ids[p["key"]] = i
        notes = f"Attested period: {p['attested_period']}. Source: {p['source']}"
        if p["key"] == PAPAL_KEY:
            notes += " " + IDENTIFICATION
        row = dict(id=i, name=p["name"], name_latin=None, birth_year=p["birth_year"],
                   death_year=p["death_year"], role=p["role"], location=None, lat=None,
                   lon=None, notes=notes, bio=None, location_confidence="unknown")
        journal.append(dict(table="authors", key=p["key"], after=row))

    letters = {}
    links = set()
    for p in patches:
        i, f, value = p["letter_id"], p["field"], p["new"]
        letter = letters.setdefault(i, dict(table="letters", id=i, before={}, after={}))
        if f not in FIELDS or f in letter["before"]:
            raise ValueError(f"Invalid or repeated patch at L{i}.{f}")
        if isinstance(value, dict):
            if f not in ("sender_id", "recipient_id"):
                raise ValueError(f"Unexpected person link at L{i}.{f}")
            key = value["new_person"]
            links.add((key, i))
            value = ids[key]
        if value == p["old"]:
            raise ValueError(f"Empty patch at L{i}.{f}")
        letter["before"][f] = p["old"]
        letter["after"][f] = value
    if links != {(p["key"], i) for p in people for i in p["letter_ids"]}:
        raise ValueError("Person attestations and patched links disagree")
    return journal + list(letters.values())


def matches(db, journal, side):
    """Check every touched letter field and each complete inserted author row."""
    for entry in journal[1:]:
        if entry["table"] == "authors":
            row = entry["after"]
            found = db.execute("SELECT * FROM authors WHERE id=? OR name=?",
                               (row["id"], row["name"])).fetchall()
            expected = [row] if side == "after" else []
            if [dict(r) for r in found] != expected:
                raise ValueError(f"Author mismatch ({side}) for {entry['key']}")
        else:
            expected = entry[side]
            row = db.execute(f"SELECT {', '.join(expected)} FROM letters WHERE id=?",
                             (entry["id"],)).fetchone()
            if row is None:
                raise ValueError(f"Missing L{entry['id']}")
            for f, v in expected.items():
                if row[f] != v:
                    raise ValueError(f"L{entry['id']}.{f}: expected {v!r} ({side}), found {row[f]!r}")


def publish(path, journal):
    # Publish the complete recovery file before SQLite commits. A crash here leaves
    # either the original DB (safe to retry with this journal) or the finished DB.
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        tmp = Path(stream.name)
        try:
            for entry in journal:
                stream.write(json.dumps(entry, ensure_ascii=False, separators=(",", ":")) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
            os.link(tmp, path)  # refuse to replace an existing journal
            directory = os.open(path.parent, os.O_RDONLY)
            try:
                os.fsync(directory)
            finally:
                os.close(directory)
        finally:
            tmp.unlink(missing_ok=True)


def migrate(db_path, log_path, rollback=False):
    patches, people = load_packet()
    db = sqlite3.connect(db_path.resolve().as_uri() + "?mode=rw", uri=True)
    db.row_factory = sqlite3.Row
    try:
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        seq = db.execute("SELECT seq FROM sqlite_sequence WHERE name='authors'").fetchone()[0]
        saved = read_lines(log_path) if log_path.exists() else None
        if rollback and not saved:
            raise ValueError("Rollback requires the changes journal")
        journal = plan(patches, people, saved[0]["before"] if saved else seq)
        header = journal[0]
        if saved is not None:
            if saved != journal:
                raise ValueError("Journal disagrees with the audited inputs")
            if seq >= header["after"]:
                matches(db, journal, "after")
                if not rollback:
                    return "Already applied: 0 rows changed"
                if seq != header["after"]:
                    raise ValueError("Author sequence advanced after import; review before rollback")
        if not rollback or seq == header["before"]:
            if seq != header["before"]:
                raise ValueError("Unexpected author sequence")
            matches(db, journal, "before")
            if rollback:
                return "Already rolled back: 0 rows changed"
        elif seq != header["after"]:
            raise ValueError("Unexpected author sequence for rollback")

        side = "before" if rollback else "after"
        entries = reversed(journal[1:]) if rollback else journal[1:]
        for entry in entries:
            if entry["table"] == "letters":
                values = entry[side]
                setters = ", ".join(f"{f}=?" for f in values)
                db.execute(f"UPDATE letters SET {setters} WHERE id=?", (*values.values(), entry["id"]))
            elif rollback:
                db.execute("DELETE FROM authors WHERE id=?", (entry["after"]["id"],))
            else:
                values = entry["after"]
                columns = ", ".join(values)
                placeholders = ", ".join("?" for _ in values)
                db.execute(f"INSERT INTO authors ({columns}) VALUES ({placeholders})", tuple(values.values()))
        if rollback:
            db.execute("UPDATE sqlite_sequence SET seq=? WHERE name='authors'", (header["before"],))
        matches(db, journal, side)
        if saved is None:
            publish(log_path, journal)
        db.commit()
        action = "Rolled back" if rollback else "Applied"
        return f"{action} {len(patches)} field patches on {len(journal)-len(people)-1} letters and {len(people)} authors"
    finally:
        db.close()  # rolls back any uncommitted transaction


def main(rollback=False):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=DATABASE)
    parser.add_argument("--log", type=Path, default=HERE / "changes.jsonl")
    args = parser.parse_args()
    try:
        print(migrate(args.db, args.log, rollback))
    except (ValueError, sqlite3.Error, OSError) as error:
        parser.exit(1, f"Refused: {error}\n")


if __name__ == "__main__":
    main()
