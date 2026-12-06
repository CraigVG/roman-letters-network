"""Reproduce the wave 32 journal from the audited submissions and the wave 31 DB."""
import csv
import gzip
import io
import json
from collections import defaultdict
from pathlib import Path
import sqlite3
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'import_wave28'))
from apply_wave28 import digest, fingerprint, require, sha

PIN = '954dae6f67a0e568825a23feb1dfb70ed9d6b3e7'
EN = 'modern_english'
LA = 'latin_text'
PARTS = [f'{series}_part{i}' for series in 'ab' for i in (1, 2, 3)]
REFRESH = {3031, 3081, 3109, 3148, 3277, 15081}
CONTENT_FIXES = {3024, 3048, 3147, 3278}
LATIN_FIX = {
    3024: ('reticenda', 'retinenda', 'c40d360748dc03d0d0518698c81700e4b68e1983e9594a2c1f8d441e270e9100'),
    3147: (r'sancta sunt \studia litterarum', 'sancta sunt studia litterarum', 'd24b840ae1ecaac0787da171ddc1528635ea9afd57589836448ff291cae415ef'),
    3278: ('quae nobis a deo concessa est conscientiam', 'quae uobis a deo concessa est conscientiam', 'a5351038f7b3d8e19338ab2e6e66d3bfeab99324574d37aa31635354770605d2'),
}
ENGLISH_FIX = {
    3048: ('The bearers of this letter are now in my debt for what I owed them.', 'The bearers of this letter are now in my debt for what I owed you.', '68900f3bdda9d74e2175031d60d9d75ac4a93c34b0b9a73fa77c7d00ff452574'),
    3278: ('I appeal to that conscience God has given us.', 'I appeal to that conscience God has given you.', '168babca10dd8d39c2552f682da8102ef5178f159c06602389ff91892afefb64'),
}

def replace_one(value, old, new):
    require(value.count(old) == 1, f'Expected one occurrence of {old[:65]!r}')
    return value.replace(old, new, 1)

def corrected(value, correction, review):
    old, new, expected = correction
    result = replace_one(value, old, new)
    require(digest(result) == expected and expected in review, 'Reviewed corrected SHA')
    return result

