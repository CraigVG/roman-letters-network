"""Prepare the Innocent split and the reconciled Libanius letter against wave 26."""
import argparse
import csv
import gzip
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

from apply_wave27 import HERE, ROOT, digest, fingerprint, require, sha, write_rows

INN = '7dc0503cd04c6923bfc5ab49bdb1c479ec9bae9a'
LIB = 'd62b1512890c2e26152e48c906b3c9ce034eac81'
BASE = '0cc416cf95a01c38b467add8a792c7578c9b4ad6'


def prepare(root, created_at, base_root):
    repo = Path(subprocess.check_output(['git','-C',root,'rev-parse','--show-toplevel'],text=True).strip())
    inputs = {}
    def read(name,pin):
        path=root/name
        data=path.read_bytes()
        require(data==subprocess.check_output(['git','-C',repo,'show',f'{pin}:{path.relative_to(repo)}']),f'Input drift {name}')
        inputs[name]=sha(data)
        return data.decode()
    def rows(name,pin):
        return list(map(json.loads,read(name,pin).splitlines()))
    inn='verify_small2/innocent_6395/'
    lib='retranslate_libanius/'
    ops=rows(inn+'payloads.jsonl',INN)
    require('all 4 operations pass' in read(inn+'review_neon.md',INN),'Innocent verdict')
    require([p.get('id') for p in ops]==[6394,6395,None,15156], 'Four operation scope')
    prior,*_=map(json.loads,gzip.open(HERE.parent/'import_wave26/changes.jsonl.gz'))
    with sqlite3.connect((base_root/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as live:
        db=sqlite3.connect(':memory:')
        live.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 26 database')
    seq=db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
    require(seq==db.execute('select max(id) from letters').fetchone()[0],'Letter sequence')
    def letter(i):
        return dict(db.execute('select * from letters where id=?',(i,)).fetchone())
    entries=[];guards={}
    for op in ops:
        after=op['new'].copy()
        require({k:digest(v) for k,v in after.items() if isinstance(v,str)}==op['output_sha256'],'Innocent output hashes')
        if op['op']=='insert':
            absent=op['guards']
            require(after['ref_id']==absent['absent_ref_id']=='innocent_i.ep.pl20.29'
                    and [after['collection'],after['letter_number']]==absent['absent_route']==['innocent_i',35],'Insert identity')
            require(not db.execute('select 1 from letters where ref_id=? or (collection=? and (letter_number=? or route_slug=?))',
                    (after['ref_id'],after['collection'],35,'35')).fetchone(),'Insert collision')
            for k,v in absent['authors'].items():
                require(db.execute('select name from authors where id=?',(int(k),)).fetchone()[0]==v,'Author identity')
            cols={r[1] for r in db.execute('pragma table_info(letters)')}
            require(set(after)==cols-{'id','created_at'},'Complete insert')
            if created_at:
                after['created_at']=created_at
            db.execute('savepoint defaults')
            i=db.execute(f"insert into letters ({','.join(after)}) values ({','.join('?' for _ in after)})",tuple(after.values())).lastrowid
            after=letter(i)
            db.execute('rollback to defaults');db.execute('release defaults')
            require(i==seq+1,'New ID')
            before=None
        else:
            require(op['op']=='update','Operation')
            i=op['id'];row=letter(i);before=op['old']
            require(op['ref_id']==row['ref_id'] and set(before)==set(after) and all(row[k]==v for k,v in before.items()),f'Old values L{i}')
            require(all(digest(row[k])==v for k,v in op['guards'].items()),f'Field guard L{i}')
            guards[i]=op['guards']|{k:digest(v) for k,v in before.items()}
        entries.append(dict(table='letters',id=i,before=before,after=after))
    i=15503
    p,=[r for r in rows(lib+'translations_part2.jsonl',LIB) if r['id']==i]
    repair,=[r for r in rows(lib+'source_repairs_part2.jsonl',LIB) if r['id']==i]
    v,=[r for r in csv.DictReader(io.StringIO(read(lib+'review_neon/verdicts_p12.csv',LIB))) if int(r['id'])==i]
    require(v['verdict']=='pass' and v['repairs_passed']=='1','Libanius audit')
    row=letter(i);hold=prior['holds'][str(i)]
    guards[i]={k:digest(row[k]) for k in p['guards']}
    require(row['ref_id']==repair['ref_id']==p['ref_id']==v['ref_id'] and hold['current']==guards[i]
            and p['guards']==hold['expected'] and hold['source_repairs']==[repair], 'Wave 26 hold guard')
    _,*wave25=map(json.loads,gzip.open(HERE.parent/'import_wave25/changes.jsonl.gz'))
    prior_english,=[e for e in wave25 if e['id']==i]
    old=prior_english['evidence']['edits']
    require(len(old)==2 and row['modern_english']==prior_english['after']['modern_english'] and
            all(x['new'] in row['modern_english'] for x in old),'Wave 25 Diphilus evidence')
    quoted=['Diphilus has called at your house many times and has never once managed to see you.',
            'Be assured that whatever you do for him will delight Palestine, where he teaches, and the people you govern, among whom he was born. Ask them their greatest source of pride, and they will tell you, “Danaus and Diphilus.”']
    require(all(p['translation'].count(x)==1 for x in quoted),'Reviewed Diphilus passages')
    require(digest(p['translation'])==p['output_sha256']==p['passes']['final_sha256'],'Libanius English output')
    require(digest(row['latin_text'])==p['source_sha256']==repair['live_sha256'] and row['latin_text'].count(repair['old'])==1,'Libanius Greek guard')
    greek=row['latin_text'].replace(repair['old'],repair['new'],1)
    require(digest(greek)==p['translation_input_sha256'],'Libanius Greek output')
    entries.append(dict(table='letters',id=i,before={k:row[k] for k in ['latin_text','modern_english']},
                        after={'latin_text':greek,'modern_english':p['translation']},source_repair=repair))
    cid,count=db.execute("select id,letter_count from collections where slug='innocent_i'").fetchone()
    require(count==34==db.execute("select count(*) from letters where collection='innocent_i'").fetchone()[0],'Collection count')
    entries.append(dict(table='collections',id=cid,before={'letter_count':count},after={'letter_count':count+1}))
    write_rows(db,entries,'after')
    queues=prior['queues']
    require(all(sha((base_root/k).read_bytes())==v['after'] for k,v in queues.items()),'Queue drift')
    new=letter(seq+1)
    header=dict(base=BASE,before=prior['after'],after=fingerprint(db),sequence_before=seq,insert_id=seq+1,created_at=new['created_at'],
                guards=guards,insert_guards=absent,queues=queues,extra_baseline_paths=prior['extra_baseline_paths']+['site/out/letters/innocent_i/35/index.html',
                    'site/out/correspondence/aurelius-and-carthage-council-bishops/innocent-i/index.html'],
                inputs=inputs,innocent_audit=INN,libanius_audit=LIB,libanius_comparison=[dict(wave25=x['new'],wave27=y) for x,y in zip(old,quoted)])
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0));(HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print('New letter',seq+1,new['created_at'],'journal',sha(raw))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('census',type=Path)
    parser.add_argument('--created-at',help='Reuse the recorded SQLite insertion timestamp for deterministic replay')
    parser.add_argument('--base-root',type=Path,default=ROOT)
    args=parser.parse_args()
    prepare(args.census.resolve(),args.created_at,args.base_root.resolve())
