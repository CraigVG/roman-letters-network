"""Build the structural journal from the reviewed plan and the deployed wave 30 catalogue."""
import gzip
import json
import re
import sqlite3
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(HERE.parent / 'import_wave28'))
from apply_wave28 import digest, fingerprint, require, sha

SOURCE = Path.home() / 'discovery/directions/017-roman-letters-quality-audit/gross-sweep/census6/verify_hormisdas'
# Host, reviewed post-payload Latin and English offsets, sender, recipient, addressee, attested year.
UNITS = [
    (6051, 2474, 2083, 377, 806, 'John, bishop of Constantinople', None),
    (6060, 1443, 1318, 377, 3929, 'Euphemia Augusta', None),
    (6065, 888, 990, 4047, 377, None, None),
    (6067, 1856, 1473, 3934, 377, None, 519),
    (6070, 6230, 5117, 377, None, 'The bishops Germanus and John, the deacons Felix and Dioscorus, and the presbyter Blandus', None),
    (6074, 1763, 1364, 377, 3936, 'Dioscorus the deacon', 519),
    (6204, 8598, 8193, 377, 3930, 'John, bishop of Nicopolis', 517),
    (6248, 4194, 4340, 805, 377, None, 519),
    (6317, 2225, 1638, 3940, 377, None, 521),
]

def prefix(text, old, new):
    require(text.startswith(old), 'Heading guard ' + old)
    return new + text[len(old):]

def through(text, ending):
    require(text.count(ending) == 1, 'Edition ending ' + ending)
    return text[:text.index(ending) + len(ending)]

def separate(i, latin, english, a, b):
    first, second = latin[:a].rstrip(), latin[a:].strip()
    left, right = english[:b].rstrip(), english[b:].strip()
    if i == 6051:
        second = prefix(second, '(U6.)\nHOKMISDA  lOHANNI  EPISCOPO  CONSTANTINOPOLITANO.', '(145.)\nHORMISDA IOHANNI EPISCOPO CONSTANTINOPOLITANO.')
    if i == 6060:
        first = prefix(first, 'uNiuERSis  cATHOLicis  A  PARi,', 'HORMISDA THEODOSIO ARCHIDIACONO CONSTANTINOPOLITANO ET UNIUERSIS CATHOLICIS A PARI.')
        left = prefix(left, 'To all Catholics alike.', 'Hormisdas to Theodosius, archdeacon of Constantinople, and to all Catholics alike.')
        second = prefix(second, '(1560\nHOBMiSDA  EUFiHiAE  AUGUSTAE.', '(156.)\nHORMISDA EUFIMIAE AUGUSTAE.')
    if i == 6065:
        second = prefix(second, '(163-)', '(163.)')
        right = prefix(right, '(163-)', '(163.)')
    if i == 6067:
        first = prefix(through(first, 'clementer  adspiret.'), 'EPiscoPO  UNiuERSALi  ECCLE8IAE  ANASTASiA.', 'EXEMPLUM EPISTOLAE ANASTASIAE. DOMINO SANCTO ET BEATISSIMO PATRI PATRUM HORMISDAE ARCHIEPISCOPO UNIUERSALI ECCLESIAE ANASTASIA.')
        require(left.endswith('\n\n---'), 'English separator')
        left = prefix(left[:-5], 'To the bishop of the universal Church, Anastasia.', 'Copy of the letter of Anastasia. To the holy and most blessed father of fathers Hormisdas, archbishop of the universal Church, from Anastasia.')
        second = prefix(second, '(166.)\nEXEMPLUM  <EPISTOLAE>  THEODORITI  EPI3C0PI  LIGNIDEX8I8.', '(166.)\nEXEMPLUM <EPISTOLAE> THEODORITI EPISCOPI LIGNIDENSIS.')
    if i == 6070:
        second = prefix(second, '(HO.)', '(170.)')
    if i == 6074:
        second = prefix(through(second, 'Data  die  <quo>  supra  cons.  ss.'), '10  (175.)\nHORiiSDA  nioscoRO  DUCONO.', '(175.)\nHORMISDA DIOSCORO DIACONO.')
    if i == 6204:
        second = through(second, 'Agapito  viro  clarissimo  consule.')
    if i == 6248:
        second = prefix(second, 'Epistola  (58', 'Epistola 68')
    if i == 6317:
        first = through(first, 'Valerio  viris  clarissimis  consulibus.')
        second = prefix(second, '£pistola  146', 'Epistola 146')
    return first, left, second, right

