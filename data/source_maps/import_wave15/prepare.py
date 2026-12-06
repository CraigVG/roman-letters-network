"""Prepare only the approved round-four English fields against wave 13."""
import argparse
import csv
import gzip
import json
import re
import sqlite3
import subprocess
from collections import defaultdict
from pathlib import Path

from apply_wave15 import HERE, ROOT, digest, fingerprint, require, sha, write_rows

AUDIT = 'e7e9d6920331d6a978fd82d8c06cdbbb2d423b3d'
READY = {
    ('round4A','modernizations.jsonl'): {162,242,245,280,281,287},
    ('round4A','translations.jsonl'): {2715,13241,13513,14476,15094,15099,15101,15105,15106,15109,15111,15397,15399,15416,15434,15440,16684},
    ('round4B','modernizations.jsonl'): {1130},
    ('round4B','translations.jsonl'): {2598},
}
FIXES = {
    15100: [('I now recognize clearly, that I myself am preventing','I now recognize clearly that I myself am preventing')],
    251: [('Ælid,  Theophilus','Aelia, Theophilus'),('Macedonius. Aristo,','Macedonius, Aristo,')],
}
BASIL_CURRENT = '2ef83bb42a9014d31e3e555208769989f7707d17e8a985138934ce344944a3d4'
BASIL_OLD = '29f973da77415619f018e4c1b6f962e6ccabbb40f76d5d7e888c3f86f01ff3ee'
EXCLUDED = {915,1108,1128,17123}


def read_csv(path):
    with path.open(newline='') as f:
        return list(csv.DictReader(f))


def splice(text, old, new):
    require(old and text.count(old)==1, f'Nonunique anchor {old[:70]!r}')
    return text.replace(old,new,1)


