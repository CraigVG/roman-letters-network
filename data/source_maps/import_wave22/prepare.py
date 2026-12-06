"""Create the guarded Theodore journal from the reviewed census and wave 21 catalogue."""
import argparse
from collections import Counter, defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

BASE = '3ec488ab65df8abccd44cce4eae86bc5721ca6ba'
AUDIT = 'e3f26f400db0638fa49e1fd8444425f3cdb99686'


def prepare(folder):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    inputs={}
    for name in ('fixes/modernizations.jsonl','verdicts.csv','structural.csv','REVIEW.md'):
        path=folder/name
        inputs[name]=path.read_bytes()
        require(inputs[name]==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),f'Input drift {name}')
    def csv_rows(name):
        return list(csv.DictReader(io.StringIO(inputs[name].decode())))
    structural={int(r['id']):int(r['embedded_letter']) for r in csv_rows('structural.csv')}
    require(structural=={14552:496,14576:521},'Structural exclusions')
    verdicts=csv_rows('verdicts.csv')
    require(Counter(v['verdict'] for v in verdicts)=={'pass':82,'fix':5,'reject':6},'Review scope')
    accepted=[v for v in verdicts if v['verdict'] in ('pass','fix') and int(v['id']) not in structural]
    fixes=list(map(json.loads,inputs['fixes/modernizations.jsonl'].splitlines()))
    require(len(fixes)==len(accepted)==85,'Edit count')
    groups=defaultdict(list)
    for p,v in zip(fixes,accepted):
        i=p['id']
        require(i==int(v['id']) and i not in structural and p['ref_id']==v['ref_id'] and
                p['field']==v['field']=='modern_english' and p['source_field_used']=='latin_text' and
                p['old']==v['old'] and p['new']==v['reviewed_new'] and p['live_sha256']==v['live_sha256'],
                f'Verdict mismatch L{i}')
        groups[i].append((p,v))
    require(len(groups)==72 and 14341 in groups and 14549 not in groups,'Letter scope')
    prior=json.loads(gzip.decompress((HERE.parent/'import_wave21/changes.jsonl.gz').read_bytes()).splitlines()[0])
    db=sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 21 catalogue')
    browse={r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries,holds=[],{}
    for i,proposals in sorted(groups.items()):
        row=db.execute('select * from letters where id=?',(i,)).fetchone()
        require(row and row['collection']=='theodore_studite' and all(p['ref_id']==row['ref_id'] for p,v in proposals),f'Identity L{i}')
        g={k:digest(row[k]) for k in ('latin_text','modern_english','english_text')}
        if any(p['live_sha256']!=g['modern_english'] or p['source_sha256']!=g['latin_text'] for p,v in proposals):
            holds[i]=dict(current=g,expected=[(p['live_sha256'],p['source_sha256']) for p,v in proposals])
            continue
        text=row['modern_english']
        spans=[];audit=[]
        for p,v in proposals:
            old=p['old']
            require(old and text.count(old)==1 and row['modern_english'].count(old)==1 and digest(text)==p['before_sha256'],f'Before guard L{i}')
            start=row['modern_english'].index(old)
            end=start+len(old)
            require(all(end<=lo or hi<=start for lo,hi in spans),f'Overlapping changes L{i}')
            spans.append((start,end))
            text=text.replace(old,p['new'],1)
            require(digest(text)==p['after_sha256'],f'After guard L{i}')
            audit.append(dict(slice=v['slice'],finding=v['finding'],verdict=v['verdict'],old=old,new=p['new'],
                              before_sha256=p['before_sha256'],after_sha256=p['after_sha256']))
        b=browse[i]
        require(b['c']==row['collection'] and b['n']==row['letter_number'],f'Browse identity L{i}')
        entries.append(dict(table='letters',id=i,ref_id=row['ref_id'],before={'modern_english':row['modern_english']},
                            after={'modern_english':text},old_value_sha256=g,evidence=dict(
                            route=f"/letters/{b['c']}/{b.get('k') or b['n']}/",edits=audit,output_sha256=digest(text))))
    queues={p:dict(before=g,after=g,removed=[],added=[]) for p,g in prior['queues'].items()}
    require(all(sha((ROOT/p).read_bytes())==q['after'] for p,q in queues.items()),'Queue drift')
    excluded=sorted({*structural,14549,*holds})
    retained={}
    for i in excluded:
        row=db.execute('select * from letters where id=?',(i,)).fetchone()
        retained[i]={k:digest(row[k]) for k in ('latin_text','modern_english','english_text')}
    basil,=[v for v in verdicts if int(v['id'])==14549 and v['verdict']=='reject']
    text=db.execute('select modern_english from letters where id=14549').fetchone()[0]
    require(basil['old'] in text and basil['new'] not in text,'Ep. 492 baseline')
    write_rows(db,entries,'after')
    header=dict(before=prior['after'],after=fingerprint(db),queues=queues,base=BASE,audit=AUDIT,holds=holds,
                excluded=excluded,retained_hashes=retained,structural=structural,basil_492=basil,
                extra_baseline_paths=['site/out/letters/cassiodorus/11000/index.html'],inputs={n:sha(v) for n,v in inputs.items()})
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters; {sum(len(e["evidence"]["edits"]) for e in entries)} edits; holds {holds}; journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    prepare(parser.parse_args().folder.resolve())
