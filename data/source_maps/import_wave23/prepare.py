"""Prepare wave 23 from the pinned English-only packet and post-wave-22 database."""
import argparse
import csv
import gzip
import io
import json
import sqlite3
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

BASE = '254a4083ad93b317a9bc684d1d8d6429602de24e'
AUDIT = 'f5f1c533fe4a405d53697344e64f82adfb663ce0'
SNAPSHOT = '3ec488ab65df8abccd44cce4eae86bc5721ca6ba'


def prepare(folder):
    repo = Path(subprocess.check_output(['git', '-C', folder, 'rev-parse', '--show-toplevel'], text=True).strip())
    inputs = {}
    for name in ['fixes/modernizations.jsonl', 'verdicts.csv', 'REVIEW.md', 'source_repairs.jsonl']:
        path = folder / name
        inputs[name] = path.read_bytes()
        pinned = subprocess.check_output(['git', '-C', repo, 'show', f'{AUDIT}:{path.relative_to(repo)}'])
        require(pinned == inputs[name], f'Input drift in {name}')
    verdicts = list(csv.DictReader(io.StringIO(inputs['verdicts.csv'].decode())))
    require(Counter(v['verdict'] for v in verdicts) == {'pass': 73, 'fix': 12, 'reject': 19}, 'Review scope')
    accepted = {(int(v['id']), v['old']): v for v in verdicts if v['verdict'] in ('pass', 'fix')}
    proposals = list(map(json.loads, inputs['fixes/modernizations.jsonl'].splitlines()))
    require(len(proposals) == len({p['id'] for p in proposals}) == 70 and len(accepted) == 85, 'Packet scope')
    repair, = map(json.loads, inputs['source_repairs.jsonl'].splitlines())
    require((repair['id'], repair['field']) == (14101, 'latin_text'), 'Excluded source scope')
    previous, _ = journal(HERE.parent / 'import_wave22')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro', uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == previous['after'], 'Expected wave 22 catalogue')
    entries, holds = [], {}
    for p in sorted(proposals, key=lambda p: p['id']):
        i = p['id']
        row = db.execute('SELECT * FROM letters WHERE id=?', (i,)).fetchone()
        field = 'modern_english'
        route = f"/letters/{row['collection']}/{row['route_slug'] or row['letter_number']}/"
        require(p['collection'] == row['collection'] == 'theodore_studite' and p['letter_number'] == row['letter_number']
                and p['ref_id'] == row['ref_id'] and p['route'] == route and p['snapshot'] == SNAPSHOT, f'Identity L{i}')
        guards = {k: digest(row[k]) for k in ['latin_text', 'english_text', field]}
        require(p['field'] == field and p['target_fields'] == [field] and p['source_field_used'] == 'latin_text'
                and p['replaced_field_sha256'] == {field: p['live_sha256']} and p['live_sha256'] == p['guards'][field]
                and p['source_sha256'] == p['guards']['latin_text'], f'Guard declarations L{i}')
        require(p[field] == p['translation'] and digest(p[field]) == p['output_sha256'], f'Output hash L{i}')
        reviewed = []
        for e in p['edits']:
            v = accepted.pop((i, e['old']))
            require(e['field'] == v['field'] == field and v['ref_id'] == row['ref_id'] and v['source_quote'] == e['source_quote']
                    and v['corrected_sentence'] == e['new'] and v['observed_sha256'] == v['live_sha256'] ==
                    e['live_sha256'] == p['live_sha256'], f'Verdict mismatch L{i}')
            reviewed.append(dict(old=e['old'], new=e['new'], verdict=v['verdict'], source_quote=e['source_quote']))
        if guards != p['guards']:
            holds[i] = dict(current=guards, expected=p['guards'])
            continue
        original = text = row[field]
        spans = []
        for edit in reviewed:
            old = edit['old']
            require(old and original.count(old) == text.count(old) == 1, f'Ambiguous span L{i}')
            start = original.index(old)
            end = start + len(old)
            require(all(end <= a or b <= start for a, b in spans), f'Overlap L{i}')
            spans.append((start, end))
            edit['before_sha256'] = digest(text)
            text = text.replace(old, edit['new'], 1)
            edit['after_sha256'] = digest(text)
        require(text == p[field], f'Replayed English differs L{i}')
        entries.append(dict(table='letters', id=i, ref_id=row['ref_id'], before={field:original}, after={field:text},
                            old_value_sha256=guards, evidence=dict(route=route, edits=reviewed, output_sha256=p['output_sha256'])))
    require(not accepted, 'Approved edit missing from packet')
    queues = {k:dict(before=v['after'], after=v['after'], removed=[], added=[]) for k,v in previous['queues'].items()}
    require(all(sha((ROOT/k).read_bytes()) == q['before'] for k,q in queues.items()), 'Queue drift')
    retained = {i:h['current'] for i,h in holds.items()}
    source_hash = digest(db.execute('SELECT latin_text FROM letters WHERE id=14101').fetchone()[0])
    retained.setdefault(14101, {})['latin_text'] = source_hash
    write_rows(db, entries, 'after')
    header = dict(before=previous['after'], after=fingerprint(db), queues=queues, base=BASE, audit=AUDIT,
                  excluded=sorted(holds), holds=holds, retained_hashes=retained, excluded_source='L14101/latin_text',
                  inputs={k:sha(v) for k,v in inputs.items()}, extra_baseline_paths=previous['extra_baseline_paths'])
    raw = b''.join((json.dumps(x, ensure_ascii=False, separators=(',', ':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw, mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters, {sum(len(e["evidence"]["edits"]) for e in entries)} edits, holds {sorted(holds)}, SHA {sha(raw)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    prepare(parser.parse_args().folder.resolve())
