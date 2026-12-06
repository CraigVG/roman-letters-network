"""Verify the split, all five field groups, listing order, navigation and both live sites."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave21 import HERE,ROOT,journal,require,sha,fingerprint,digest

OUT=ROOT/'site/out'


def plain(text):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',text.replace('</p>',' ').replace('<br>',' '))).split())


def verify(live=False):
    h,entries=journal()
    db=sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro&immutable=1',uri=True)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==h['after'],'Expected wave 21')
    rows={r['id']:r for r in db.execute('select * from letters')}
    browse={r['id']:r for r in json.loads((OUT/'data/letters-index.json').read_bytes())['letters']}
    require(set(rows)==set(browse),'Browse coverage')
    queues=set()
    for name,g in h['queues'].items():
        path=ROOT/name
        require(sha(path.read_bytes())==g,'Queue bytes')
        with path.open(newline='') as f:
            queues.update(int(r['id']) for r in csv.DictReader(f))
    nulls={i for i,r in rows.items() if r['modern_english'] is None and len(r['latin_text'] or '')>100}
    require(not nulls-queues,'Untracked missing translations')
    for stmt in ("select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'",
                 'select count(*) from letters where length(modern_english)<50',
                 'select count(*) from (select modern_english from letters where length(modern_english)>200 group by modern_english having count(*)>2)'):
        require(db.execute(stmt).fetchone()[0]==0,'Corpus check')
    baseline=set(gzip.decompress((HERE.parent/'import_wave2/baseline_paths.txt.gz').read_bytes()).decode().splitlines())
    baseline.update(f'site/out/letters/symmachus/{n}/index.html' for n in range(9068,9087))
    new_route='site/out/letters/cassiodorus/11000/index.html'
    paths={str(p.relative_to(ROOT)) for p in OUT.rglob('index.html')}
    require(len(baseline)==18140 and baseline|{new_route}<=paths,f'Missing indexes {sorted(baseline-paths)[:10]}')
    pre=h['preface_id']
    prior=next(e['before'] for e in entries if e['id']==2938)
    require(all(rows[pre][k]==prior[k] for k in ('modern_english','latin_text')),'Preface witnesses')
    require(rows[pre]['recipient_id'] is None and rows[pre]['addressed_to'] is None and rows[pre]['ref_id']=='cassiodorus.11.praef','Preface identity')
    for e in entries:
        if e['table']=='letters':
            require(all(rows[e['id']][k]==v for k,v in e['after'].items()),f'Catalogue fields L{e["id"]}')
    require(rows[2938]['recipient_id']==691 and browse[2938]['r']==browse[2942]['r'] and
            'Gaudere vos quidem' in rows[2938]['latin_text'],'Ambrosius')
    require(browse[2973]['r']=='Anatolicus, chancellor of the province of Samnium' and all(
            rows[2973][k] is None for k in ('recipient_id','dest_lat','dest_lon','distance_km')),'Anatolicus')
    require(digest(rows[251]['modern_english'])=='12b93ebfcfb25fa0a0c1b2637767f4a6119c8a448e4bd8fb3ce63c2bb110953c','Jerome correction')
    require(not any(r['id']==2973 for r in json.loads((OUT/'data/map-letters.json').read_bytes())['letters']),'Stale map destination')
    route_ids=[pre,2938,2973,13488,17123,251,2939,2539]
    pages={}
    for i in route_ids:
        r,b=rows[i],browse[i]
        route=f"/letters/{b['c']}/{b.get('k') or b['n']}/"
        raw=(OUT/route.strip('/')/'index.html').read_bytes()
        markup=raw.decode().split('<script>self.__next_f.push',1)[0]
        rendered=[plain(t) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',markup,re.S)]
        require(rendered==[' '.join(r[k].split()) for k in ('modern_english','latin_text') if r[k]],f'Rendered witnesses L{i}')
        indexed=Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',markup,re.S))
        require(indexed==Counter(r[k] for k in ('modern_english','latin_text','english_text') if r[k]),f'Indexed witnesses L{i}')
        if i==13488:
            chunks=re.findall(r'<script>self\.__next_f\.push\((\[1,.*?\])\)</script>',raw.decode(),re.S)
            props=''.join(json.loads(chunk)[1] for chunk in chunks)
            require(r['english_text'] in props and '"englishWitness":"shuckburgh"' in props,'Historical reader payload')
            require('Shuckburgh' in markup and 'CCXIII (F XV, 7)' in r['english_text'] and 'MARCELLUS' in r['english_text'],'Historical witness')
        if i in (pre,2938,2939):
            nav=re.search(r'<nav class="mt-16[^>]*>(.*?)</nav>',markup,re.S)[1]
            links=re.findall(r'<a[^>]*href="(/letters/cassiodorus/\d+/)"[^>]*>(.*?)</a>',nav,re.S)
            prev,nxt={pre:(10035,11001),2939:(11000,11002),2938:(11004,11006)}[i]
            require(any(path==f'/letters/cassiodorus/{prev}/' and 'Previous' in label for path,label in links)
                    and any(path==f'/letters/cassiodorus/{nxt}/' and 'Next' in label for path,label in links),f'Previous/next L{i}')
        if i==pre:
            require(plain(re.search(r'<h1[^>]*>(.*?)</h1>',markup,re.S)[1])=='Variae XI, Preface'
                    and '<title>Variae XI, Preface' in markup,'Preface title')
        pages[route]=(i,raw)
    route='/letters/cassiodorus/'
    raw=(OUT/route.strip('/')/'index.html').read_bytes()
    markup=raw.decode().split('<script>self.__next_f.push',1)[0]
    refs=re.findall(r'href="/letters/cassiodorus/(\d+)/"',markup)
    start=refs.index('11000')
    require(refs[start-1:start+7]==['10035','11000','11001','11002','11003','11004','11005','11006']
            and 'Variae XI, Preface' in markup,'Cassiodorus listing order')
    pages[route]=(None,raw)
    print(f'{len(paths)} directory indexes, {len(nulls)} queued exceptions, {len(pages)} readers/listings verified.')
    if live:
        def read(pair):
            host,route=pair
            i,expected=pages[route]
            url='https://'+host+route
            with urllib.request.urlopen(urllib.request.Request(url,headers={'Cache-Control':'no-cache'}),timeout=45) as response:
                data=response.read()
                require(response.status==200 and response.geturl()==url and data==expected,f'HTTPS mismatch {url}')
            return dict(id=i,url=url,status=200,sha256=sha(data))
        with ThreadPoolExecutor(max_workers=4) as pool:
            print(json.dumps(list(pool.map(read,[(host,route) for host in ('romanletters.org','scholarly.romanletters.org') for route in pages])),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
    verify(parser.parse_args().live)
