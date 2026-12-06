"""Check wave 10 in SQLite, the static reader and optionally both live sites."""

import argparse
from collections import Counter
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave10 import HERE, ROOT, digest, fingerprint, journal, require, sha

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
    require(len(imported)==104 and len(held)==146 and not imported & held,"Audited scope")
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
    supplements = {6411:"julian-8-wright-notes.txt",7457:"pliny-7457-appendices.txt",7538:"pliny-7538-appendices.txt"}
    require(set(supplements.values())==set(header["archives"]), "Archive inventory")
    for i,name in supplements.items():
        require(f'href="/data/{name}"' in path(i).read_text() and
                sha((OUT/"data"/name).read_bytes())==header["archives"][name], f"Supplement L{i}")
    require({r["number"] for r in header["relinks"] if r["status"]=="held"}=={16,27,28,30}, "Dependency holds")
    print(f"{len(current)} directory indexes. Verified 104 text repairs, 107 English fields and all three linked supplements.")
    receipts = []
    if live:
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in (373,937,4622,6411,6412,6567,7457,7538,13470,14619,14870,454,675,17541,60):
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
            for i,name in supplements.items():
                url="https://"+host+"/data/"+name
                with urllib.request.urlopen(url,timeout=35) as response:
                    data=response.read()
                    require(response.status==200 and response.geturl()==url and sha(data)==header["archives"][name],
                            f"Live supplement {url}")
                receipts.append({"id":i,"url":url,"sha256":sha(data),"type":"supplement"})
        print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    verify(parser.parse_args().live)
