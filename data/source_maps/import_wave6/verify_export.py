"""Verify all changed tabs, held rows and routes. Optionally verify both public exports."""

import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request
from collections import Counter

from apply_wave6 import HERE, ROOT, digest, fingerprint, journal, require, sha

OUT = ROOT / "site/out"
LIVE_IDS = (12112, 13183, 13317, 4657, 7470, 7687, 13302, 6423, 6425, 6458, 417, 736)


def verify(live):
    h, entries = journal()
    db = sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    )
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == h["after"], "Catalogue fingerprint")
    rows = {r["id"]: r for r in db.execute("select * from letters")}
    browse = {
        r["id"]: r
        for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]
    }

    def route(i):
        b = browse[i]
        require(
            b["c"] == rows[i]["collection"] and b["n"] == rows[i]["letter_number"],
            f"Browse L{i}",
        )
        return f"/letters/{b['c']}/{b.get('k') or b['n']}/"

    queues = set()
    for name, info in h["queues"].items():
        require(sha((ROOT / name).read_bytes()) == info["after"], f"Queue {name}")
        with (ROOT / name).open(newline="") as f:
            queues.update(int(r["id"]) for r in csv.DictReader(f))
    nulls = {
        i
        for i, r in rows.items()
        if r["modern_english"] is None and len(r["latin_text"] or "") > 100
    }
    headers = db.execute(
        "select count(*) from letters where modern_english like 'From:%' or modern_english like '**From:**%'"
    ).fetchone()[0]
    require(not nulls - queues and not headers, "Step 5 exceptions")
    baseline = set(
        gzip.decompress(
            (HERE.parent / "import_wave2/baseline_paths.txt.gz").read_bytes()
        )
        .decode()
        .splitlines()
    )
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(len(baseline) == 18121 and baseline <= current, "Missing historical route")
    require(not h["holds"] and len(entries) == 61, "Wave scope")
    old = {e["id"]: e for e in entries}
    for i in {int(r["id"]) for r in h["skips"]}:
        require(i not in old, f"Skipped L{i} modified")
    counts = Counter()
    for e in entries:
        i = e["id"]
        ev = e["evidence"]
        r = rows[i]
        if i != 13317:
            require(ev["route"] == route(i), f"Packet route L{i}")
            for k in ev["target_fields"]:
                require(
                    digest(r[k]) == ev["published_sha256"], f"Published digest {k} L{i}"
                )
                counts[k] += 1
        else:
            require(
                r["english_text"]
                == old[13183]["before"]["english_text"].replace(
                    "(Fam. VI, 1)", "(Fam. XI, 1)", 1
                ),
                "Transferred witness",
            )
        markup = (
            (OUT / route(i).strip("/") / "index.html")
            .read_bytes().decode("utf-8")
            .split("<script>self.__next_f.push", 1)[0]
        )
        expected = Counter(
            r[k] for k in ("modern_english", "english_text", "latin_text") if r[k]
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
            indexed == expected and "data-pagefind-body" in markup,
            f"Search witnesses L{i}",
        )
        rendered = [
            " ".join(
                html.unescape(
                    re.sub(r"<[^>]+>", "", s.replace("</p>", " ").replace("<br>", " "))
                ).split()
            )
            for s in re.findall(r'<div class="prose-letter">(.*?)</div>', markup, re.S)
        ]
        require(
            rendered
            == [
                " ".join(s.split())
                for s in (r["modern_english"] or r["english_text"], r["latin_text"])
                if s
            ],
            f"Default reader L{i}",
        )
        if "english_text" in e["after"]:
            label = "Shuckburgh" if i == 13317 else "AI-assisted translation"
            require(label in markup, f"Provenance L{i}")
    require(counts == {"modern_english": 35, "english_text": 26}, "Tab counts")
    require(
        "very icy fibres" in rows[4657]["modern_english"]
        and rows[7470]["modern_english"] == rows[7470]["english_text"],
        "Reviewed passages",
    )
    require(
        old[7687]["before"]["english_text"]
        in (OUT / "data/alcuin-20-browne.txt").read_text(),
        "Earlier Browne witness",
    )
    print(
        f"Verified 60 translations across 61 fields and the Shuckburgh transfer; {len(current)} directory indexes."
    )
    print(
        f"Step 5: {len(nulls)} documented exceptions, zero untracked and zero headers."
    )
    if live:
        receipts = []
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in LIVE_IDS:
                u = "https://" + host + route(i)
                req = urllib.request.Request(
                    u,
                    headers={
                        "Cache-Control": "no-cache",
                        "User-Agent": "Roman Letters release check",
                    },
                )
                with urllib.request.urlopen(req, timeout=35) as response:
                    data = response.read()
                    require(
                        response.status == 200
                        and response.geturl() == u
                        and data
                        == (OUT / route(i).strip("/") / "index.html").read_bytes(),
                        f"Live mismatch {u}",
                    )
                receipts.append({"id": i, "url": u, "sha256": sha(data)})
        print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--live", action="store_true")
    verify(p.parse_args().live)
