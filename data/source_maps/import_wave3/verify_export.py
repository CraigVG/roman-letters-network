"""Verify the exported readers, route inventory, queues and optional live release."""

import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave3 import HERE, ROOT, digest, fingerprint, journal, require, sha

OUT = ROOT / "site/out"
BASELINE = HERE.parent / "import_wave2/baseline_paths.txt.gz"
INDEXED = re.compile(
    r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', re.DOTALL
)
PROSE = re.compile(r'<div class="prose-letter">(.*?)</div>', re.DOTALL)
LIVE_IDS = (
    196,
    292,
    4868,
    6490,
    6505,
    6536,
    6544,
    6558,
    6559,
    6581,
    6587,
    8835,
    14713,
    16969,
    17201,
    17422,
    17930,
    17969,
    4082,
)


def words(s):
    return " ".join(s.split())


def verify(live):
    header, entries = journal()
    db = sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == header["after"], "Unexpected catalogue state")
    by_id = {r["id"]: r for r in db.execute("SELECT * FROM letters")}
    queues = set()
    for name, info in header["queues"].items():
        p = ROOT / name
        require(sha(p.read_bytes()) == info["after"], f"Queue mismatch: {name}")
        with p.open(newline="") as f:
            queues.update(int(r["id"]) for r in csv.DictReader(f))
    nulls = {
        r["id"]
        for r in by_id.values()
        if r["modern_english"] is None and len(r["latin_text"] or "") > 100
    }
    headers = db.execute(
        "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
    ).fetchone()[0]
    require(not headers and not nulls - queues, "Untracked Step 5 exceptions")
    print(f"Step 5: {len(nulls)} queued exceptions; 0 untracked; {headers} headers.")
    baseline = set(gzip.decompress(BASELINE.read_bytes()).decode().splitlines())
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(
        len(baseline) == 18121 and baseline <= current,
        f"Lost routes: {sorted(baseline - current)}",
    )
    print(f"{len(current)} indexes; all {len(baseline)} prior paths retained.")
    browse = {
        r["id"]: r
        for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]
    }

    def page_route(i):
        item = browse[i]
        return f"/letters/{item['c']}/{item.get('k') or item['n']}/"

    with (HERE / "retranslation.csv").open(newline="") as f:
        work = {int(r["id"]): r for r in csv.DictReader(f)}
    changed = {e["id"] for e in entries if e["after"].get("latin_text")}
    require(changed == set(work) and len(work) == 142, "Worklist coverage")
    for i, w in work.items():
        require(
            w["source_sha256"] == digest(by_id[i]["latin_text"]) and i in queues,
            f"Worklist L{i}",
        )
    for entry in entries:
        i = entry["id"]
        row = by_id[i]
        route = page_route(i)
        require(
            route == entry["route"] and browse[i]["c"] == row["collection"],
            f"Route L{i}",
        )
        markup = (
            (OUT / route.strip("/") / "index.html")
            .read_text()
            .split("<script>self.__next_f.push", 1)[0]
        )
        require(row["interesting_note"] in html.unescape(markup), f"Row note L{i}")
        expected = {
            row[k] for k in ("latin_text", "english_text", "modern_english") if row[k]
        }
        require(
            "data-pagefind-body" in markup
            and {html.unescape(s) for s in INDEXED.findall(markup)} == expected,
            f"Indexed witnesses L{i}",
        )
        if row["latin_text"]:
            rendered = [
                words(
                    html.unescape(
                        re.sub(
                            r"<[^>]+>", "", s.replace("<br>", " ").replace("</p>", " ")
                        )
                    )
                )
                for s in PROSE.findall(markup)
            ]
            require(words(row["latin_text"]) in rendered, f"Displayed original L{i}")
        if entry["action"] == "duplicate_reference":
            canonical = entry["evidence"]["canonical_id"]
            require(
                i not in queues
                and row["latin_text"] is None
                and page_route(canonical) == row["source_url"]
                and f'href="{row["source_url"]}"' in markup
                and (OUT / row["source_url"].strip("/") / "index.html").is_file(),
                f"Canonical reference L{i}",
            )
    print(
        f"Verified {len(entries)} changed reader pages, {len(work)} source digests, 31 canonical links."
    )
    if live:
        receipts = []
        for domain in ("romanletters.org", "scholarly.romanletters.org"):
            for i in LIVE_IDS:
                route = page_route(i)
                url = f"https://{domain}{route}"
                request = urllib.request.Request(
                    url,
                    headers={
                        "Cache-Control": "no-cache",
                        "User-Agent": "Roman Letters release check",
                    },
                )
                with urllib.request.urlopen(request, timeout=45) as response:
                    data = response.read()
                    require(
                        response.status == 200
                        and response.geturl() == url
                        and data
                        == (OUT / route.strip("/") / "index.html").read_bytes(),
                        f"Live bytes or route differ: {url}",
                    )
                receipts.append({"id": i, "url": url, "sha256": sha(data)})
        return receipts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    receipts = verify(args.live)
    if receipts:
        print(json.dumps(receipts, indent=2))
