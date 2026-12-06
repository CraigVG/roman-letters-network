"""Verify full rendered and indexed witnesses for the Hormisdas split release."""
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
    actual={str(p.relative_to(root)) for p in out.rglob('index.html')}
    require(paths <= actual, f'Missing prior paths {paths-actual}')
    units=header['units']
    expected_paths={f"site/out/letters/hormisdas/{key}/index.html" for u in units for key in (u['slug'],u['number'])}
    if before:
        require(actual==paths, 'Unexpected route in baseline')
    else:
        require(expected_paths <= actual-paths, 'Missing new reader or alias')
        for path in actual-paths-expected_paths:
            require(path.startswith(('site/out/authors/','site/out/correspondence/')), f'Unexpected route {path}')
            content=(root/path).read_text().split('<script>self.__next_f.push',1)[0]
            require(any(f'/letters/hormisdas/{u["slug"]}/' in content for u in units), f'Unrelated new route {path}')
    added=sorted(actual-paths)
    pages = {}
    def markup(route):
        raw = (out / route.strip("/") / "index.html").read_bytes()
        pages[route] = sha(raw)
        return raw.decode().split("<script>self.__next_f.push", 1)[0]

    for path in added:
        if path.startswith('site/out/correspondence/'):
            markup('/'+path.removeprefix('site/out/').removesuffix('index.html'))
    browse = {r["id"]: r for r in json.loads((out / "data/letters-index.json").read_bytes())["letters"]}
    require(set(browse) == {r[0] for r in db.execute("select id from letters")}, "Browse coverage")
    ids={u['host'] for u in units}|{6108,6235}
    if not before:
        ids.update(u['new_id'] for u in units)
    for i in sorted(ids):
        r=db.execute("select * from letters where id=?",(i,)).fetchone()
        item=browse[i]
        route=f"/letters/{item['c']}/{item.get('k') or item['n']}/"
        m=markup(route)
        indexed=Counter(html.unescape(t) for t in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',m,re.S))
        require(indexed==Counter(r[k] for k in ('latin_text','english_text','modern_english') if r[k]),f'Index {route}')
        rendered=[" ".join(html.unescape(re.sub(r"<[^>]+>","",t.replace("</p>"," ").replace("<br>"," "))).split()) for t in re.findall(r'<div class="prose-letter">(.*?)</div>',m,re.S)]
        require(rendered==[" ".join(r[k].split()) for k in ('modern_english','latin_text') if r[k]],f'Rendered witness {route}')
        require(r['collection']==item['c']=='hormisdas' and item['n']==r['letter_number'],f'Identity L{i}')
        if not before and i in {u['new_id'] for u in units}:
            require(item['k']==r['route_slug'] and item['r']==(r['addressed_to'] or db.execute('select name from authors where id=?',(r['recipient_id'],)).fetchone()[0]),f'Browse record L{i}')
    listing=markup('/letters/hormisdas/')
    if not before:
        ordered=sorted(db.execute("select ref_id,coalesce(route_slug,letter_number) as segment from letters where collection='hormisdas'"),key=lambda r:(r['ref_id'].split('.')[-2],int(r['ref_id'].split('.')[-1])))
        expected=[f'/letters/hormisdas/{r["segment"]}/' for r in ordered]
        hrefs=re.findall(r'href="(/letters/hormisdas/[^/"]+/)"',listing)
        require(hrefs==expected, 'Edition order or incomplete collection listing')
        for u in units:
            first=f"/letters/hormisdas/{u['host_route']}/"
            second=f"/letters/hormisdas/{u['slug']}/"
            alias=f"/letters/hormisdas/{u['number']}/"
            require(expected.index(second)==expected.index(first)+1, f'Edition pair {second}')
            for route,label in ((first,u['first']),(second,u['second'])):
                m=markup(route)
                require(label in m,f'Missing edition label {route}')
                nav=re.search(r'<nav class="mt-16[^"]*">(.*?)</nav>',m,re.S)[1]
                links=re.findall(r'href="(/letters/hormisdas/[^/"]+/)"',nav)
                j=expected.index(route)
                require(links==expected[max(j-1,0):j]+expected[j+1:j+2], f'Adjacent readers {route}')
            redirect=markup(alias)
            require(f'<link rel="canonical" href="{second}">' in redirect and f'content="0;url={second}"' in redirect and f'<a href="{second}">' in redirect,f'Alias {alias}')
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
    return dict(routes=len(actual), added=added, local_readers=len(ids), checked_pages=pages, queued_exceptions=len(nulls), untracked=0, live=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--packet",type=Path,default=HERE)
    args = parser.parse_args()
    print(json.dumps(verify(args.root.resolve(), args.before, args.live, args.packet), indent=2))
