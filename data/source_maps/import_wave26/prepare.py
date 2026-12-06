"""Build the wave 26 Libanius journal from the two pinned audit decisions."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

AUDIT = 'd62b1512890c2e26152e48c906b3c9ce034eac81'
BASE = '76c284040023454b87bd29dc22340e95a49c2e12'
SNAPSHOT = '3ec488ab65df8abccd44cce4eae86bc5721ca6ba'


def apply_repairs(original, repairs, proposal):
    text = original
    for repair in repairs:
        old = repair['old']
        require(repair['ref_id'] == proposal['ref_id'] and repair['field'] == 'latin_text'
                and repair['live_sha256'] == digest(original), f"Greek guard L{repair['id']}")
        require(old and text.count(old) == original.count(old) == 1, f"Non-unique Greek span L{repair['id']}")
        text = text.replace(old, repair['new'], 1)
        if 'new_sha256' in repair:
            require(digest(text) == repair['new_sha256'], f"Greek output L{repair['id']}")
    return text


def prepare(folder):
    repo = Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    hashes = {}
    def read(name):
        path = folder/name
        data = path.read_bytes()
        require(data == subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']), f'Input drift {name}')
        hashes[name] = sha(data)
        return data.decode()

    proposals, submitted, reviews = {}, defaultdict(list), {}
    for part, size in [(1,39),(2,39),(3,37)]:
        records = list(map(json.loads, read(f'translations_part{part}.jsonl').splitlines()))
        assignments = csv.DictReader(io.StringIO(read(f'part{part}.csv')))
        require([p['id'] for p in records] == [int(r['id']) for r in assignments] and len(records)==size, f'Assignment {part}')
        proposals.update((p['id'],p) for p in records)
        repairs = list(map(json.loads,read(f'source_repairs_part{part}.jsonl').splitlines()))
        require(len(repairs) == {1:17,2:22,3:34}[part], f'Repair count {part}')
        if part == 1:
            withdrawn = repairs[1]
            require((withdrawn['id'], withdrawn['old'], withdrawn['new']) == (15383,'δεδήλωται','δεδήλαται'), 'Withdrawal')
        for repair in repairs:
            submitted[repair['id']].append(repair)
    for key, counts in [('p12',{'pass':72,'fix':6}),('p3',{'pass':34,'fix':3})]:
        rows = list(csv.DictReader(io.StringIO(read(f'review_neon/verdicts_{key}.csv'))))
        require(Counter(r.get('verdict',r.get('overall_verdict')) for r in rows) == counts, f'Verdict scope {key}')
        reviews.update((int(r['id']),r) for r in rows)
    require(len(proposals)==115 and set(proposals)==set(reviews) and set(submitted)<=set(reviews), 'Review coverage')
    p12 = read('review_neon/REVIEW_p12.md')
    p3 = read('review_neon/REVIEW_p3.md')
    additional = {r['id']:r for line in p12.splitlines() if line.startswith('{"id":') for r in [json.loads(line)]}
    require(set(additional)=={15384,15388,15492}, 'Additional repairs')
    # Section 3 gives corrected source and translation hashes, in that order, for all six affected letters.
    expected = {}
    for section in p12.split('#### `')[1:]:
        i = int(section.split('`',1)[0])
        digests = re.findall(r'`([0-9a-f]{64})`', section.split('\n---')[0])
        require(len(digests)==2, f'Audit checksum pair L{i}')
        expected[i] = digests
    require(set(expected)=={15383,15384,15388,15455,15492,15502}, 'P12 hash scope')
    previous,_ = journal(HERE.parent/'import_wave25')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as live:
        live.backup(db)
    db.row_factory = sqlite3.Row
    require(fingerprint(db)==previous['after'], 'Expected wave 25 catalogue')
    browse = {r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries,holds = [],{}
    for i,p in sorted(proposals.items()):
        row = db.execute('select * from letters where id=?',(i,)).fetchone()
        v = reviews[i]
        item = browse[i]
        route = f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        require(row['collection']==p['collection']==item['c']=='libanius' and v['ref_id']==p['ref_id']==row['ref_id']
                and int(v['letter_number'])==p['letter_number']==row['letter_number']==item['n'] and route==p['route']
                and p['snapshot']==SNAPSHOT and v['guards_verified']=='true', f'Identity L{i}')
        guards = {k:digest(row[k]) for k in ('latin_text','english_text','modern_english')}
        require(p['source_field_used']=='latin_text' and p['source_sha256']==p['guards']['latin_text']
                and p['target_fields']==['modern_english'] and p['replaced_field_sha256']=={'modern_english':p['guards']['modern_english']},
                f'Packet guards L{i}')
        text = p['translation']
        require(digest(text)==p['output_sha256']==p['passes']['final_sha256'],f'Packet English L{i}')
        repairs = [r for r in submitted[i] if r!=withdrawn]
        if i in additional:
            repairs.append(additional[i])
        if guards!=p['guards']:
            holds[i]=dict(current=guards,expected=p['guards'],source_repairs=repairs)
            continue
        original = row['latin_text']
        require(digest(apply_repairs(original,submitted[i],p))==p['translation_input_sha256'], f'Packet source input L{i}')
        greek = apply_repairs(original,repairs,p)
        if i==15383:
            require(greek==original and 'δεδήλωται' in greek, 'Retained reading')
        if v['corrected_sentence']:
            old,new = v['current_sentence'],v['corrected_sentence']
            require(old and new and text.count(old)==1, f'English sentence L{i}')
            text = text.replace(old,new,1)
        if i in expected:
            require([digest(greek),digest(text)]==expected[i], f'Corrected Greek and English hashes L{i}')
        elif v.get('corrected_translation_sha256'):
            expect = v['corrected_translation_sha256']
            require(expect in p3 and digest(text)==expect, f'Corrected English hash L{i}')
        else:
            require(v['import_ready']=='true' and digest(greek)==p['translation_input_sha256']
                    and digest(text)==p['output_sha256'], f'Approved original output L{i}')
        before,after = {'modern_english':row['modern_english']},{'modern_english':text}
        if repairs:
            before['latin_text'],after['latin_text'] = original,greek
        evidence = dict(route=route,source_repairs=repairs,edition_url=p['edition_url'],verdict=v,
                        translation_input_sha256=digest(greek),output_sha256=digest(text))
        entries.append(dict(table='letters',id=i,ref_id=p['ref_id'],before=before,after=after,old_value_sha256=guards,evidence=evidence))
    queues = {k:dict(before=q['after'],after=q['after'],removed=[],added=[]) for k,q in previous['queues'].items()}
    require(all(sha((ROOT/k).read_bytes())==q['before'] for k,q in queues.items()),'Queue drift')
    write_rows(db,entries,'after')
    header = dict(base=BASE,audit=AUDIT,before=previous['after'],after=fingerprint(db),queues=queues,inputs=hashes,
                  extra_baseline_paths=previous['extra_baseline_paths'],excluded=sorted(holds),holds=holds,
                  retained_hashes={k:v['current'] for k,v in holds.items()},withdrawn=withdrawn)
    raw = b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(len(entries),'letters;',sum(len(e['evidence']['source_repairs']) for e in entries),'Greek fixes; holds',list(holds),sha(raw))


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    prepare(parser.parse_args().folder.resolve())
