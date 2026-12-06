"""Verify the wave 28 release or its wave 27 baseline, optionally over HTTPS."""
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

import sys
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[2]
sys.path.insert(0,str(HERE.parent/'import_wave28'))
from apply_wave28 import fingerprint, require, sha

DOMAINS = ("romanletters.org", "scholarly.romanletters.org")


def verify(root, before, live):
    out = root / "site/out"
    db = sqlite3.connect((root / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    header,*entries = map(json.loads,gzip.open(HERE / "changes.jsonl.gz"))
    require(fingerprint(db) == header["before" if before else "after"], "Catalogue fingerprint")
    prior = json.loads(gzip.open(HERE.parent / "import_wave27/changes.jsonl.gz").readline())
    queued = set()
    for k, v in prior["queues"].items():
        path = root / k
        require(sha(path.read_bytes()) == v["after"], f"Queue {k}")
        with path.open() as fp:
            queued.update(int(r["id"]) for r in csv.DictReader(fp))
    nulls = {r[0] for r in db.execute("select id from letters where modern_english is null and length(latin_text)>100")}
    require(nulls <= queued, "Unqueued untranslated letters")
    for query in ("select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'",
                  "select count(*) from letters where length(modern_english)<50",
                  "select count(*) from (select modern_english from letters where length(modern_english)>200 group by modern_english having count(*)>2)"):
        require(db.execute(query).fetchone()[0] == 0, query)

    paths = set(gzip.decompress((HERE.parent / "import_wave2/baseline_paths.txt.gz").read_bytes()).decode().splitlines())
    paths.update(f"site/out/letters/symmachus/{n}/index.html" for n in range(9068, 9087))
    paths.update(prior["extra_baseline_paths"])
    paths.update(f"site/out/authors/{slug}/index.html" for slug in ('florentinus-of-jerusalem','chrysocomas-of-aquileia','mark-of-chalcis'))
    paths.update(f"site/out/letters/theodore_studite/{n}/index.html" for n in (496,521))
    actual={str(p.relative_to(root)) for p in out.rglob('index.html')}
    require(paths <= actual and (not before or actual==paths), f'Missing prior paths {paths-actual}')
    added=sorted(actual-paths)
    pages = {}
    def markup(route):
        raw = (out / route.strip("/") / "index.html").read_bytes()
        pages[route] = sha(raw)
        return raw.decode().split("<script>self.__next_f.push", 1)[0]

    browse = {r["id"]: r for r in json.loads((out / "data/letters-index.json").read_bytes())["letters"]}
    require(set(browse) == {r[0] for r in db.execute("select id from letters")}, "Browse coverage")
    sample_ids={12036,12136,9575,9576,9577,9578,9579,9580,14634,17065,18571,18572}
    held={r['id'] for r in header['holds']}
    ids={o['id'] for o in entries if o['table']=='letters'}|held
    sample_ids.update(held)
    coll='venantius_fortunatus'
    listing=markup(f'/letters/{coll}/')
    numbers=[int(n) for n in re.findall(r'href="/letters/venantius_fortunatus/(\d+)/"',listing)]
    require(len(numbers)==(100 if before else 102),'Fortunatus count')
    expected=[9006,9007,9008,9009,9010,9011,9014] if before else [9006,9007,9008,9009,9010,9011,9012,9013,9016]
    require([n for n in numbers if 9006<=n<=9016]==expected,'Fortunatus book IX order')
    for i in sorted(ids):
        if before and i in (18571,18572):
            continue
        r=db.execute("select * from letters where id=?",(i,)).fetchone()
        item=browse[i]
        route=f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        m=markup(route)
        indexed=Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',m,re.S))
        require(indexed==Counter(r[k] for k in ('latin_text','english_text','modern_english') if r[k]),f'Index {route}')
        rendered=[" ".join(html.unescape(re.sub(r"<[^>]+>","",t.replace("</p>"," ").replace("<br>"," "))).split()) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',m,re.S)]
        require(rendered==[" ".join(r[k].split()) for k in ('modern_english','latin_text') if r[k]],f'Rendered witness {route}')
        if i not in sample_ids:
            del pages[route]
        if r['collection']==coll and r['letter_number'] in expected[1:]:
            pos=numbers.index(r['letter_number'])
            nav=re.search(r'<nav class="mt-16[^>]*>(.*?)</nav>',m,re.S)[1]
            for step,label in ((-1,'Previous'),(1,'Next')):
                if 0<=pos+step<len(numbers):
                    require(re.search(r'href="/letters/venantius_fortunatus/'+str(numbers[pos+step])+r'/"[^>]*>.*?'+label,nav,re.S), f'Navigation {route}')
        if i==17065:
            target="Sophronius" if before else "Nilus"
            require(item['r'].startswith(target) and target+' (correspondent of Isidore of Pelusium)' in m, 'Catalogue recipient')
    isidore='/letters/isidore_pelusium/new-500/'
    for person in ('nilus','sophronius'):
        m=markup(f'/authors/{person}-correspondent-of-isidore-of-pelusium/')
        require((f'href="{isidore}"' in m)==((person=='sophronius') if before else (person=='nilus')),'Recipient profile '+person)
    if not before:
        for name,n in [('baudoaldus',9008),('sidonius-of-mainz',9009)]:
            m=markup(f'/authors/{name}/')
            require(f'href="/letters/{coll}/{n}/"' in m,'New bishop profile')
        require('url=/letters/venantius_fortunatus/9016/' in markup('/letters/venantius_fortunatus/9014/'),'Historical IX.16 redirect')
    db.close()

    def fetch(pair):
        host, route = pair
        url = "https://" + host + route
        req = urllib.request.Request(url, headers={"Cache-Control": "no-cache", "User-Agent": "Roman Letters release check"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            actual = sha(resp.read())
            require(resp.status == 200 and resp.geturl() == url and actual == pages[route], f"HTTPS mismatch {url}")
            return dict(url=url, status=resp.status, sha256=actual)

    checks = []
    if live:
        with ThreadPoolExecutor(max_workers=4) as pool:
            checks = list(pool.map(fetch, [(h, r) for h in DOMAINS for r in pages]))
    return dict(routes=len(actual), added=added, local_readers=len(ids)-(2 if before else 0), checked_pages=pages, queued_exceptions=len(nulls), untracked=0, live=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(args.root.resolve(), args.before, args.live), indent=2))
