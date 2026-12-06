"""Prepare the paired English and Latin journal against the wave 23 catalogue."""
import argparse
import csv
import gzip
import io
import json
import sqlite3
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

BASE = '00219bae394e8138fbe926685acf2d2a0bf2c24d'
AUDIT = '18143e1c67740f1c0c3bf75d9fa7c24231d847a3'
SNAPSHOT = '3ec488ab65df8abccd44cce4eae86bc5721ca6ba'


def replay(original, edits, letter_id):
    text = original
    spans = []
    for e in edits:
        old = e['old']
        require(old and e['new'] != old and original.count(old) == text.count(old) == 1, f'Ambiguous span L{letter_id}')
        start = original.index(old)
        end = start + len(old)
        require(all(end <= a or b <= start for a,b in spans), f'Overlapping spans L{letter_id}')
        require(digest(original) == e['live_sha256'] and digest(text) == e['before_sha256'], f'Stale edit L{letter_id}')
        spans.append((start,end))
        text = text.replace(old, e['new'], 1)
        e['after_sha256'] = digest(text)
    return text


def prepare(folder):
    repo = Path(subprocess.check_output(['git', '-C', folder, 'rev-parse', '--show-toplevel'], text=True).strip())
    inputs = {}
    for name in ['fixes/modernizations.jsonl', 'verdicts.csv', 'REVIEW.md', 'source_repairs.jsonl']:
        path = folder / name
        inputs[name] = path.read_bytes()
        pinned = subprocess.check_output(['git', '-C', repo, 'show', f'{AUDIT}:{path.relative_to(repo)}'])
        require(pinned == inputs[name], f'Input drift in {name}')
    verdicts = list(csv.DictReader(io.StringIO(inputs['verdicts.csv'].decode())))
    require(Counter(v['verdict'] for v in verdicts) == {'pass': 116, 'fix': 12, 'reject': 5}, 'Review scope')
    accepted = {(int(v['id']), v['old']): v for v in verdicts if v['verdict'] in ('pass', 'fix')}
    proposals = list(map(json.loads, inputs['fixes/modernizations.jsonl'].splitlines()))
    require(len(proposals) == len({p['id'] for p in proposals}) == 71 and len(accepted) == 128, 'Packet scope')
    repairs = defaultdict(list)
    ocr = {int(v['finding']):v for v in accepted.values() if v['error_type'] == 'source_ocr'}
    for r in map(json.loads, inputs['source_repairs.jsonl'].splitlines()):
        v = ocr.pop(r['finding'])
        require(r['field'] == 'latin_text' and r['id'] == int(v['id']) and r['ref_id'] == v['ref_id']
                and r['live_sha256'] == v['latin_sha256'] and r['edition_url'], 'Source verdict mismatch')
        repairs[r['id']].append(r)
    require(not ocr and len(repairs) == 18 and sum(map(len, repairs.values())) == 24, 'Source repair scope')
    previous, _ = journal(HERE.parent / 'import_wave23')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro', uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == previous['after'], 'Expected wave 23 catalogue')
    entries, holds = [], {}
    for p in sorted(proposals, key=lambda p: p['id']):
        i = p['id']
        row = db.execute('SELECT * FROM letters WHERE id=?', (i,)).fetchone()
        field = 'modern_english'
        route = f"/letters/{row['collection']}/{row['route_slug'] or row['letter_number']}/"
        require(p['collection'] == row['collection'] and p['letter_number'] == row['letter_number']
                and p['ref_id'] == row['ref_id'] and p['route'] == route and p['snapshot'] == SNAPSHOT, f'Identity L{i}')
        guards = {k: digest(row[k]) for k in ['latin_text', 'english_text', field]}
        require(p['field'] == field and p['target_fields'] == [field] and p['source_field_used'] == 'latin_text'
                and p['replaced_field_sha256'] == {field: p['live_sha256']} and p['live_sha256'] == p['guards'][field]
                and p['source_sha256'] == p['guards']['latin_text'], f'Guard declarations L{i}')
        require(p[field] == p['translation'] and digest(p[field]) == p['output_sha256'], f'Output hash L{i}')
        approved = []
        for e in p['edits']:
            v = accepted.pop((i, e['old']))
            require(e['id'] == i and e['field'] == v['field'] == field and v['ref_id'] == row['ref_id']
                    and v['accepted_new'] == e['new'] and v['observed_sha256'] == v['live_sha256'] ==
                    e['live_sha256'] == p['live_sha256'] and v['latin_sha256'] == p['source_sha256'], f'Verdict mismatch L{i}')
            approved.append(dict(e, finding=int(v['finding']), verdict=v['verdict'], source_quote=v['source_quote']))
        latin = repairs.pop(i, [])
        require(digest(p['old']) == p['live_sha256'] and p['new'] == p[field]
                and p['translation_input_sha256'] == p['source_sha256'], f'Packet witness L{i}')
        if guards != p['guards']:
            holds[i] = dict(current=guards, expected=p['guards'], english_edits=len(approved), latin_edits=len(latin))
            continue
        after = {field: replay(row[field], approved, i)}
        before = {field: row[field]}
        require(after[field] == p[field] and before[field] == p['old'], f'Replayed English differs L{i}')
        if latin:
            before['latin_text'] = row['latin_text']
            after['latin_text'] = replay(row['latin_text'], latin, i)
        entries.append(dict(table='letters', id=i, ref_id=row['ref_id'], before=before, after=after,
                            old_value_sha256=guards, evidence=dict(route=route, collection=row['collection'],
                            edits=approved, source_repairs=latin, output_sha256={k:digest(v) for k,v in after.items()})))
    require(not accepted and not repairs, 'Approved edit missing from packet')
    queues = {k:dict(before=v['after'], after=v['after'], removed=[], added=[]) for k,v in previous['queues'].items()}
    require(all(sha((ROOT/k).read_bytes()) == q['before'] for k,q in queues.items()), 'Queue drift')
    retained = {i:h['current'] for i,h in holds.items()}
    write_rows(db, entries, 'after')
    header = dict(before=previous['after'], after=fingerprint(db), queues=queues, base=BASE, audit=AUDIT,
                  excluded=sorted(holds), holds=holds, retained_hashes=retained,
                  inputs={k:sha(v) for k,v in inputs.items()}, extra_baseline_paths=previous['extra_baseline_paths'])
    raw = b''.join((json.dumps(x, ensure_ascii=False, separators=(',', ':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw, mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters, {sum(len(e["evidence"]["edits"]) for e in entries)} edits, holds {sorted(holds)}, SHA {sha(raw)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    prepare(parser.parse_args().folder.resolve())
