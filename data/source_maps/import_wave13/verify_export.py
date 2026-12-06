"""Verify the catalogue, references, rendered witnesses and optionally both published sites."""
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

from apply_wave13 import HERE, ROOT, fingerprint, journal, require, sha

OUT = ROOT/'site/out'
HOSTS = ('romanletters.org', 'scholarly.romanletters.org')


def plain(text):
    return ' '.join(html.unescape(re.sub('<[^>]+>','',text.replace('</p>',' ').replace('<br>',' '))).split())


def verify(live):
    h, entries = journal()
    db = sqlite3.connect((ROOT/'data/roman_letters.db').as_uri()+'?mode=ro',uri=True)
    db.row_factory = sqlite3.Row
    require(fingerprint(db)==h['after'],'Catalogue fingerprint')
    records = {e['id'] for e in entries if e['table']=='letters'} | {5425}
    require(len(records)==23,'Reader scope')
    browse = {r['id']:r for r in json.loads((OUT/'data/letters-index.json').read_bytes())['letters']}
    letters = {r['id']:r for r in db.execute('select * from letters')}
    require(set(browse)==set(letters),'Browse catalogue coverage')
    queue = set()
    for name, checksum in h['queues'].items():
        path = ROOT/name
        require(sha(path.read_bytes()) == checksum, f'Queue mismatch {name}')
        with path.open(newline='') as f:
            queue.update(int(r['id']) for r in csv.DictReader(f))
    nulls = {i for i,r in letters.items() if r['modern_english'] is None and len(r['latin_text'] or '')>100}
    require(not(nulls-queue),'Untracked source with missing translation')
    require(db.execute("select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'").fetchone()[0]==0,'Headers')
    routes = {str(p.relative_to(ROOT)) for p in OUT.rglob('index.html')}
    baseline = gzip.decompress((HERE.parent/'import_wave2/baseline_paths.txt.gz').read_bytes()).decode().splitlines()
    require(len(baseline)==18121 and set(baseline)<=routes,'Historical routes')
    texts, urls = {}, {}
    for i in sorted(records):
        row, index = letters[i], browse[i]
        n = row['letter_number']
        route = f'/letters/symmachus/{n}/'
        require(index['n']==n and index['c']=='symmachus' and not index.get('k'), f'Browse route L{i}')
        raw = (OUT/route.strip('/')/'index.html').read_bytes()
        markup = raw.decode().split('<script>self.__next_f.push',1)[0]
        require('data-pagefind-body' in markup, f'Missing reader L{i}')
        if i==5438:
            hrefs = re.findall(r'href="([^"]+)"',markup)
            require(row['source_url'] in hrefs and 'qui ob rem' in markup and
                    all(f'/letters/symmachus/{k}/' in hrefs for k in [9026,9028,*range(9068,9087)]) and
                    'prose-letter' not in markup, 'Composite reference destinations')
        else:
            indexed = Counter(html.unescape(t) for t in re.findall(
                r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',markup,re.S))
            expected = [row[k] for k in ['modern_english','latin_text']]
            require(Counter(expected)==indexed, f'Pagefind witnesses L{i}')
            rendered = [plain(t) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',markup,re.S)]
            require(rendered==[' '.join(t.split()) for t in expected], f'Rendered witnesses L{i}')
            if i==5425:
                require(markup.count('id="symmachus-ix-27"')==1 and
                        '<p id="symmachus-ix-27">Silentium circa te meum nullo iure culpabis' in markup,
                        'IX.27 destination anchor')
            if 9068<=n<=9086:
                require(row['recipient_id'] is None and row['addressed_to']=='Unknown (unnamed in Seeck)' and
                        row['addressed_to'] in markup and f'IX.{n-9000}' in markup and
                        row['source_url'] in markup and 'AI-assisted translation' in markup, f'Attribution L{i}')
        urls[i], texts[i] = route, raw
    print(f'{len(records)} readers verified, {len(routes)} directory indexes, {len(nulls)} queued missing translations, zero untracked and zero headers.')
    if live:
        def read(pair):
            host,i = pair
            url = 'https://'+host+urls[i]
            with urllib.request.urlopen(urllib.request.Request(url,headers={'Cache-Control':'no-cache'}),timeout=40) as response:
                data = response.read()
                require(response.status==200 and response.geturl()==url and data==texts[i], f'HTTPS mismatch {url}')
            return dict(id=i,url=url,status=200,sha256=sha(data))
        with ThreadPoolExecutor(max_workers=4) as pool:
            results = list(pool.map(read,[(host,i) for host in HOSTS for i in sorted(records)]))
        print(json.dumps(results,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true')
    verify(parser.parse_args().live)
