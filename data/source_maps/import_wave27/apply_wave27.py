"""Replay or reverse the guarded wave 27 packet in one transaction."""
import argparse
import gzip
import json
import sqlite3
import sys
from pathlib import Path
from contextlib import closing

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'import_wave1'))
from apply_wave1 import digest, fingerprint, require, sha, write_rows


def journal():
    raw = gzip.decompress((HERE / 'changes.jsonl.gz').read_bytes())
    require(sha(raw) == (HERE / 'journal.sha256').read_text().strip(), 'Journal checksum')
    header, *entries = map(json.loads, raw.splitlines())
    return header, entries


def check_guards(db, guards):
    for key, hashes in guards.items():
        row = db.execute('select * from letters where id=?', (int(key),)).fetchone()
        require(row and all(digest(row[k]) == h for k, h in hashes.items()), f'Snapshot mismatch L{key}')


def migrate(root, rollback=False):
    header, entries = journal()
    side = 'before' if rollback else 'after'
    uri = (root / 'data/roman_letters.db').resolve().as_uri()
    with closing(sqlite3.connect(uri + '?mode=rw', uri=True)) as db, db:
        db.row_factory = sqlite3.Row
        db.execute('pragma foreign_keys=on')
        db.execute('begin immediate')
        for path, checksum in header['queues'].items():
            require(sha((root / path).read_bytes()) == checksum['after'], f'Queue drift {path}')
        seq = db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
        state = fingerprint(db)
        require(seq == header['sequence_before'] + int(state == header['after']), 'Sequence drift')
        require(state in (header['before'], header['after']), 'Database differs from both journal states')
        if state == header[side]:
            return 0
        if not rollback:
            check_guards(db, header['guards'])
            for author, name in header['insert_guards']['authors'].items():
                require(db.execute('select name from authors where id=?', (int(author),)).fetchone()[0] == name, 'Author guard')
        write_rows(db, entries[::-1] if rollback else entries, side)
        if rollback:
            db.execute("update sqlite_sequence set seq=? where name='letters'", (header['sequence_before'],))
        require(fingerprint(db) == header[side], 'Replay mismatch')
        require(db.execute('pragma integrity_check').fetchone()[0] == 'ok' and
                db.execute('pragma foreign_key_check').fetchone() is None, 'SQLite integrity')
        return len(entries)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=ROOT)
    parser.add_argument('--rollback', action='store_true')
    args = parser.parse_args()
    print(f'{migrate(args.root,args.rollback)} records changed')