def main():
    plan = (SOURCE / 'split_plan.md').read_text()
    audit = (SOURCE / 'review_neon.md').read_text()
    wave30 = {r['id']:r for r in list(map(json.loads, gzip.open(HERE.parent / 'import_wave30/changes.jsonl.gz')))[1:]}
    base = json.loads(gzip.open(HERE.parent / 'import_wave30/6235/changes.jsonl.gz').readline())['after']
    db = sqlite3.connect(':memory:')
    with sqlite3.connect((ROOT / 'data/roman_letters.db').as_uri() + '?mode=ro', uri=True) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == base, 'Wave 30 base')
    sequence = dict(db.execute('select name,seq from sqlite_sequence'))
    require(sequence['letters'] == 18572, 'New letter IDs')
    ops, units, guards = [], [], []
    def guard(table, ident, field):
        v = db.execute(f'select {field} from {table} where id=?',(ident,)).fetchone()[0]
        guards.append(dict(table=table,id=ident,field=field,value=v,sha256=digest(v)))
        return v
    def change(table, ident, values, absent=None):
        old = None if absent else dict(db.execute(f'select {",".join(values)} from {table} where id=?',(ident,)).fetchone())
        if absent:
            for key in absent:
                clause = ' and '.join(k+'=?' for k in key)
                require(not db.execute(f'select 1 from {table} where {clause}',tuple(key.values())).fetchone(),f'Occupied {key}')
            db.execute(f'insert into {table} ({",".join(values)}) values ({",".join("?" for _ in values)})',tuple(values.values()))
            values = dict(db.execute(f'select * from {table} where id=?',(ident,)).fetchone())
        else:
            db.execute(f'update {table} set {",".join(k+"=?" for k in values)} where id=?', (*values.values(),ident))
        ops.append(dict(table=table,id=ident,before=old,after=values,absent=absent or [],old_sha256={k:digest(v) for k,v in (old or {}).items()},new_sha256={k:digest(v) for k,v in values.items()}))
    guard('letters',6108,'ref_id')
    for idx,(i,a,b,sender,recipient,address,year) in enumerate(UNITS):
        block = plan.split(f'## {i} · ',1)[1].split('\n## ',1)[0]
        edition,oldnum,newnum = re.match(r'(Günther|Thiel) (\d+) / (\d+)',block).groups()
        require(f'| {i} (' in audit and re.search(rf'\| {i} [^\n]+\| \*\*pass\*\*',audit),f'Edition decision {i}')
        row = dict(db.execute('select * from letters where id=?',(i,)).fetchone())
        short = 'avellana' if edition=='Günther' else 'thiel'
        require(row['ref_id'] == f'hormisdas.ep.{short}.{oldnum}' and row['english_text'] is None,'Host identity')
        hashes = re.findall(r'SHA-256 `([a-f0-9]{64})`',block)
        offsets = [int(n) for n in re.findall(r'boundary (\d+)',block)]
        require(len(hashes)==len(offsets)==2,'Plan fields')
        op = wave30.get(i,{})
        for field, h, pos, expected in zip(('latin_text','modern_english'),hashes,offsets,(a,b)):
            value = op.get('before',{}).get(field,row[field])
            require(sha(value.encode())==h, f'Wave 29 {i} {field}')
            for edit in op.get('edits',[]):
                if edit['field']!=field: continue
                old,new=edit['old'],edit['new']
                require(value.count(old)==1, 'Unique replacement')
                where=value.index(old)
                if where<pos:
                    require(where+len(old)<=pos,'Edit crosses boundary')
                    pos+=len(new)-len(old)
                value=value.replace(old,new,1)
            require(pos==expected and value==row[field],f'Post-payload offset {i} {field}')
        latin,english,newlatin,newenglish = separate(i,row['latin_text'],row['modern_english'],a,b)
        host = dict(latin_text=latin,modern_english=english)
        if i==6060:
            host.update(addressed_to='Theodosius, archdeacon of Constantinople, and all Catholics',quick_summary='Hormisdas to Theodosius, archdeacon of Constantinople, and all Catholics.')
        if i==6067:
            host.update(subject_summary='Collectio Avellana 165. Anastasia to Hormisdas.')
        if i in (6204,6248,6317):
            host.update(year_approx={6204:517,6248:519,6317:521}[i])
        if i==6074:
            host.update(recipient_id=4047)
        change('letters',i,host)
        ident,num=18573+idx,250+idx
        ref=f'hormisdas.ep.{short}.{newnum}'
        slug=f'{short}-{newnum}'
        sender_name=guard('authors',sender,'name')
        recipient_name=guard('authors',recipient,'name') if recipient else None
        leaf=int(re.search(r'/page/(\d+)/',block)[1])+(-482 if short=='avellana' else 46)
        edition_url=re.search(r'\[Edition\]\(([^)]+)\)',block)[1]
        scan=re.sub(r'/page/\d+/',f'/page/n{leaf}/',edition_url)
        values=dict(id=ident,collection='hormisdas',letter_number=num,route_slug=slug,ref_id=ref,sender_id=sender,recipient_id=recipient,addressed_to=address,year_approx=year,latin_text=newlatin,modern_english=newenglish,translation_source=row['translation_source'],source_url=edition_url,scan_url=scan,quick_summary=f'{sender_name} to {address or recipient_name}.',created_at='2026-12-06 00:00:00')
        change('letters',ident,values,[{'id':ident},{'ref_id':ref},{'collection':'hormisdas','letter_number':num},{'collection':'hormisdas','route_slug':slug}])
        units.append(dict(host=i,host_route=row['letter_number'],first=f'{edition} {oldnum}',second=f'{edition} {newnum}',new_id=ident,number=num,slug=slug,latin_offset=a,english_offset=b))
    require(db.execute('select letter_count from collections where id=69').fetchone()[0]==249,'Collection count')
    change('collections',69,dict(letter_count=258))
    header=dict(before=base,after=fingerprint(db),sequence=sequence,read_guards=guards,units=units,source_sha256={name:sha((SOURCE/name).read_bytes()) for name in ('split_plan.md','review_neon.md')})
    raw=''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in [header,*ops]).encode()
    (HERE/'changes.jsonl.gz').write_bytes(gzip.compress(raw,mtime=0))
    (HERE/'journal.sha256').write_text(sha(raw)+'\n')

if __name__=='__main__':
    main()
