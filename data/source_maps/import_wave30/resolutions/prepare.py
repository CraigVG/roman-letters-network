"""Re-guard the six wave 29 English resolutions against the initial wave 30 catalogue."""
import argparse
import gzip
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
from collections import Counter

HERE=Path(__file__).resolve().parent
MAPS=HERE.parents[1]
sys.path.insert(0,str(MAPS/'import_wave28'))
from apply_wave28 import digest, fingerprint, require, sha
sys.path.insert(0,str(MAPS/'import_wave29'))
from prepare import replay_edits

BASE='7dca8d44ba58faa51443c5dcdb01da4cfa0d3fd9'
PIN='dd6d1beb4837260717ef78f62bd1849baa256686'


def prepare(folder,baseline):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    hashes={}
    def read(name):
        path=folder/name; data=path.read_bytes()
        require(data==subprocess.check_output(['git','-C',repo,'show',f'{PIN}:{path.relative_to(repo)}']),f'Input drift {name}')
        hashes[name]=sha(data)
        return data
    read('RESOLUTION.md')
    packet=json.loads(read('payload.json'))
    held=json.loads(gzip.open(MAPS/'import_wave29/changes.jsonl.gz').readline())['holds']
    ids={h['id'] for h in held}
    ops=packet['operations']
    require(ids=={9496,9504,11999,12115,14641,14670}=={o['id'] for o in ops} and len(ops)==6,'Resolved scope')
    require(packet['revision']=='70234cadd49d382db2b6456d7ef17d1187223d93','Resolution baseline')
    prior=json.loads(gzip.open(HERE.parent/'changes.jsonl.gz').readline())
    with sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro',uri=True) as source:
        db=sqlite3.connect(':memory:')
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected initial wave 30 catalogue')
    guards=packet['read_guards']
    require(Counter((g['id'],g['field']) for g in guards)==Counter((i,f) for i in ids for f in ('ref_id','modern_english','latin_text')),'Guard scope')
    for g in guards:
        require(g['table']=='letters','Unexpected guard table')
        value=db.execute(f"select {g['field']} from letters where id=?",(g['id'],)).fetchone()[0]
        require(value==g['value'] and digest(value)==g['sha256'],f"Guard drift L{g['id']}/{g['field']}")
    for o in ops:
        i=o['id'];f='modern_english'
        require(o['table']=='letters' and set(o['before'])==set(o['after'])=={f},'English only')
        require(o['before'][f]==db.execute('select modern_english from letters where id=?',(i,)).fetchone()[0],f'Old value L{i}')
        for side,key in [('before','old_sha256'),('after','new_sha256')]:
            require(o[key]=={f:digest(o[side][f])},f'Field hash L{i}')
        require(len(o['edits'])==1, f'Edit scope L{i}')
        replay_edits(o)
        db.execute('update letters set modern_english=? where id=?',(o['after'][f],i))
    header=dict(base=BASE,audit=PIN,inputs=hashes,before=prior['after'],after=fingerprint(db),sequence=prior['sequence'],
                read_guards=[g for g in guards if g['field']!='modern_english'],read_guard_count=len(guards),
                audit_ids=sorted(set(prior['audit_ids'])|ids))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*ops])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0));(HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print('Six resolutions and 18 guards verified',sha(raw))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder',type=Path);p.add_argument('baseline',type=Path)
    args=p.parse_args();prepare(args.folder.resolve(),args.baseline)
