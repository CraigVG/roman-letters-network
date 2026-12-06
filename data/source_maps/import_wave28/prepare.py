"""Reproduce the release journal from the Discovery packet and wave 27 database."""
import argparse
import gzip
import json
from pathlib import Path
import sqlite3
import sys
import tempfile

from apply_wave28 import HERE, fingerprint, require, sha


def prepare(discovery_wave, baseline):
    data = (discovery_wave / "payload.json").read_bytes()
    require(sha(data) == "3c64d46ba26cf0c84847ea38b63927314d6e0cc9fd128e7aa0a6a0c6a7d4f3c3", "Discovery packet checksum")
    packet = json.loads(data)
    base = baseline.read_bytes()
    require(sha(base) == packet["database_sha256"], "Wave 27 database checksum")
    sys.path.insert(0, str(discovery_wave / "work"))
    # The Discovery rehearsal imports its sibling prepare.py, resolved from this path.
    from rehearse import apply
    with tempfile.TemporaryDirectory() as temp:
        scratch = Path(temp) / "roman_letters.db"
        scratch.write_bytes(base)
        db = sqlite3.connect(scratch)
        try:
            db.row_factory = sqlite3.Row
            before = fingerprint(db)
            sequence = dict(db.execute("select name,seq from sqlite_sequence"))
            db.execute("pragma foreign_keys=on")
            with db:
                apply(db, packet)
            header = dict(revision=packet["revision"], before=before, after=fingerprint(db), sequence=sequence,
                          read_guards=packet["read_guards"], payload_sha256=sha(data), retain=packet["retain"])
        finally:
            db.close()
    entries = [header, *packet["operations"]]
    journal = b"".join((json.dumps(e, ensure_ascii=False, separators=(",", ":"))+"\n").encode() for e in entries)
    for path, content in ((HERE / "changes.jsonl.gz", gzip.compress(journal, mtime=0)),
                          (HERE / "journal.sha256", (sha(journal)+"\n").encode())):
        if path.exists():
            equal = gzip.decompress(path.read_bytes()) == journal if path.suffix == ".gz" else path.read_bytes() == content
            require(equal, f"Existing journal differs: {path}")
        else:
            path.write_bytes(content)
    return sha(journal)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("discovery_wave", type=Path)
    parser.add_argument("baseline_database", type=Path)
    args = parser.parse_args()
    print(prepare(args.discovery_wave.resolve(), args.baseline_database))
