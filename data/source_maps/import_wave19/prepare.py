"""Build the reviewed Libanius journal from the wave 18 catalogue."""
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
sys.path.insert(0,str(HERE.parent/'import_wave15'))
from apply_wave15 import digest, fingerprint, journal, require, sha, write_rows

AUDIT = 'd29155fa53f2b359fd7234ac4273fa72da489274'
BASE = 'cd5f7ececb983ce60426021fd4276cbf54a78ca5'
MARKERS = {15411:'[the Greek is supplied here]',15429:'[the connecting “and” is supplied]'}
BAD_GREEK = '\u03bf\u1f17'
GOOD_GREEK = '\u03bf\u1f33'
OLD = ('I could name plenty of people for whom family ties have brought that kind of help. '
       'I should like good Brasidas to be among those who give it.')
NEW = 'I could name plenty of people who have given that kind of help, and I should like good Brasidas to be among them.'


def prepare(folder):
    repo=Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    inputs={}
    for name in ('translations.jsonl','review_neon/verdicts.csv','review_neon/REVIEW.md'):
        path=folder/name
        inputs[name]=path.read_bytes()
        require(inputs[name]==subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),
                f'Input differs from review: {name}')
    verdicts=list(csv.DictReader(io.StringIO(inputs['review_neon/verdicts.csv'].decode())))
    decisions={int(v['id']):v for v in verdicts}
    rows=list(map(json.loads,inputs['translations.jsonl'].splitlines()))
    require(len(rows)==len(decisions)==len(verdicts)==42 and set(decisions)=={p['id'] for p in rows},'Reviewed scope')
    prior,_=journal(HERE.parent/'import_wave18')
    db=sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==prior['after'],'Expected wave 18 catalogue')
    browse={r['id']:r for r in json.loads((ROOT/'site/public/data/letters-index.json').read_bytes())['letters']}
    entries,holds=[],{}
    for p in rows:
        i=p['id']
        v=decisions[i]
        row=db.execute('select * from letters where id=?',(i,)).fetchone()
        require(row and p['collection']=='libanius' and all(row[k]==p[k] for k in ('id','ref_id','letter_number','collection'))
                and v['ref_id']==p['ref_id'] and int(v['letter_number'])==p['letter_number'],f'Identity L{i}')
        require(v['verdict']==('fix' if i==15430 else 'pass') and v['import_ready']==('false' if i==15430 else 'true')
                and v['guards_verified']=='true',f'Audit L{i}')
        g=p['guards']
        text=p['translation']
        require(set(g)=={'latin_text','modern_english','english_text'} and p['source_field_used']=='latin_text'
                and p['source_sha256']==p['translation_input_sha256']==g['latin_text']
                and p['target_fields']==['modern_english'] and p['replaced_field_sha256']=={'modern_english':g['modern_english']}
                and digest(text)==p['output_sha256']==p['passes']['final_sha256'], f'Packet hashes L{i}')
        drift={k:{'expected':h,'actual':digest(row[k])} for k,h in g.items() if digest(row[k])!=h}
        if drift:
            holds[i]=drift
            continue
        after={}
        if i==15430:
            greek=row['latin_text']
            require(v['current_sentence']==OLD and v['corrected_sentence']==NEW and text.count(OLD)==1,'English splice')
            require(greek.count(BAD_GREEK)==1 and v['source_quote'] in greek and BAD_GREEK in v['source_quote'],
                    'Expected a unique malformed omicron/U+1F17 in the reviewed passage')
            after['latin_text']=greek.replace(BAD_GREEK,GOOD_GREEK,1)
            text=text.replace(OLD,NEW,1)
        if i in MARKERS:
            require(text.count(MARKERS[i])==1,f'Text-critical marker L{i}')
        after['modern_english']=text
        b=browse[i]
        require(b['c']==row['collection'] and b['n']==row['letter_number'],f'Browse identity L{i}')
        entries.append(dict(table='letters',id=i,ref_id=p['ref_id'],before={k:row[k] for k in after},after=after,
                            old_value_sha256=g,evidence=dict(route=f"/letters/{b['c']}/{b.get('k') or b['n']}/",verdict=v['verdict'],
                            packet_output_sha256=p['output_sha256'],output_sha256=digest(text),passes={'final_sha256':digest(text)},
                            source_sha256=digest(after.get('latin_text',row['latin_text'])),reviewed_source_sha256=g['latin_text'])))
    entries.sort(key=lambda e:e['id'])
    queues=prior['queues']
    require(all(sha((ROOT/p).read_bytes())==q['before']==q['after'] and not(q['removed'] or q['added'])
                for p,q in queues.items()),'Queue drift')
    write_rows(db,entries,'after')
    header=dict(before=prior['after'],after=fingerprint(db),queues=queues,base=BASE,audit=AUDIT,
                inputs={k:sha(v) for k,v in inputs.items()},holds=holds,excluded=sorted(holds))
    raw=b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(f'{len(entries)} letters, holds {holds}, journal {sha(raw)}')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('packet',type=Path)
    prepare(parser.parse_args().packet.resolve())
