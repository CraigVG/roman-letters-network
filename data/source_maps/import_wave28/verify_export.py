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

from apply_wave28 import HERE, ROOT, fingerprint, require, sha

THEODORE = "theodore_studite"
NEW_PEOPLE = {"florentinus-of-jerusalem": [4, 5], "chrysocomas-of-aquileia": [9], "mark-of-chalcis": [17]}
DOMAINS = ("romanletters.org", "scholarly.romanletters.org")


def verify(root, before, live):
    out = root / "site/out"
    db = sqlite3.connect((root / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    header = json.loads(gzip.open(HERE / "changes.jsonl.gz").readline())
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
    if not before:
        paths.update(f"site/out/authors/{slug}/index.html" for slug in NEW_PEOPLE)
        paths.update(f"site/out/letters/{THEODORE}/{n}/index.html" for n in (496, 521))
    require(paths == {str(p.relative_to(root)) for p in out.rglob("index.html")}, "Route inventory")

    pages = {}
    def markup(route):
        raw = (out / route.strip("/") / "index.html").read_bytes()
        pages[route] = sha(raw)
        return raw.decode().split("<script>self.__next_f.push", 1)[0]

    browse = {r["id"]: r for r in json.loads((out / "data/letters-index.json").read_bytes())["letters"]}
    require(set(browse) == {r[0] for r in db.execute("select id from letters")}, "Browse coverage")
    expected_order = [r[0] for r in db.execute("select letter_number from letters where collection=? order by book,letter_number", (THEODORE,))]
    collection = markup(f"/letters/{THEODORE}/")
    listed = [int(n) for n in re.findall(f'href="/letters/{THEODORE}/(\\d+)/"', collection)]
    require(listed == expected_order, "Theodore collection order")
    require(len(listed) == (555 if before else 557), "Theodore collection count")

    for coll, numbers in [(THEODORE, [41, 495, 496, 497, 520, 521, 522]), ("jerome", [4, 5, 9, 17, 68])]:
        for n in numbers:
            if before and coll == THEODORE and n in (496, 521):
                continue
            row = db.execute("""select l.*,coalesce(l.addressed_to,r.name) as display from letters l
                              left join authors r on r.id=l.recipient_id where collection=? and letter_number=?""", (coll, n)).fetchone()
            route = f"/letters/{coll}/{n}/"
            m = markup(route)
            indexed = Counter(html.unescape(s) for s in re.findall(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', m, re.S))
            require(indexed == Counter(row[k] for k in ("modern_english", "latin_text", "english_text") if row[k]), f"Complete texts {route}")
            paragraphs = re.findall(r'<div class="prose-letter">(.*?)</div>', m, re.S)
            visible = [" ".join(html.unescape(re.sub(r"<[^>]+>", "", t.replace("</p>", " ").replace("<br>", " "))).split()) for t in paragraphs]
            require(visible == [" ".join(row[k].split()) for k in ("modern_english", "latin_text") if row[k]], f"Visible texts {route}")
            display = re.search(r'→</span><strong[^>]*>(.*?)</strong>', m, re.S)
            require(display and html.unescape(display[1]) == row["display"], f"Recipient {route}")
            require(browse[row["id"]]["n"] == n, f"Browse record {route}")
            if coll == THEODORE:
                nav = re.search(r'<nav class="mt-16[^>]*>(.*?)</nav>', m, re.S)[1]
                links = re.findall(f'<a[^>]*href="/letters/{THEODORE}/(\\d+)/"[^>]*>(.*?)</a>', nav, re.S)
                idx = listed.index(n)
                for step, label in ((-1, "Previous"), (1, "Next")):
                    require(any(int(k) == listed[idx+step] and label in body for k, body in links), f"{label} {route}")
            if coll == THEODORE and n in (496, 521):
                for key in ("source_url", "scan_url"):
                    require(f'href="{html.escape(row[key])}"' in m, f"{key} {route}")
    if not before:
        for slug, numbers in NEW_PEOPLE.items():
            m = markup(f"/authors/{slug}/")
            links = {int(k) for k in re.findall(r'href="/letters/jerome/(\d+)/"', m)}
            require(links == set(numbers), f"Jerome letters on {slug} profile")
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
    return dict(routes=len(paths), checked_pages=pages, queued_exceptions=len(nulls), untracked=0, live=checks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=ROOT)
    parser.add_argument("--before", action="store_true")
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    print(json.dumps(verify(args.root.resolve(), args.before, args.live), indent=2))
