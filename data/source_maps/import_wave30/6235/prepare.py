"""Reproduce the independently audited Thiel 54 update on the wave 30 addendum."""
from pathlib import Path
import gzip,json,sqlite3,subprocess,sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parents[1]/'import_wave28'))
from apply_wave28 import fingerprint,sha,digest,require

def prepare(folder,baseline):
    pin='8993eb07956a09da5e9fbcfbe04d5ce6ad92aff0'
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    def read(name):
        path=folder/name;raw=path.read_bytes()
        require(raw==subprocess.check_output(['git','-C',repo,'show',f'{pin}:{path.relative_to(repo)}']),f'Input drift {name}')
        return raw
    review=read('review_neon.md')
    require(b'| 6235 (Thiel 54, p. 847) | **pass**' in review,'Audit verdict')
    packet=json.loads(read('payload.json'));op,=[o for o in packet['operations'] if o['id']==6235]
    db=sqlite3.connect(':memory:')
    with sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro',uri=True) as src:src.backup(db)
    db.row_factory=sqlite3.Row
    prev=json.loads(gzip.open(HERE.parent/'resolutions/changes.jsonl.gz').readline())
    require(fingerprint(db)==prev['after'],'Expected wave 30 addendum')
    row=db.execute('select * from letters where id=6235').fetchone()
    guards=[g for g in packet['read_guards'] if g['id']==6235]
    require(len(guards)==4 and row['ref_id']=='hormisdas.ep.thiel.54','Identity and guards')
    for g in guards:
        require(g['value']==row[g['field']] and g['sha256']==digest(g['value']),'Old value guard')
    require(set(op['before'])==set(op['after'])=={'latin_text','modern_english'} and len(op['edits'])==2,'Fields')
    for f in op['before']:
        e,=[e for e in op['edits'] if e['field']==f]
        old=row[f];new=op['after'][f]
        require(old==op['before'][f] and digest(old)==op['old_sha256'][f] and digest(new)==op['new_sha256'][f],'Field SHA')
        require(old.count(e['old'])==1 and old.replace(e['old'],e['new'],1)==new,'Edit replay')
    db.execute('update letters set latin_text=?, modern_english=? where id=6235',(op['after']['latin_text'],op['after']['modern_english']))
    h=dict(base='826d8abcd0d0270aea862a77bf2f0d74b9b45e69',audit=pin,before=prev['after'],after=fingerprint(db),
           sequence=prev['sequence'],audit_ids=prev['audit_ids'],read_guards=[g for g in guards if g['field'] not in op['after']],
           input_sha256=sha(read('payload.json')),review_sha256=sha(review))
    raw=b''.join((json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n').encode() for o in (h,op))
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0));(HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(sha(raw))

if __name__=='__main__':prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