def prepare(sweep):
    repo = Path(subprocess.check_output(['git','-C',sweep,'rev-parse','--show-toplevel'],text=True).strip())
    paths = [sweep/b/'fixes'/f for b,f in READY]
    review = sweep/'round4_codex_review'
    paths.extend([review/'verdicts.csv',review/'REVIEW.md',review/'verify_and_build.py',sweep/'round4A/source_issues.csv'])
    inputs = {}
    for p in paths:
        raw = p.read_bytes()
        require(raw==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{p.relative_to(repo)}']),f'Input drift {p}')
        inputs[str(p.relative_to(sweep))] = sha(raw)
    evidence = defaultdict(list)
    for v in read_csv(review/'verdicts.csv'):
        evidence[v['batch'],v['fix_file'],int(v['id'])].append(v)
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as baseline:
        baseline.backup(db)
    db.row_factory = sqlite3.Row
    prior = json.loads(gzip.decompress((HERE.parent/'import_wave13/changes.jsonl.gz').read_bytes()).splitlines()[0])
    before = fingerprint(db)
    require(before==prior['after'],'Expected wave 13 catalogue')
    queues = {p:dict(before=h,after=h,added=[],removed=[]) for p,h in prior['queues'].items()}
    require(all(sha((ROOT/p).read_bytes())==v['after'] for p,v in queues.items()),'Queue drift')
    wave14 = map(json.loads,gzip.decompress((HERE.parent/'import_wave14/changes.jsonl.gz').read_bytes()).splitlines()[1:])
    basil_round3 = next(e for e in wave14 if e['id']==885)
    browse = {r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries, seen = [], set()
    for (batch,name), ready in READY.items():
        for rec in map(json.loads,(sweep/batch/'fixes'/name).read_text().splitlines()):
            i = rec['id']
            key = (batch,name,i)
            verdicts = evidence[key]
            require(key not in seen and verdicts and [int(v['edit_index']) for v in verdicts]==list(range(1,len(verdicts)+1)),f'Verdict coverage {key}')
            seen.add(key)
            row = db.execute('select * from letters where id=?',(i,)).fetchone()
            require(all(rec[k]==row[k] for k in ('ref_id','collection','letter_number')),f'Identity {key}')
            guards = {f:digest(row[f]) for f in ('latin_text','english_text','modern_english')}
            expected = dict(guards)
            if i==885:
                require(guards['modern_english']==BASIL_CURRENT and basil_round3['after']['modern_english']==row['modern_english'],'Basil wave 14 output')
                expected['modern_english']=BASIL_OLD
            require(rec['guards']==expected and rec['target_fields']==['modern_english'] and
                    rec['replaced_field_sha256']=={'modern_english':expected['modern_english']},f'Input guards {key}')
            source = guards[rec['source_field_used']]
            require(rec['source_sha256']==source and rec.get('translation_input_sha256',source)==source,f'Source {key}')
            require(not rec.get('parallel_sha256') or rec['parallel_sha256']==guards['english_text'],f'Parallel source {key}')
            proposed = rec['translation']
            output = digest(proposed)
            require(rec['output_sha256']==output and rec.get('modern_english',proposed)==proposed and
                    (rec.get('passes') or {}).get('final_sha256',output)==output,f'Output guard {key}')
            all_ready = all(v['import_ready']=='true' and v['verdict']=='pass' for v in verdicts)
            require(all_ready==(i in ready),f'Audit/import scope disagreement {key}')
            text = row['modern_english']
            for v in verdicts:
                require(v['ref_id']==row['ref_id'] and v['target_field']=='modern_english' and
                        v['output_sha256']==output and v['live_modern_sha256']==guards['modern_english'] and
                        v['exact_reconstruction']=='true' and v['source_quote_verified']=='true' and
                        v['guards_verified']==('false' if i==885 else 'true'), f'Unverified edit {key}')
                text = splice(text,v['old'],v['new'])
            require(text==proposed,f'Undeclared edit {key}')
            if not all_ready and i not in {*FIXES,885}:
                continue
            require(all_ready or (batch=='round4A' and {v['verdict'] for v in verdicts}==
                    ({'hold'} if i==885 else {'pass','fix'})),f'Unexpected exception {key}')
            for old,new in FIXES.get(i,[]):
                text = splice(text,old,new)
            preserved = []
            if i==885:
                sentences = re.split(r'(?<=[.!?])\s+',row['modern_english'])
                for s in basil_round3['evidence']['substitutions']:
                    hits = [sentence for sentence in sentences if s['new'] in sentence]
                    require(len(hits)==1 and hits[0] in text,'Round-three sentence drift')
                    preserved.append(hits[0])
            b = browse[i]
            require(b['c']==row['collection'] and b['n']==row['letter_number'], f'Browse identity L{i}')
            entries.append(dict(table='letters',id=i,ref_id=row['ref_id'],before={'modern_english':row['modern_english']},
                after={'modern_english':text},old_value_sha256=guards,evidence=dict(
                    batch=batch,source_file=name,route=f"/letters/{b['c']}/{b.get('k') or b['n']}/",
                    packet_sha256=output,output_sha256=digest(text),edit_indexes=[v['edit_index'] for v in verdicts],
                    reviewer_edits=FIXES.get(i,[]),preserved_round3_sentences=preserved)))
    issue, = read_csv(sweep/'round4A/source_issues.csv')
    row = db.execute('select * from letters where id=17123').fetchone()
    require(issue['id']=='17123' and issue['source_sha256']==digest(row['latin_text']),'Isidore source guard')
    require(set(evidence)==seen and len(seen)==33 and sum(map(len,evidence.values()))==45,'Review coverage')
    entries.sort(key=lambda e:e['id'])
    require(len(entries)==28 and {e['id'] for e in entries}==set.union(*READY.values(),set(FIXES),{885}),'Import scope')
    write_rows(db,entries,'after')
    header = dict(before=before,after=fingerprint(db),audit=AUDIT,inputs=inputs,queues=queues,excluded=sorted(EXCLUDED))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} selected rows; journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('sweep',type=Path)
    prepare(parser.parse_args().sweep.resolve())
