"""Compare the original approved edits to the verifier rerun and write a wave 17 journal."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import json
from pathlib import Path
import sqlite3
import sys

from rerun_review import BASE, PIN, pinned

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows


def records(raw):
    return list(map(json.loads,raw.splitlines()))


def verdicts(raw):
    return {(r['slice'],r['finding']):r for r in csv.DictReader(raw.decode().splitlines(keepends=True))}


def prepare(discovery, replay):
    prior,_ = journal(HERE.parent/'import_wave16')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 16')
    browse = {r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    files=['REVIEW.md','verdicts.csv','fixes/modernizations.jsonl','fixes/translations.jsonl']
    original = {f:pinned(discovery,Path('verify_s3_s5')/f) for f in files}
    current = {f:(replay/f).read_bytes() for f in files}
    decisions, checked = verdicts(original['verdicts.csv']), verdicts(current['verdicts.csv'])
    require(len(decisions)==194 and decisions.keys()==checked.keys(),'Finding coverage')
    by_id=defaultdict(list)
    for key,v in decisions.items():
        if checked[key]['verdict']!='hold':
            require(v==checked[key],f'Review differs at {key}')
        if v['verdict'] in ('pass','fix'):
            by_id[int(v['id'])].append(key)
    require(sum(map(len,by_id.values()))==78 and len(by_id)==64 and 2938 not in by_id,'Original scope')
    entries,holds,seen=[],{},set()
    for filename in files[2:]:
        refreshed={r['id']:r for r in records(current[filename])}
        original_ids=set()
        for p in records(original[filename]):
            i=p['id']
            require(i in by_id and i not in seen,f'Unexpected or duplicate L{i}')
            seen.add(i)
            original_ids.add(i)
            row=db.execute('select * from letters where id=?',(i,)).fetchone()
            require(row and all(p[k]==row[k] for k in ('collection','ref_id','letter_number')),f'Identity L{i}')
            guards={k:digest(row[k]) for k in ('modern_english','english_text','latin_text')}
            drift={k:{'expected':p['guards'][k],'actual':v} for k,v in guards.items() if p['guards'][k]!=v}
            if drift:
                require(i not in refreshed and all(checked[k]['verdict']=='hold' for k in by_id[i]),f'Expected verifier hold L{i}')
                holds[i]=dict(fields=drift,findings=by_id[i])
                continue
            require(i in refreshed and {**p,'snapshot':BASE}==refreshed[i],f'Payload differs from reviewed L{i}')
            require(p['guards']==guards and p['old']==row['modern_english'] and p['target_fields']==['modern_english'] and
                    p['field']=='modern_english' and p['live_sha256']==guards['modern_english'] and
                    p['replaced_field_sha256']=={'modern_english':guards['modern_english']},f'Target guard L{i}')
            require(p['source_sha256']==guards[p['source_field_used']] and
                    p.get('translation_input_sha256',p['source_sha256'])==p['source_sha256'],f'Source guard L{i}')
            text=p['old']
            edits=[dict(old=checked[k]['review_old'],new=checked[k]['accepted_new']) for k in by_id[i]]
            require(len(edits)==len(p['edits']),f'Edit coverage L{i}')
            for edit, supplied in zip(edits,p['edits']):
                require(supplied==dict(id=i,field='modern_english',**edit,live_sha256=guards['modern_english'],
                                       before_sha256=digest(text)),f'Intermediate edit guard L{i}')
                require(text.count(edit['old'])==1,f'Nonunique anchor L{i}')
                text=text.replace(edit['old'],edit['new'],1)
            require(text==p['translation']==p['new']==p.get('modern_english',text) and
                    digest(text)==p['output_sha256'],f'Output drift L{i}')
            b=browse[i]
            require(row['collection']==b['c'] and row['letter_number']==b['n'],f'Browse identity L{i}')
            entries.append(dict(table='letters',id=i,ref_id=row['ref_id'],before={'modern_english':p['old']},
                                after={'modern_english':text},old_value_sha256=guards,evidence=dict(
                                    route=f"/letters/{b['c']}/{b.get('k') or b['n']}/",source_file=filename,
                                    findings=by_id[i],edits=edits,output_sha256=digest(text))))
        require(set(refreshed)==original_ids-set(holds),'Unexpected rerun payload')
    require(seen==set(by_id),'Letter coverage')
    entries.sort(key=lambda e:e['id'])
    queues=prior['queues']
    require(all(sha((ROOT/p).read_bytes())==q['before']==q['after'] and not(q['removed'] or q['added'])
                for p,q in queues.items()),'Queue drift')
    write_rows(db,entries,'after')
    header=dict(before=prior['after'],after=fingerprint(db),audit=PIN,base=BASE,queues=queues,
                excluded=sorted({2938,*holds}),holds=holds,inputs={k:sha(v) for k,v in original.items()},
                rerun={k:sha(v) for k,v in current.items()},verifier_sha256=sha(pinned(discovery,Path('verify_s3_s5/verify.py'))),
                verdicts=dict(Counter(v['verdict'] for v in checked.values())))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} accepted letters, {len(holds)} held; journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('discovery',type=Path)
    parser.add_argument('rerun_dir',type=Path)
    args=parser.parse_args()
    prepare(args.discovery.resolve(),args.rerun_dir.resolve())
