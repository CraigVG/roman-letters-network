"""Reconcile the five audited packets against the immutable wave 28 database."""
import argparse
from collections import Counter, defaultdict
from contextlib import closing
import csv
import gzip
import io
import json
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'import_wave28'))
from apply_wave28 import digest, fingerprint, require, sha

BASE = '99750c0bd254c3a74a92ea771611c004b36764af'
PACKETS = {
    'census6/verify_atticus_winstedt':'416c700d651a4de9ee29afcadcfdcb1bee7558dd',
    'census6/verify_atticus_workflow':'9a7d38b3a56bdc881b5e16f539bdcffc3af17e65',
    'census6/verify_venantius_sidonius':'416c700d651a4de9ee29afcadcfdcb1bee7558dd',
    'census6/verify_procopius_chrysostom':'164dbd3122a1ee6e19f2f9eb042aa5e9d81771dc',
    'prevalence3/verify':'81225e4fd0a724de1d2bcf557b51a6fd19776733',
}


def replay_edits(op):
    if not op.get('edits'):
        return
    work=dict(op['before'])
    spans=defaultdict(list)
    for edit in op['edits']:
        f,old,new=edit['field'],edit['old'],edit['new']
        original=op['before'][f]
        require(old and original.count(old)==1 and work[f].count(old)==1, f"Ambiguous edit L{op['id']}")
        start=original.index(old)
        end=start+len(old)
        require(all(end<=a or b<=start for a,b in spans[f]), 'Overlapping edits inside one packet')
        spans[f].append((start,end))
        for key,value in [('live_sha256',original),('before_sha256',work[f])]:
            if key in edit:
                require(edit[key]==digest(value),f'Edit guard {key}')
        work[f]=work[f].replace(old,new,1)
        if 'after_sha256' in edit:
            require(digest(work[f])==edit['after_sha256'],'Edit output')
    require(work==op['after'],f"Packet edit replay L{op['id']}")


