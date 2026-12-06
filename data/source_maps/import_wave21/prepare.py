"""Build a guarded all-or-nothing journal against the deployed wave 20 catalogue."""
import argparse
import csv
import gzip
import io
import json
import sqlite3
import subprocess
from collections import defaultdict
from pathlib import Path

from apply_wave21 import HERE, ROOT, digest, fingerprint, require, sha, write_rows

AUDIT = 'ab84e743338201ed9661f019c8fc6e038fc3ef21'
TITLE = 'Variae XI, Preface'
OLD = 'While the people, as if unable to bear the pain, cry out, “The Jerusalem above is free,” he maintains'
NEW = 'And amid all this, as if unable to bear the pain of it while the people cry out, “The Jerusalem above is free,” he maintains'
FIXED_SHA = '12b93ebfcfb25fa0a0c1b2637767f4a6119c8a448e4bd8fb3ce63c2bb110953c'
SCOPE = {13488:{'english_text'},2973:{'recipient_id','addressed_to'},2938:{'latin_text','modern_english'},
         17123:{'latin_text','modern_english'},251:{'modern_english'}}


def prepare(folder):
    repo = Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    inputs = {}
    for name in ['payloads.jsonl','review_neon/verdicts.csv','review_neon/REVIEW.md']:
        path = folder/name
        inputs[name] = path.read_bytes()
        require(inputs[name]==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),f'Input drift {name}')
    prior=json.loads(gzip.decompress((HERE.parent/'import_wave20/changes.jsonl.gz').read_bytes()).splitlines()[0])
    db=sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 20')
    def letter(i):
        return dict(db.execute('select * from letters where id=?',(i,)).fetchone())
    edits=list(map(json.loads,inputs['payloads.jsonl'].splitlines()))
    verdicts=list(csv.DictReader(io.StringIO(inputs['review_neon/verdicts.csv'].decode())))
    require(len(edits)==len(verdicts)==8,'Audit size')
    groups,guards=defaultdict(dict),defaultdict(dict)
    for n,(e,v) in enumerate(zip(edits,verdicts),1):
        i=e['id'];k=e['field'];row=letter(i)
        require(v['edit_index']==str(n) and int(v['id'])==i and v['field']==k and v['atomic_group']==str(i) and
                row['ref_id']==e['ref_id']==v['ref_id'] and v['verdict']==('fix' if i==251 else 'pass') and
                e['snapshot']=='8e7158d91c607e91f2e003c52ac08c804694975c','Audit identity')
        require(k not in groups[i] and row[k]==e['old'] and digest(row[k])==e['old_sha256'] and
                digest(e['new'])==e['new_sha256'] and all(digest(row[f])==g for f,g in e['guards'].items()),f'Guard L{i}/{k}')
        groups[i][k]=e['new']
        guards[i].update(e['guards'])
        if i==251:
            require(e['new'].count(OLD)==1,'Jerome anchor')
            groups[i][k]=e['new'].replace(OLD,NEW,1)
            require(digest(groups[i][k])==v['corrected_new_sha256']==FIXED_SHA,'Jerome corrected hash')
    require({i:set(g) for i,g in groups.items()}==SCOPE,'Group scope')

    template,original,ambrosius=map(letter,(2539,2938,2942))
    seq=db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
    require(seq==db.execute('select max(id) from letters').fetchone()[0],'ID sequence')
    require(not db.execute("select 1 from letters where ref_id='cassiodorus.11.praef' or (collection='cassiodorus' and (letter_number=11000 or route_slug='11000'))").fetchone(),'Preface route already exists')
    require(template['ref_id']=='cassiodorus.praef' and template['recipient_id'] is None and template['addressed_to'] is None
            and ambrosius['recipient_id']==691 and ambrosius['ref_id']=='cassiodorus.11.4','Reference metadata')
    for field in ('latin_text','modern_english'):
        require(db.execute(f'select count(*) from letters where {field}=?',(original[field],)).fetchone()[0]==1,
                f'Expected unique preface {field}')
    preface=dict(template)
    for k in ('latin_text','modern_english','source_url','topics','year_min','year_max','translation_source'):
        preface[k]=original[k]
    preface.update(id=seq+1,book=11,letter_number=11000,ref_id='cassiodorus.11.praef',
                   subject_summary=TITLE,quick_summary=TITLE,created_at='2026-12-06 00:00:00')
    entries=[dict(table='letters',id=preface['id'],before=None,after=preface)]
    # All four coordinates of the XI.5 route already agree with XI.4.
    for k in ('dest_lat','dest_lon','distance_km','dest_confidence','origin_lat','origin_lon'):
        require(original[k]==ambrosius[k],f'XI.4 route mismatch {k}')
    groups[2938].update(recipient_id=691,subject_summary='Book 11, Letter V: AMBROSIO V. I. AGENTI VICES SENATOR PPO',
                        quick_summary='Cassiodorus instructs his deputy Ambrosius to secure grain for Rome and ensure honest bread weights.',
                        topics='imperial_politics,property_economics')
    wrong=letter(2973)
    require((wrong['dest_lat'],wrong['dest_lon'],wrong['distance_km'])==(41.0082,28.9784,1419.1),'XI.36 endpoint drift')
    groups[2973].update(dest_lat=None,dest_lon=None,distance_km=None)
    for i,after in groups.items():
        row=letter(i)
        before={k:row[k] for k in after}
        guards[i].update({k:digest(x) for k,x in before.items()})
        entries.append(dict(table='letters',id=i,before=before,after=after))
    cid,count=db.execute("select id,letter_count from collections where slug='cassiodorus'").fetchone()
    require(count==db.execute("select count(*) from letters where collection='cassiodorus'").fetchone()[0],'Collection count')
    entries.append(dict(table='collections',id=cid,before={'letter_count':count},after={'letter_count':count+1}))
    write_rows(db,entries,'after')
    queues={p:q['after'] for p,q in prior['queues'].items()}
    require(all(sha((ROOT/p).read_bytes())==g for p,g in queues.items()),'Queue drift')
    header=dict(before=prior['after'],after=fingerprint(db),sequence_before=seq,guards=guards,queues=queues,
                audit=AUDIT,inputs={n:sha(raw) for n,raw in inputs.items()},preface_id=preface['id'])
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    (HERE/'english_witnesses.json').write_text(json.dumps({'13488':{'kind':'shuckburgh','sha256':digest(groups[13488]['english_text'])}},indent=2)+'\n')
    print(f'Preface L{seq+1}; five groups; journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    prepare(parser.parse_args().folder.resolve())
