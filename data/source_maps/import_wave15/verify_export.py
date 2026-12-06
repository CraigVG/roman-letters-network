"""Check the English reader, search text, older witnesses and live export bytes."""
import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor

from apply_wave15 import HERE, ROOT, digest, fingerprint, journal, require, sha


def plain(markup):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',markup.replace('</p>',' ').replace('<br>',' '))).split())


def verify(root, before, live, packet=HERE):
    h, entries = journal(packet)
    db = sqlite3.connect((root/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory = sqlite3.Row
    side = 'before' if before else 'after'
    require(fingerprint(db)==h[side],f'Catalogue mismatch {side}')
    out = root/'site/out'
    browse = {r['id']:r for r in json.loads((out/'data/letters-index.json').read_bytes())['letters']}
    rows = {r['id']:r for r in db.execute('select * from letters')}
    require(set(browse)==set(rows),'Browse coverage')
    queued = set()
    for name,q in h['queues'].items():
        path = root/name
        require(sha(path.read_bytes())==q[side],f'Queue drift {name}')
        with path.open(newline='') as f:
            queued.update(int(r['id']) for r in csv.DictReader(f))
    nulls = {i for i,r in rows.items() if r['modern_english'] is None and len(r['latin_text'] or '')>100}
    require(not (nulls-queued),'Untracked translation exception')
    for stmt in ("select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'",
                 'select count(*) from letters where length(modern_english)<50',
                 'select count(*) from (select modern_english from letters where length(modern_english)>200 group by modern_english having count(*)>2)'):
        require(db.execute(stmt).fetchone()[0]==0,'Corpus verification')
    baseline = set(gzip.decompress((HERE.parent/'import_wave2/baseline_paths.txt.gz').read_bytes()).decode().splitlines())
    baseline.update(f'site/out/letters/symmachus/{n}/index.html' for n in range(9068,9087))
    require(len(baseline)==18140,'Historical route baseline')
    baseline.update(h.get('extra_baseline_paths', []))
    require(baseline=={str(p.relative_to(root)) for p in out.rglob('index.html')},'Route coverage')
    urls, texts = {}, {}
    changes = {e['id']:e for e in entries}
    for i in sorted(set(changes)|set(h['excluded'])):
        row, item = rows[i], browse[i]
        require(item['c']==row['collection'] and item['n']==row['letter_number'],f'Browse identity L{i}')
        route = f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        for key, checksum in h.get('retained_hashes', {}).get(str(i), {}).items():
            require(digest(row[key])==checksum,f'Retained witness L{i}/{key}')
        if i in changes:
            e = changes[i]
            require(route==e['evidence']['route'] and e[side]['modern_english']==row['modern_english'],f'English L{i}')
            for field in ['latin_text','english_text']:
                expected_hash = digest(e[side][field]) if field in e[side] else e['old_value_sha256'][field]
                require(digest(row[field])==expected_hash,f'Witness L{i}')
        raw = (out/route.strip('/')/'index.html').read_bytes()
        markup = raw.decode().split('<script>self.__next_f.push',1)[0]
        expected = Counter(row[k] for k in ('latin_text','modern_english','english_text') if row[k])
        indexed = Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',markup,re.S))
        rendered = [plain(t) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',markup,re.S)]
        require(indexed==expected and 'data-pagefind-body' in markup,f'Indexed witnesses L{i}')
        require(rendered==[' '.join(row[k].split()) for k in ['modern_english','latin_text'] if row[k]],f'Rendered witnesses L{i}')
        urls[i], texts[i] = route, raw
    print(f'{side}: {len(changes)} imported readers and {len(h["excluded"])} exclusions verified; {len(baseline)} routes; {len(nulls)} queued exceptions, zero untracked.')
    if live:
        def fetch(pair):
            host,i=pair
            url='https://'+host+urls[i]
            req=urllib.request.Request(url,headers={'Cache-Control':'no-cache','User-Agent':'Roman Letters release check'})
            with urllib.request.urlopen(req,timeout=40) as response:
                data=response.read()
                require(response.status==200 and response.geturl()==url and data==texts[i], f'HTTPS mismatch {url}')
            return dict(id=i,url=url,status=200,sha256=sha(data))
        with ThreadPoolExecutor(max_workers=4) as pool:
            print(json.dumps(list(pool.map(fetch,[(host,i) for host in ('romanletters.org','scholarly.romanletters.org') for i in urls])),indent=2))


if __name__=='__main__':
    from pathlib import Path
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=ROOT)
    parser.add_argument('--before',action='store_true')
    parser.add_argument('--live',action='store_true')
    parser.add_argument("--packet",type=Path,default=HERE,help="Journal directory (defaults to wave 15)")
    args=parser.parse_args()
    verify(args.root.resolve(),args.before,args.live,args.packet)
