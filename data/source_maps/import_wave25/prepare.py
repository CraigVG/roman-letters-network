"""Prepare the paired English and Latin journal against the wave 24 catalogue."""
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

BASE = '434db809117ca026eccd3a52e886e70562b26092'
AUDIT = '22745dbcbee64713b4c75ad20922ece975344ff7'
SNAPSHOT = '254a4083ad93b317a9bc684d1d8d6429602de24e'


def replay(original, edits, letter_id):
    text = original
    spans = []
    for e in edits:
        old = e['old']
        require(old and e['new'] != old and original.count(old) == text.count(old) == 1, f'Ambiguous span L{letter_id}')
        start = original.index(old)
        end = start + len(old)
        require(all(end <= a or b <= start for a,b in spans), f'Overlapping spans L{letter_id}')
        require(digest(original) == e['live_sha256'], f'Stale field L{letter_id}')
        e['before_sha256'] = digest(text)
        spans.append((start,end))
        text = text.replace(old, e['new'], 1)
        e['after_sha256'] = digest(text)
    return text


def prepare(folder):
    repo = Path(subprocess.check_output(['git', '-C', folder, 'rev-parse', '--show-toplevel'], text=True).strip())
    inputs = {}
    for name in ['fixes/modernizations.jsonl', 'verdicts.csv', 'REVIEW.md', 'source_repairs.jsonl', 'structural.csv']:
        path = folder / name
        inputs[name] = path.read_bytes()
        pinned = subprocess.check_output(['git', '-C', repo, 'show', f'{AUDIT}:{path.relative_to(repo)}'])
        require(pinned == inputs[name], f'Input drift in {name}')
    verdicts = list(csv.DictReader(io.StringIO(inputs['verdicts.csv'].decode())))
    require(Counter(v['verdict'] for v in verdicts) == {'pass': 86, 'fix': 30, 'reject': 1}, 'Review scope')
    accepted = defaultdict(list)
    for v in verdicts:
        if v['verdict'] in ('pass', 'fix'):
            accepted[int(v['id'])].append(v)
    proposals = list(map(json.loads, inputs['fixes/modernizations.jsonl'].splitlines()))
    require(len(proposals) == len({p['id'] for p in proposals}) == 67 and
            sum(len(p['edits']) for p in proposals) == 107, 'English packet scope')
    repairs = defaultdict(list)
    for r in map(json.loads, inputs['source_repairs.jsonl'].splitlines()):
        require(r['field'] == 'latin_text' and r['source_check'], 'Source repair evidence')
        repairs[r['id']].append(r)
    require(len(repairs) == 21 and sum(map(len, repairs.values())) == 28, 'Source repair scope')
    retained = {}
    previous, _ = journal(HERE.parent / 'import_wave24')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro', uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == previous['after'], 'Expected wave 24 catalogue')
    browse = {r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries, holds = [], {}
    for p in sorted(proposals, key=lambda p: p['id']):
        i = p['id']
        row = db.execute('SELECT * FROM letters WHERE id=?', (i,)).fetchone()
        field = 'modern_english'
        route = f"/letters/{row['collection']}/{row['route_slug'] or row['letter_number']}/"
        require(p['collection'] == row['collection'] and p['letter_number'] == row['letter_number']
                and p['ref_id'] == row['ref_id'] and p['route'] == route and p['snapshot'] == SNAPSHOT, f'Identity L{i}')
        item = browse[i]
        require(item['c'] == row['collection'] and item['n'] == row['letter_number'], f'Browse identity L{i}')
        route = f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        guards = {k: digest(row[k]) for k in ['latin_text', 'english_text', field]}
        require(p['field'] == field and p['target_fields'] == [field] and p['source_field_used'] == 'latin_text'
                and p['replaced_field_sha256'] == {field: p['live_sha256']} and p['live_sha256'] == p['guards'][field]
                and p['source_sha256'] == p['guards']['latin_text'], f'Guard declarations L{i}')
        require(p[field] == p['translation'] and digest(p[field]) == p['output_sha256'], f'Output hash L{i}')
        reviewed = accepted.pop(i)
        require(all(v['ref_id'] == row['ref_id'] and v['field'] == field for v in reviewed), f'Review identity L{i}')
        latin = repairs.pop(i, [])
        require(all(r['ref_id'] == p['ref_id'] and r['live_sha256'] == p['source_sha256'] for r in latin), f'Latin guard L{i}')
        if i == 6395:
            require(len(latin) == len(p['edits']) == 1, 'Deferred full replacement')
            retained[i] = guards
            continue
        approved = []
        remaining = reviewed.copy()
        for e in p['edits']:
            matches = [v for v in remaining if v['old'] == e['old'] and v['reviewed_new'] == e['new']]
            if not matches and i == 6378:
                matches = [v for v in remaining if e['old'].endswith(v['old']) and e['new'] == v['reviewed_new']]
            if not matches and i == 6389:
                require(e['old'] == p['old'] and '[Letter XXI. To Acacius of Beroea, surviving fragment.]' in e['new'],
                        'Relocated fragment in L6389')
                matches = [v for v in remaining if v['old'] in e['old'] and
                           (v['reviewed_new'] == '[See full replacement]' or v['reviewed_new'] in e['new'])]
            require(matches, f'No matching approved finding L{i}')
            for v in matches:
                remaining.remove(v)
            approved.append(dict(e, live_sha256=p['live_sha256'], findings=matches))
        require(not remaining, f'Unaccounted approved finding L{i}')
        require(digest(p['old']) == p['live_sha256'] and p['new'] == p[field]
                and p['translation_input_sha256'] == p['source_sha256'], f'Packet witness L{i}')
        if guards != p['guards']:
            holds[i] = dict(current=guards, expected=p['guards'], english_edits=len(approved), latin_edits=len(latin))
            continue
        after = {field: replay(row[field], approved, i)}
        before = {field: row[field]}
        require(after[field] == p[field] and before[field] == p['old'], f'Replayed English differs L{i}')
        if i == 6153:
            r, = latin
            require(r['new'] == 'ei ullatenus praeferendum,' and 'prae- conjectural' in r['source_check']
                    and 'to be [preferred] to him' in after[field], 'Conjectural supplement L6153')
            r['packet_new'] = r['new']
            r['new'] = 'ei ullatenus [prae]ferendum,'
        if i in (16669, 16678, 16780, 17034):
            prior = db.execute('SELECT recipient_id FROM letters WHERE id=?',(i-1,)).fetchone()
            require(prior[0] == row['recipient_id'] and after[field].startswith('To the same person.'),
                    f'Isidore heading or recipient L{i}')
        if latin:
            before['latin_text'] = row['latin_text']
            after['latin_text'] = replay(row['latin_text'], latin, i)
        entries.append(dict(table='letters', id=i, ref_id=row['ref_id'], before=before, after=after,
                            old_value_sha256=guards, evidence=dict(route=route, packet_route=p['route'], collection=row['collection'],
                            edits=approved, source_repairs=latin, output_sha256={k:digest(v) for k,v in after.items()})))
    require(not accepted and not repairs, 'Approved edit missing from packet')
    queues = {k:dict(before=v['after'], after=v['after'], removed=[], added=[]) for k,v in previous['queues'].items()}
    require(all(sha((ROOT/k).read_bytes()) == q['before'] for k,q in queues.items()), 'Queue drift')
    require(set(retained) == {6395}, 'Full replacement must remain deferred')
    retained.update({i:h['current'] for i,h in holds.items()})
    write_rows(db, entries, 'after')
    header = dict(before=previous['after'], after=fingerprint(db), queues=queues, base=BASE, audit=AUDIT,
                  excluded=sorted(retained), holds=holds, retained_hashes=retained,
                  inputs={k:sha(v) for k,v in inputs.items()}, extra_baseline_paths=previous['extra_baseline_paths'])
    raw = b''.join((json.dumps(x, ensure_ascii=False, separators=(',', ':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw, mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters, {sum(len(e["evidence"]["edits"]) for e in entries)} edits, holds {sorted(holds)}, SHA {sha(raw)}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    prepare(parser.parse_args().folder.resolve())
