"""Check wave 11 in SQLite, the static reader and optionally both live sites."""

import argparse
from collections import Counter
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave11 import HERE, ROOT, digest, fingerprint, journal, require, sha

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
    held=set(map(int,header["held"]))
    require(len(imported)==106 and len(held)==29 and not imported & held,"Audited scope")
    for e in entries:
        i=e["id"]
        row=rows[i]
        evidence=e["evidence"]
        require(route(i)==evidence["route"] and digest(row["latin_text"])==e["old_value_sha256"]["latin_text"],
                f"Original or route L{i}")
        for k in evidence["target_fields"]:
            require(digest(row[k])==evidence["output_sha256"],f"Imported English L{i} {k}")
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
        if "english_text" in evidence["target_fields"]:
            require("AI-assisted translation" in markup, f"New English attribution L{i}")
    relations=header["prior_relinks"]
    require({r["number"]:r["status"] for r in relations}=={16:"identified",27:"held",28:"held",30:"held"},"Relink dispositions")
    origin = path(674).read_text().split("<script>self.__next_f.push",1)[0]
    require(f'href="{route(675)}"' in origin and "Read Gregory XI.33 in English." in origin
            and rows[675]["latin_text"] is None and 675 in imported, "Gregory fragment identification")
    require(held=={559,599,739,792,802,6491,6511,6615,6616,762,772,781,793,806,1194,1207,409,421,442,569,624,635,640,666,672,687,731,737,60},
            "Audit and source holds")
    require("W. R. W. Stephens" in path(7206).read_text() and rows[7206]["modern_english"] is None, "Chrysostom witness")
    print(f"{len(current)} directory indexes. Verified 106 updated English fields, four project English tab attributions and the Gregory XI.33 reference.")
    receipts = []
    if live:
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in (374,664,674,675,760,895,1088,1243,4741,13142,7206,14893,14894,14898,6491,6615,60,454,17541):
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
                receipts.append({"id": i, "url": url, "sha256": sha(data)})
        print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    verify(parser.parse_args().live)
