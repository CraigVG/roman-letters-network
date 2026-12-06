"""Verify complete readers, Migne order and the collection listing against the release."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import csv
import gzip
import html
import json
from pathlib import Path
import re
import sqlite3
import urllib.request
from apply_wave27 import HERE,ROOT,journal,fingerprint,require,sha


def plain(text):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',text.replace('</p>',' ').replace('<br>',' '))).split())


def verify(root,before,live):
    h,entries=journal()
    side='before' if before else 'after'
    db=sqlite3.connect((root/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    require(fingerprint(db)==h[side],f'Catalogue {side}')
    out=root/'site/out'
    rows={r['id']:r for r in db.execute('select * from letters')}
    browse={r['id']:r for r in json.loads((out/'data/letters-index.json').read_bytes())['letters']}
    require(set(rows)==set(browse),'Browse coverage')
    for e in entries:
        if e['table']=='letters' and e[side] is not None:
            require(all(rows[e['id']][f]==v for f,v in e[side].items()),f"Journal L{e['id']}")
    queued=set()
    for k,v in h['queues'].items():
        path=root/k
        require(sha(path.read_bytes())==v[side],f'Queue {k}')
        with path.open() as file:
            queued.update(int(r['id']) for r in csv.DictReader(file))
    nulls={i for i,r in rows.items() if r['modern_english'] is None and len(r['latin_text'] or '')>100}
    require(not nulls-queued,'Untracked translation exception')
    for stmt in ("select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'",
                 'select count(*) from letters where length(modern_english)<50',
                 'select count(*) from (select modern_english from letters where length(modern_english)>200 group by modern_english having count(*)>2)'):
        require(db.execute(stmt).fetchone()[0]==0,'Corpus verification')
    baseline=set(gzip.decompress((HERE.parent/'import_wave2/baseline_paths.txt.gz').read_bytes()).decode().splitlines())
    baseline.update(f'site/out/letters/symmachus/{n}/index.html' for n in range(9068,9087))
    baseline.update(h['extra_baseline_paths'])
    if before:
        baseline.remove('site/out/letters/innocent_i/35/index.html')
        baseline.remove('site/out/correspondence/aurelius-and-carthage-council-bishops/innocent-i/index.html')
    require(baseline=={str(p.relative_to(root)) for p in out.rglob('index.html')},'Route coverage')
    order=list(range(1,35))
    if not before:
        order.insert(order.index(27),35)
        require(h['insert_id'] in {r['id'] for r in json.loads((out/'data/map-letters.json').read_bytes())['letters']},'New map entry')
    require(db.execute("select letter_count from collections where slug='innocent_i'").fetchone()[0]==len(order),'Collection count')
    ids=[6394,6395,6396,15156,15503]
    if not before:
        ids.append(h['insert_id'])
    pages={}
    for i in ids:
        row=rows[i];b=browse[i]
        require(row['collection']==b['c'] and row['letter_number']==b['n'],f'Browse identity L{i}')
        route=f"/letters/{b['c']}/{b.get('k') or b['n']}/"
        raw=(out/route.strip('/')/'index.html').read_bytes()
        markup=raw.decode().split('<script>self.__next_f.push',1)[0]
        indexed=Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',markup,re.S))
        require(indexed==Counter(row[k] for k in ('modern_english','latin_text','english_text') if row[k]),f'Indexed texts L{i}')
        rendered=[plain(t) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',markup,re.S)]
        require(rendered==[' '.join(row[k].split()) for k in ('modern_english','latin_text') if row[k]],f'Rendered texts L{i}')
        if row['collection']=='innocent_i':
            pos=order.index(b['n'])
            nav=re.search(r'<nav class="mt-16[^>]*>(.*?)</nav>',markup,re.S)[1]
            links=re.findall(r'<a[^>]*href="/letters/innocent_i/(\d+)/"[^>]*>(.*?)</a>',nav,re.S)
            require(any(int(n)==order[pos-1] and 'Previous' in label for n,label in links) and
                    any(int(n)==order[pos+1] and 'Next' in label for n,label in links),f'Reader navigation L{i}')
        pages[route]=(i,raw)
    route='/letters/innocent_i/'
    raw=(out/route.strip('/')/'index.html').read_bytes()
    markup=raw.decode().split('<script>self.__next_f.push',1)[0]
    require([int(n) for n in re.findall(r'href="/letters/innocent_i/(\d+)/"',markup)]==order,'Complete collection order')
    pages[route]=(None,raw)
    if not before:
        route='/correspondence/aurelius-and-carthage-council-bishops/innocent-i/'
        raw=(out/route.strip('/')/'index.html').read_bytes()
        markup=raw.decode().split('<script>self.__next_f.push',1)[0]
        require(all(f'href="{path}"' in markup for path in ('/letters/innocent_i/35/','/letters/augustine_hippo/181/')), 'Correspondence witnesses')
        pages[route]=('correspondence',raw)
    print(f'{side}: {len(pages)} readers and listings verified; {len(baseline)} routes; {len(nulls)} queued exceptions, zero untracked.')
    if live:
        def fetch(pair):
            host,route=pair;i,expected=pages[route];url='https://'+host+route
            req=urllib.request.Request(url,headers={'Cache-Control':'no-cache','User-Agent':'Roman Letters release check'})
            with urllib.request.urlopen(req,timeout=45) as response:
                data=response.read()
                require(response.status==200 and response.geturl()==url and data==expected,f'HTTPS mismatch {url}')
            return dict(id=i,url=url,status=200,sha256=sha(data))
        with ThreadPoolExecutor(max_workers=4) as pool:
            print(json.dumps(list(pool.map(fetch,[(host,r) for host in ('romanletters.org','scholarly.romanletters.org') for r in pages])),indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--before',action='store_true')
    parser.add_argument('--live',action='store_true')
    args=parser.parse_args()
    verify(args.root.resolve(),args.before,args.live)
