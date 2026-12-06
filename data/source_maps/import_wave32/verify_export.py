"""Verify full rendered and indexed witnesses for the wave 32 Ennodius and Chrysostom release."""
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


def verify(root, before, live, packet=HERE):
    out = root / "site/out"
    db = sqlite3.connect((root / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    header,*entries = map(json.loads,gzip.open(packet / "changes.jsonl.gz"))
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
    paths.update(json.loads((HERE.parent/'import_wave29/deployment.json').read_bytes())['route_additions'])
    paths.update(json.loads((HERE.parent/'import_wave31/deployment.json').read_bytes())['route_additions'])
    actual={str(p.relative_to(root)) for p in out.rglob('index.html')}
    require(paths == actual, f'Missing prior paths {paths-actual}')
    added=sorted(actual-paths)
    pages = {}
    def markup(route):
        raw = (out / route.strip("/") / "index.html").read_bytes()
        pages[route] = sha(raw)
        return raw.decode().split("<script>self.__next_f.push", 1)[0]

    browse = {r["id"]: r for r in json.loads((out / "data/letters-index.json").read_bytes())["letters"]}
    require(set(browse) == {r[0] for r in db.execute("select id from letters")}, "Browse coverage")
    changed={entry['id'] for entry in entries}
    held={item['id'] for item in header['held']}
    require(len(changed)==217 and not held,'Wave 32 coverage')
    ids=changed | held
    sample={3024,3048,3147,3148,3277,3278,15081}
    live_pages={}
    for i in sorted(ids):
        r=db.execute("select * from letters where id=?",(i,)).fetchone()
        item=browse[i]
        route=f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        m=markup(route)
        indexed=Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',m,re.S))
        require(indexed==Counter(r[k] for k in ('latin_text','english_text','modern_english') if r[k]),f'Index {route}')
        rendered=[" ".join(html.unescape(re.sub(r"<[^>]+>","",t.replace("</p>"," ").replace("<br>"," "))).split()) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',m,re.S)]
        require(rendered==[" ".join(r[k].split()) for k in ('modern_english','latin_text') if r[k]],f'Rendered witness {route}')
        collection='chrysostom' if i==15081 else 'ennodius_pavia'
        require(item['c']==r['collection']==collection and item['n']==r['letter_number'], f'Identity L{i}')
        if i in sample: live_pages[route]=pages[route]
    require(len(live_pages)==7, 'Live sample coverage')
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
            checks = list(pool.map(fetch, [(h, r) for h in DOMAINS for r in live_pages]))
    return dict(routes=len(actual), added=added, local_readers=len(ids), checked_pages=live_pages, queued_exceptions=len(nulls), untracked=0, live=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--packet",type=Path,default=HERE)
    args = parser.parse_args()
    print(json.dumps(verify(args.root.resolve(), args.before, args.live, args.packet), indent=2))
