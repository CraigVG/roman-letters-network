"""Generate the journal from the wave 14 catalogue and the reviewed Discovery files."""
import argparse
import gzip
import json
import re
import sqlite3
import subprocess
from pathlib import Path

from apply_wave13 import HERE, ROOT, check_guards, fingerprint, require, sha, write_rows

AUDIT = '64aff6a2f581658dd1e4d572dc4737e1d25a22ac'


def prepare(folder):
    files = ['translations/letters.jsonl', 'translations/joins.jsonl', 'translations/review_neon/REVIEW.md',
             '../gross-sweep/round2/fixes/split_proposals.md']
    inputs = {}
    repo = Path(subprocess.check_output(['git','-C',folder,'rev-parse','--show-toplevel'],text=True).strip())
    for name in files:
        path = (folder / name).resolve()
        raw = path.read_bytes()
        require(raw == subprocess.check_output(['git','-C',repo,'show',f'{AUDIT}:{path.relative_to(repo)}']),
                f'Input drift {name}')
        inputs[name] = sha(raw)
    guards = {i:dict(latin_text=a, modern_english=b, english_text=None) for i,a,b in re.findall(
        r'^\| (\d+) \| ([0-9a-f]{64}) \| ([0-9a-f]{64}) \| SQL NULL \|$', (folder/files[3]).read_text(), re.M)}
    require(set(guards) == {'5425','5437','5438','5439'},'Snapshot coverage')
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    prior = json.loads(gzip.decompress((HERE.parent/'import_wave14/changes.jsonl.gz').read_bytes()).splitlines()[0])
    before = fingerprint(db)
    require(prior['after'] == before,'Expected wave 14')
    check_guards(db, guards)
    seq = db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
    entries = []

    def update(table, i, values):
        old = db.execute(f'select * from {table} where id=?',(i,)).fetchone()
        entries.append(dict(table=table,id=i,before={k:old[k] for k in values},after=values))

    joins = list(map(json.loads,(folder/files[1]).read_text().splitlines()))
    require([j['id'] for j in joins] == [5437,5439],'Join scope')
    for j in joins:
        i = j['id']
        require(all(guards[k] == v for k,v in j['guards'].items()),'Join guard')
        row = db.execute('select * from letters where id=?',(i,)).fetchone()
        values = {}
        for e in j['edits']:
            k, old, new = e['field'], e['old'], e['new']
            text = row[k]
            if i == 5437:
                require(e['edge']=='suffix' and old and text.endswith(old),'IX.67 suffix')
                values[k] = text[:-len(old)] + new
            else:
                require(e['edge']=='prefix' and text.startswith(old),'IX.87 prefix')
                if k == 'latin_text':
                    new = 'LXXXVII (LXXXII).\n\n' + new
                values[k] = new + text[len(old):]
        require(set(values) == {'latin_text','modern_english'},'Join fields')
        update('letters',i,values)

    target = '/letters/symmachus/9014/#symmachus-ix-27'
    update('letters',5438,dict(latin_text=None, modern_english=None, translation_source=None,
           year_approx=None, origin_lat=None, origin_lon=None, origin_confidence='unknown',
           subject_summary=None, topics=None, quick_summary='Letter IX.27 to Alexander and the former composite',
           addressed_to='Alexander', source_url=target,
           interesting_note='Seeck prints IX.27 to Alexander on p. 243. The former composite contained parts of IX.67 and IX.87 and all of IX.68–86.'))
    units = list(map(json.loads,(folder/files[0]).read_text().splitlines()))
    require([u['book.letter'] for u in units] == [f'9.{n}' for n in range(68,87)],'Letter order')
    for offset,u in enumerate(units,1):
        n = 67 + offset
        i = seq + offset
        ref = f'symmachus.ep.9.{n}'
        require(u['addressee']=='Unknown (unnamed in Seeck)','Addressee')
        require(not db.execute("select 1 from letters where ref_id=? or (collection='symmachus' and (letter_number=? or route_slug=?))",
                               (ref,9000+n,str(9000+n))).fetchone(), f'Existing route {ref}')
        incipit = ' '.join(u['latin'].split()[:6])
        require(not db.execute("select 1 from letters where id<>5438 and (instr(lower(latin_text),lower(?)) or modern_english=?)",
                              (incipit,u['english'])).fetchone(),f'Duplicate incipit/translation {ref}')
        page = int(re.match(r'Seeck pp?\. (\d+)',u['notes'])[1])
        scan = f'https://www.dmgh.de/mgh_auct_ant_6_1/img/150/mgh_auct_ant_6_1_{page+211:05d}.jpg'
        new = dict(id=i, collection='symmachus', book=9, letter_number=9000+n, ref_id=ref,
                   sender_id=6, addressed_to=u['addressee'], latin_text=u['latin'], modern_english=u['english'],
                   translation_source='ai_translated', source_url=scan, interesting_note=u['notes'],
                   created_at='2026-12-06 00:00:00')
        entries.append(dict(table='letters',id=i,before=None,after=new))
    count = db.execute("select count(*) from letters where collection='symmachus'").fetchone()[0]
    require(count == db.execute("select letter_count from collections where id=6 and slug='symmachus'").fetchone()[0],'Collection count')
    update('collections',6,{'letter_count':count+len(units)})
    write_rows(db, entries,'after')
    queues = {p:q['after'] for p,q in prior['queues'].items()}
    require(all(sha((ROOT/p).read_bytes())==h for p,h in queues.items()),'Queue drift')
    header = dict(before=before,after=fingerprint(db),sequence_before=seq,guards=guards,queues=queues,
                  audit_commit=AUDIT,inputs=inputs)
    raw = b''.join((json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n').encode() for x in [header,*entries])
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(sha(raw))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder',type=Path)
    prepare(parser.parse_args().folder.resolve())