def prepare(folder, baseline):
    repo = Path(subprocess.check_output(['git', '-C', folder, 'rev-parse', '--show-toplevel'], text=True).strip())
    inputs = {}
    def read(relative):
        path = folder / relative
        raw = path.read_bytes()
        pin = subprocess.check_output(['git', '-C', repo, 'show', f'{PIN}:{path.relative_to(repo)}'])
        require(raw == pin, f'Input drift {relative}')
        inputs[relative] = sha(raw)
        return raw.decode()

    db = sqlite3.connect(':memory:')
    with sqlite3.connect(baseline.resolve().as_uri()+'?mode=ro', uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    base_sha = sha(baseline.read_bytes())
    require(base_sha == '0d6a3d9c6bdc899679cda0c4af8eb843e718ce5c1e6224aef5f509d446e00724', 'Wave 31 committed database SHA')
    before = fingerprint(db)
    prior = json.loads(gzip.open(HERE.parent/'import_wave31/changes.jsonl.gz').readline())
    require(before == prior['after'], 'Wave 31 baseline')
    history = {r['id']:r for r in list(map(json.loads, gzip.open(HERE.parent/'import_wave29/changes.jsonl.gz')))[1:] if r['id'] in REFRESH}
    require(history.keys() == REFRESH, 'Wave 29 history')
    entries, guards, refreshes = [], [], []
    def original(row, field):
        changes = history.get(row['id'], {})
        if field not in changes.get('before', {}):
            return row[field]
        require(changes['after'][field] == row[field], f'Unexpected later drift L{row["id"]} {field}')
        refreshes.append(dict(id=row['id'], field=field, submitted=changes['old_sha256'][field], live=digest(row[field])))
        return changes['before'][field]

    def guard(row, field):
        guards.append(dict(table='letters', id=row['id'], field=field, value=row[field], sha256=digest(row[field])))

    def record(row, values, **notes):
        old = {f:row[f] for f in values}
        require(all(old[f] != v for f,v in values.items()), f'No-op write L{row["id"]}')
        entries.append(dict(table='letters', id=row['id'], before=old, after=values,
                            old_sha256={f:digest(v) for f,v in old.items()},
                            new_sha256={f:digest(v) for f,v in values.items()}, **notes))
        db.execute('update letters set '+','.join(f+'=?' for f in values)+' where id=?', (*values.values(),row['id']))

    def en_file(name):
        return read('retranslate_ennodius/'+name)

    verdicts, reviews = {}, {}
    for name in ('a12', 'a3b1', 'b23'):
        review = en_file('review_neon/REVIEW_'+name+'.md')
        for v in csv.DictReader(io.StringIO(en_file('review_neon/verdicts_'+name+'.csv'))):
            i = int(v['id'])
            require(i not in verdicts, 'Duplicate verdict')
            verdicts[i], reviews[i] = v, review
    require(len(verdicts)==216, 'Independent census')
    for part in PARTS:
        repairs = defaultdict(list)
        for r in map(json.loads,en_file(f'source_repairs_{part}.jsonl').splitlines()):
            repairs[r['id']].append(r)
        rows = list(map(json.loads,en_file(f'translations_{part}.jsonl').splitlines()))
        require(len(rows)==36, f'Slice size {part}')
        for t in rows:
            i = t['id']
            v, review = verdicts.pop(i), reviews[i]
            row = db.execute('select * from letters where id=?',(i,)).fetchone()
            require(v['part']==part and v['ref_id']==row['ref_id']==t['ref_id'] and row['collection']==t['collection']=='ennodius_pavia' and row['letter_number']==t['letter_number']==int(v['letter_number']), f'Identity L{i}')
            ready = v.get('import_ready', v.get('import_ready_wave30'))
            require((ready=='true')==(i not in (REFRESH | CONTENT_FIXES) - {3277}) and v.get('verdict',v.get('overall_verdict')) in ('pass','fix'), f'Audit L{i}')
            require(t['target_fields']==[EN] and t['source_field_used']==LA and set(t['guards'])=={EN,LA,'english_text'}, 'Translation scope')
            packet_latin = None
            for f,h in t['guards'].items():
                old = original(row,f)
                require(digest(old)==h, f'Submitted guard L{i} {f}')
                if f==LA: packet_latin=old
                if f=='english_text': guard(row,f)
                if old != row[f] and i != 3277: require(digest(row[f]) in review, f'Reviewed refreshed hash L{i} {f}')
            require(t['source_sha256']==t['guards'][LA] and t['replaced_field_sha256']=={EN:t['guards'][EN]}, 'Submitted source and target hashes')
            guard(row,'ref_id')
            latin = packet_latin
            edits = repairs.pop(i,[])
            require(int(v['repairs_submitted'])==len(edits),'Audit repair count')
            for edit in edits:
                require(edit['field']==LA and edit['ref_id']==row['ref_id'] and edit['live_sha256']==digest(packet_latin), 'Latin repair source')
                if 'new_sha256' in edit: require(digest(edit['new'])==edit['new_sha256'],'Submitted repair SHA')
                latin = replace_one(latin, edit['old'], edit['new'])
            require(digest(latin)==t['translation_input_sha256'], f'Translation input L{i}')
            if i==3148:
                e, = edits
                require(e['old']==packet_latin and replace_one(e['old'],'sed \nnobis','sed si\nuobis')==row[LA], 'A3#33 rebase')
                require(e['new']==latin and digest(latin) in review, 'A3#33 repaired source')
            if i in LATIN_FIX: latin=corrected(latin,LATIN_FIX[i],review)
            english=t['translation']
            require(digest(english)==t['output_sha256']==t['passes']['final_sha256'], f'Translation output L{i}')
            if i in ENGLISH_FIX: english=corrected(english,ENGLISH_FIX[i],review)
            expected=v.get('corrected_sha256') or v.get('corrected_translation_sha256')
            if expected: require(expected in (digest(english),digest(latin)),f'Verdict digest L{i}')
            if i==3277:
                require('shun what has become cheap' in row[EN] and 'Shun what has fallen into disrepute.' in english, 'Wave 29 IX.1 reading')
                require(digest(row[EN])=='aec4bd53e64fba372c655d8a6d3e74f5fdba09d0d1a7b37aafab86aefced341c', 'IX.1 refreshed guard')
            values={EN:english}
            if latin!=row[LA]: values[LA]=latin
            else: guard(row,LA)
            record(row,values,part=part,repair_count=len(edits),input_sha256=digest(latin))
        require(not repairs, 'Orphan Latin repair')
    require(not verdicts,'Missing translations')
    c=json.loads(read('retranslate_chrysostom_15081/payload.json'))
    review=read('retranslate_chrysostom_15081/review_neon.md')
    op,=c['operations']
    row=db.execute('select * from letters where id=15081').fetchone()
    require(op['id']==row['id'] and op['table']=='letters' and op['before']=={EN:original(row,EN)} and op['old_sha256'][EN]==digest(op['before'][EN]), 'Old Chrysostom translation')
    require(digest(row[EN]) in review and row['ref_id']=='chrysostom.olympias.10','Chrysostom refreshed SHA')
    for g in c['read_guards']:
        require(g['table']=='letters' and g['id']==15081 and g['value']==row[g['field']] and digest(g['value'])==g['sha256'], 'Chrysostom read guard')
        guards.append(g)
    require(set(op['after'])=={EN} and digest(op['after'][EN])==op['new_sha256'][EN]=='dbe484d26c4ed19f0d3ba492cd8a16d3756ee7b256646447a6ed23224e93675f' and op['new_sha256'][EN] in review, 'Reviewed Chrysostom translation')
    record(row,op['after'],source=op['source'])
    require(len(entries)==217 and len(refreshes)==7, 'Wave coverage')
    header=dict(before=before,after=fingerprint(db),sequence=dict(db.execute('select name,seq from sqlite_sequence')),base_database_sha256=base_sha,source_commit=PIN,inputs=inputs,read_guards=guards,refreshed=refreshes,held=[])
    raw=b''.join((json.dumps(o,ensure_ascii=False,separators=(',',':'))+'\n').encode() for o in (header,*entries))
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')
    print(len(entries),'letters;',sum(len(e['after']) for e in entries),'fields;',sum(e.get('repair_count',0) for e in entries),'submitted Latin repairs')

if __name__=='__main__':
    prepare(Path(sys.argv[1]).resolve(),Path(sys.argv[2]))
