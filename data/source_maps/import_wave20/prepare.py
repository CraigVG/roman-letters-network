"""Prepare the two audited groups of Jerome modern English texts against wave 19."""
import argparse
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
sys.path.insert(0, str(HERE.parent / 'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

AUDIT = '8e1e1773e16b995532784f7f73c4a0eaca7fa6e5'
BASE = '8e7158d91c607e91f2e003c52ac08c804694975c'
GROUPS = {
    'modernizations.jsonl': [2,4,5,6],
    'modernizations_part1.jsonl': [8,9,11,12,13,14,15,16,17],
    'modernizations_part2.jsonl': [23,24,27,31,32,33,40,41,42],
    'modernizations_part3.jsonl': [43,44,45,68,75,77,87,89,90],
    'modernizations_part4.jsonl': [91,95,99,113,114,137,138,139,146],
}
OLD = 'My friend, we hear that the Lord’s flock and these lambs of his are barely alive, stripped bare by fire, weapons, and persecution, left weak after the slaughter and death of their own people.'
NEW = '[Text corrupt: “amice”] We hear that the Lord’s flock and these lambs of his are barely alive, stripped bare by fire, weapons, and persecution, left weak after the slaughter and death of their own people.'


def source_hash(folder,p):
    kind = p['source_field_used']
    if kind == 'latin_text':
        return p['guards']['latin_text']
    require(p['guards']['latin_text'] is None,'Expected externally sourced letter')
    s = p['latin_source']
    name = s.get('file') or s['ocr_file']
    raw = (folder/name).read_text()
    if kind == 'external_hilberg':
        first,last = s['lines']
        raw = ''.join(raw.splitlines(keepends=True)[first-1:last])
    elif kind == 'external_latin':
        lines = raw.splitlines()
        raw = '\n'.join(line for a,b in s['ocr_line_ranges'] for line in lines[a-1:b])
    else:
        require(kind=='external_hilberg_latin','Unknown witness')
        if 'external_latin_text' in p:
            require(raw.rstrip('\n')==p['external_latin_text'],'External extract mismatch')
            raw=p['external_latin_text']
    return digest(raw)


def prepare(folder):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    inputs={}
    for name in [*GROUPS,*['review_neon/'+f for f in ('REVIEW_31.md','verdicts_31.csv','REVIEW_part3.md','verdicts_part3.csv')]]:
        path=folder/name
        inputs[name]=path.read_bytes()
        require(inputs[name]==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),f'Input drift: {name}')
    verdicts=[]
    for f,count in [('verdicts_31.csv',31),('verdicts_part3.csv',9)]:
        vs=list(csv.DictReader(io.StringIO(inputs['review_neon/'+f].decode())))
        require(len(vs)==count,f'Verdict coverage {f}')
        verdicts.extend(vs)
    decisions={int(v['id']):v for v in verdicts}
    require(len(decisions)==40,'Duplicate verdict')
    prior,_=journal(HERE.parent/'import_wave19')
    db=sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 19 catalogue')
    browse={r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries,holds,seen=[],{},set()
    for filename,numbers in GROUPS.items():
        rows=list(map(json.loads,inputs[filename].splitlines()))
        require([p['ref_id'] for p in rows]==[f'jerome.{n}' for n in numbers],f'Scope {filename}')
        for p in rows:
            i=p['id'];v=decisions[i]
            require(i not in seen and (v.get('source_jsonl') or v['source_file'])==filename and
                    v['ref_id']==p['ref_id'] and v['verdict']==('fix' if i==282 else 'pass') and
                    (v.get('wave16_guards_ok') or v['guards_verified_wave16']) in ('yes','true'),f'Verdict L{i}')
            seen.add(i)
            row=db.execute('select * from letters where id=?',(i,)).fetchone()
            require(row and row['collection']=='jerome' and row['ref_id']==p['ref_id'],f'Identity L{i}')
            g=p['guards'];text=p['new']
            require(set(g)=={'latin_text','english_text','modern_english'} and p['field']=='modern_english'
                    and p['target_fields']==['modern_english'] and p['live_sha256']==g['modern_english']
                    and p['replaced_field_sha256']=={'modern_english':g['modern_english']}
                    and text==p['modern_english']==p['translation'] and digest(text)==p['output_sha256']==v['output_sha256']
                    and source_hash(folder,p)==p['source_sha256'],f'Packet or source hash L{i}')
            drift={k:{'expected':h,'actual':digest(row[k])} for k,h in g.items() if digest(row[k])!=h}
            if drift:
                holds[i]=drift
                continue
            if i==282:
                require(v['gross_error_old']==OLD and v['gross_error_fix']==NEW and text.count(OLD)==1,'Jerome 137 splice')
                text=text.replace(OLD,NEW,1)
            b=browse[i]
            require(b['c']==row['collection'] and b['n']==row['letter_number'],f'Browse identity L{i}')
            entries.append(dict(table='letters',id=i,ref_id=row['ref_id'],before={'modern_english':row['modern_english']},
                after={'modern_english':text},old_value_sha256=g,evidence=dict(route=f"/letters/{b['c']}/{b.get('k') or b['n']}/",
                verdict=v['verdict'],packet=filename,packet_output_sha256=p['output_sha256'],output_sha256=digest(text),
                source_field=p['source_field_used'],source_sha256=p['source_sha256'],reviewer_edits=[{'old':OLD,'new':NEW}] if i==282 else [])))
    require(seen==set(decisions),'Missing reviewed row')
    entries.sort(key=lambda e:e['id'])
    queues=prior['queues']
    require(all(sha((ROOT/p).read_bytes())==q['before']==q['after'] and not(q['removed'] or q['added'])
                for p,q in queues.items()),'Queue drift')
    write_rows(db,entries,'after')
    header=dict(before=prior['after'],after=fingerprint(db),base=BASE,audit=AUDIT,queues=queues,holds=holds,
                inputs={k:sha(v) for k,v in inputs.items()},excluded=sorted(holds))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters, holds {holds}, journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',type=Path)
    prepare(parser.parse_args().packet.resolve())
