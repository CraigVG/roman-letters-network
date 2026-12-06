"""Prepare the wave 30 journal from the reviewed Hormisdas sentence corrections."""
import argparse
from collections import Counter,defaultdict
import csv
import gzip
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'import_wave28'))
from apply_wave28 import digest,fingerprint,require,sha

BASE='70234cadd49d382db2b6456d7ef17d1187223d93'
AUDIT='29a0a9d833780261b7c21926eb7e46d7ad941be7'


def prepare(folder,baseline):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    inputs={}
    def read(name):
        path=folder/name
        data=path.read_bytes()
        require(data==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),f'Input drift {name}')
        inputs[name]=sha(data)
        return data
    read('VERIFY.md');read('split_plan.md')
    verdicts=list(csv.DictReader(io.StringIO(read('verdicts.csv').decode())))
    packet=json.loads(read('payload.json'))
    require(Counter(v['verdict'] for v in verdicts)=={'pass':76,'fix':19,'split':10},'Audit scope')
    operations=packet['operations']
    require(len(operations)==len({o['id'] for o in operations})==57 and sum(len(o['edits']) for o in operations)==116,'Packet scope')
    def edit_key(i,f,e):
        return (int(i),f,e['field'],e['old'],e['new'])
    registered=Counter(edit_key(v['id'],v['finding'],e) for v in verdicts for e in json.loads(v['exact_edits']))
    require(registered==Counter(edit_key(o['id'],e['finding'],e) for o in operations for e in o['edits']),'Audit coverage')
    prior=json.loads(gzip.open(HERE.parent/'import_wave29/changes.jsonl.gz').readline())
    db=sqlite3.connect(':memory:')
    with sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro',uri=True) as src:
        src.backup(db)
    db.row_factory=sqlite3.Row
    before=fingerprint(db)
    require(before==prior['after'],'Expected wave 29 catalogue')
    sequence=dict(db.execute('select name,seq from sqlite_sequence'))
    rows={r['id']:r for r in db.execute("select * from letters where collection='hormisdas'")}
    drift=defaultdict(list)
    for g in packet['read_guards']:
        i,f=g['id'],g['field']
        require(g['table']=='letters' and i in rows and digest(g['value'])==g['sha256'],'Invalid read guard')
        if rows[i][f]!=g['value']:
            drift[i].append(f)
    ops=[]
    for o in operations:
        i=o['id']
        require(o['table']=='letters' and i in rows and set(o['before'])==set(o['after'])<= {'latin_text','modern_english'},f'Scope L{i}')
        for side,key in [('before','old_sha256'),('after','new_sha256')]:
            require({f:digest(v) for f,v in o[side].items()}==o[key],f'SHA L{i} {side}')
        work=dict(o['before'])
        for e in o['edits']:
            f,old,new=e['field'],e['old'],e['new']
            require(old and new!=old and work[f].count(old)==1,f'Sequential edit L{i} {e["finding"]}')
            work[f]=work[f].replace(old,new,1)
        require(work==o['after'],f'Full output L{i}')
        for f,val in o['before'].items():
            if rows[i][f]!=val:
                drift[i].append(f)
        if i!=6235 and i not in drift:
            ops.append(o)
    writes={(o['id'],f) for o in ops for f in o['after']}
    guards=[g for g in packet['read_guards'] if g['id'] not in drift and (g['id'],g['field']) not in writes]
    require(6192 not in {o['id'] for o in operations} and 6235 in {o['id'] for o in operations},'Retained rows')
    already=defaultdict(list)
    for v in verdicts:
        if v['english_disposition']=='already corrected':
            i=int(v['id'])
            require(not json.loads(v['exact_edits']) and
                    (i in drift or digest(rows[i]['modern_english'])==v['current_english_sha256']),f'Existing reading L{i}')
            already[i].append(v['finding'])
    with db:
        for o in ops:
            fields=o['after']
            db.execute(f"update letters set {','.join(f+'=?' for f in fields)} where id=?",(*fields.values(),o['id']))
    header=dict(base=BASE,audit=AUDIT,packet_revision=packet['revision'],inputs=inputs,before=before,after=fingerprint(db),
                sequence=sequence,read_guards=guards,read_guard_count=len(packet['read_guards']),
                excluded=[6235],drift={i:sorted(set(v)) for i,v in drift.items()},already_corrected=already,
                split_deferred=sorted(int(v['id']) for v in verdicts if v['verdict']=='split'),
                audit_ids=sorted({int(v['id']) for v in verdicts}))
    raw=b''.join((json.dumps(e,ensure_ascii=False,separators=(',',':'))+'\n').encode() for e in [header,*ops])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0));(HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(len(ops),'letters,',sum(len(o['edits']) for o in ops),'edits; guard holds',dict(drift),sha(raw))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('baseline',type=Path)
    args=p.parse_args();prepare(args.folder.resolve(),args.baseline)
