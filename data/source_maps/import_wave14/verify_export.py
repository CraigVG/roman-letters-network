"""Check wave 14 in SQLite, the static reader and optionally both live sites."""

import argparse
from collections import Counter
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave14 import HERE, ROOT, digest, fingerprint, journal, require, sha

OUT = ROOT / "site/out"



def verify(live=False):
    header, entries = journal()
    db = sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == header["after"], "Unexpected catalogue")
    rows = {r["id"]: r for r in db.execute("SELECT * FROM letters")}
    browse = {
        r["id"]: r
        for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]
    }

    def route(i):
        item = browse[i]
        require(
            item["c"] == rows[i]["collection"]
            and item["n"] == rows[i]["letter_number"],
            f"Browse L{i}",
        )
        return f"/letters/{item['c']}/{item.get('k') or item['n']}/"

    def path(i):
        return OUT / route(i).strip("/") / "index.html"

    queues = set()
    for name, info in header["queues"].items():
        require(
            sha((ROOT / name).read_bytes()) == info["after"], f"Queue drift: {name}"
        )
        with (ROOT / name).open(newline="") as f:
            queues.update(int(r["id"]) for r in csv.DictReader(f))
    nulls = {
        i
        for i, r in rows.items()
        if r["modern_english"] is None and len(r["latin_text"] or "") > 100
    }
    errors = db.execute(
        "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
    ).fetchone()[0]
    require(not nulls - queues and not errors, "Step 5 untracked exceptions or headers")
    print(f"Step 5: {len(nulls)} queued exceptions, zero untracked and zero headers.")
    baseline = set(
        gzip.decompress(
            (HERE.parent / "import_wave2/baseline_paths.txt.gz").read_bytes()
        )
        .decode()
        .splitlines()
    )
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(
        len(baseline) == 18121 and baseline <= current,
        f"Missing historical routes: {sorted(baseline - current)}",
    )
    imported = {e["id"] for e in entries}
    require(len(imported) + len(header["held"]) == 6, "Round-three scope")
    passages = {}
    for e in entries:
        i=e["id"]
        row=rows[i]
        evidence=e["evidence"]
        require(route(i)==evidence["route"] and digest(row["latin_text"])==e["old_value_sha256"]["latin_text"],
                f"Original or route L{i}")
        require(digest(row["modern_english"]) == evidence["output_sha256"] and
                digest(row["english_text"]) == e["old_value_sha256"]["english_text"], f"English fields L{i}")
        passages[i] = [r["new"] for r in evidence["substitutions"]]
        markup = path(i).read_bytes().decode("utf-8").split("<script>self.__next_f.push", 1)[0]
        expected = Counter(
            row[k] for k in ("latin_text", "modern_english", "english_text") if row[k]
        )
        indexed = Counter(
            html.unescape(s)
            for s in re.findall(
                r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',
                markup,
                re.S,
            )
        )
        require(
            expected == indexed and "data-pagefind-body" in markup,
            f"Indexed texts L{i}",
        )
        rendered = [
            " ".join(
                html.unescape(
                    re.sub(
                        r"<[^>]+>", "", s.replace("</p>", " ").replace("<br>", " ")
                    )
                ).split()
            )
            for s in re.findall(
                r'<div class="prose-letter">(.*?)</div>', markup, re.S
            )
        ]
        require(
            rendered
            == [" ".join(s.split()) for s in (row["modern_english"] or row["english_text"], row["latin_text"]) if s],
            f"Rendered texts L{i}",
        )
        require(all(" ".join(p.split()) in rendered[0] for p in passages[i]), f"Corrected reader text L{i}")
    print(f"{len(current)} directory indexes. Verified {len(imported)} readers and {sum(map(len,passages.values()))} substitutions.")
    receipts = []
    if live:
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in sorted(imported):
                url = "https://" + host + route(i)
                req = urllib.request.Request(
                    url,
                    headers={
                        "Cache-Control": "no-cache",
                        "User-Agent": "Roman Letters release check",
                    },
                )
                with urllib.request.urlopen(req, timeout=35) as response:
                    data = response.read()
                    require(
                        response.status == 200
                        and response.geturl() == url
                        and data == path(i).read_bytes(),
                        f"Live mismatch {url}",
                    )
                receipt={"id":i,"url":url,"sha256":sha(data)}
                body=data.decode("utf-8").split("<script>self.__next_f.push",1)[0]
                first=re.search(r'<div class="prose-letter">(.*?)</div>',body,re.S)
                require(first is not None, f"Missing English reader {url}")
                visible=" ".join(html.unescape(re.sub(r"<[^>]+>","",first[1].replace("</p>"," ").replace("<br>"," "))).split())
                require(all(" ".join(p.split()) in visible for p in passages[i]), f"Live corrected passages {url}")
                receipt["checked_passages"]=passages[i]
                receipts.append(receipt)
        print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    verify(parser.parse_args().live)