def prepare(folder,baseline):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    with closing(sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro',uri=True)) as source:
        db=sqlite3.connect(':memory:')
        source.backup(db)
    db.row_factory=sqlite3.Row
    db.execute('pragma foreign_keys=on')
    prior=json.loads(gzip.open(HERE.parent/'import_wave28/changes.jsonl.gz').readline())
    initial=fingerprint(db)
    require(initial==prior['after'],'Expected wave 28 catalogue')
    sequence=dict(db.execute('select name,seq from sqlite_sequence'))
    candidates=defaultdict(list)
    order=[]
    guards={}
    decisions={}
    input_hashes={}
    for name,revision in PACKETS.items():
        def read(filename):
            path=folder/name/filename
            raw=path.read_bytes()
            require(raw==subprocess.check_output(['git','-C',repo,'show',f'{revision}:{path.relative_to(repo)}']),f'Input drift {path}')
            input_hashes[name+'/'+filename]=sha(raw)
            return raw
        read('VERIFY.md')
        verdicts=list(csv.DictReader(io.StringIO(read('verdicts.csv').decode())))
        decisions[name]=dict(Counter(r['verdict'] for r in verdicts))
        p=json.loads(read('payload.json'))
        for g in p['read_guards']:
            t,i,f=g['table'],g['id'],g['field']
            current=db.execute(f'select {f} from {t} where id=?',(i,)).fetchone()
            require(current and current[0]==g['value'] and digest(current[0])==g['sha256'],f'Drift {name} {t}/{i}/{f}')
            guards[t,i,f]=g
        for op in p['operations']:
            t,i=op['table'],op['id']
            row=db.execute(f'select * from {t} where id=?',(i,)).fetchone()
            if op['before'] is None:
                require(row is None and op['after']['id']==i, f'Occupied ID {t}/{i}')
            else:
                require(row and all(row[f]==v for f,v in op['before'].items()),f'Field drift {name} {t}/{i}')
            for side,hashkey in [('before','old_sha256'),('after','new_sha256')]:
                if op[side] is not None:
                    require({f:digest(v) for f,v in op[side].items()}==op[hashkey],f'Field SHA {name} {t}/{i}')
            replay_edits(op)
            if (t,i) not in candidates:
                order.append((t,i))
            candidates[t,i].append((name,op))

    ops=[];overlaps=[];holds=[]
    for t,i in order:
        pairs=candidates[t,i]
        original=pairs[0][1]
        if original['before'] is None:
            require(len(pairs)==1,'Duplicate insert')
            ops.append(original|{'packets':[pairs[0][0]]})
            continue
        before={};after={};blocked=set()
        for name,op in pairs:
            for f,v in op['after'].items():
                if f in before:
                    require(before[f]==op['before'][f],f'Different input L{i}')
                    same=after[f]==v
                    evidence=dict(id=i,field=f,packets=[p for p,_ in pairs],outputs=[digest(after[f]),digest(v)])
                    if same:
                        overlaps.append(evidence)
                    else:
                        # The six non-identical pairs all replace the same source spans.
                        # Verify the conflict on the original text before holding the field.
                        current=after[f]
                        relevant=[e for e in op['edits'] if e['field']==f]
                        require(relevant and any(current.count(e['old'])!=1 for e in relevant),'Disjoint edits require sequential merge')
                        blocked.add(f);holds.append(evidence)
                    continue
                before[f]=op['before'][f];after[f]=v
        for f in blocked:
            del before[f],after[f]
        if i==17065 and t=='letters':
            row=db.execute('select recipient_id,addressed_to from letters where id=17065').fetchone()
            name='Nilus (correspondent of Isidore of Pelusium)'
            matches=db.execute('select id from authors where name=?',(name,)).fetchall()
            require(len(matches)==1 and matches[0][0]==3680 and tuple(row)==(3824,None) and after['modern_english'].startswith('To Nilus.'),'Isidore recipient guard')
            require(db.execute("select count(*) from letters where collection='isidore_pelusium' and recipient_id=3680").fetchone()[0]==21,'Existing correspondent')
            guards['authors',3680,'name']=dict(table='authors',id=3680,field='name',value=name,sha256=digest(name))
            before['recipient_id']=3824;after['recipient_id']=3680
        if after:
            ops.append(dict(table=t,id=i,before=before,after=after,old_sha256={f:digest(v) for f,v in before.items()},
                            new_sha256={f:digest(v) for f,v in after.items()},packets=[n for n,_ in pairs]))
    require({x['id'] for x in holds}=={11999,12115,9496,9504,14641,14670},'Conflict inventory')
    require({x['id'] for x in overlaps}=={11948,12207,4627,4697},'Identical overlap inventory')
    writes=set()
    with db:
        for op in ops:
            t,i=op['table'],op['id']
            new=op['after'];fields=','.join(new)
            writes.update((t,i,f) for f in new)
            if op['before'] is None:
                for key in op['absent']:
                    where=' and '.join(f'{k}=?' for k in key)
                    require(not db.execute(f'select 1 from {t} where {where}',tuple(key.values())).fetchone(),f'Occupied insert key {key}')
                db.execute(f"insert into {t} ({fields}) values ({','.join('?' for _ in new)})",tuple(new.values()))
            else:
                db.execute(f"update {t} set {','.join(f+'=?' for f in new)} where id=?",(*new.values(),i))
    require(db.execute('pragma integrity_check').fetchone()[0]=='ok' and not db.execute('pragma foreign_key_check').fetchone(),'Integrity')
    require('fultum' in db.execute('select latin_text from letters where id=12136').fetchone()[0].lower(),'Att. 13.40')
    header=dict(base=BASE,before=initial,after=fingerprint(db),sequence=sequence,inputs=input_hashes,packets=PACKETS,decisions=decisions,
                overlaps=overlaps,holds=holds,read_guards=[g for k,g in guards.items() if k not in writes],baseline_read_guards=len(guards))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*ops])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0));(HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(len(ops),'rows,',len(holds),'conflicts,',len(overlaps),'duplicates,',sha(raw))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gross_sweep',type=Path)
    parser.add_argument('baseline',type=Path)
    args=parser.parse_args()
    prepare(args.gross_sweep.resolve(),args.baseline)
