"""Check wave 8 in SQLite, the static reader and optionally both live sites."""

import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave8 import HERE, ROOT, digest, fingerprint, journal, require, sha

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
    require(len(imported) == 14 and imported & queues == {732, 6458, 13900}, "Worklist or queue")
    for entry in entries:
        i = entry["id"]
        row = rows[i]
        evidence = entry["evidence"]
        patch = evidence["patch"]
        require(digest(row["latin_text"]) == evidence["published_source_sha256"]
                and route(i) == patch["route"], f"Original or route L{i}")
        for k,d in patch["english_decisions"].items():
            wanted = evidence["translation"]["translation_sha256"] if d["action"] == "replace" else d["old_value_sha256"]
            require(digest(row[k]) == wanted, f"Rendered witness guard L{i} {k}")
        markup = path(i).read_bytes().decode("utf-8").split("<script>self.__next_f.push", 1)[0]
        expected = {
            row[k] for k in ("latin_text", "modern_english", "english_text") if row[k]
        }
        indexed = {
            html.unescape(s)
            for s in re.findall(
                r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>',
                markup,
                re.S,
            )
        }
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
            == [" ".join(s.split()) for s in (row["modern_english"] or row["english_text"], row["latin_text"])],
            f"Rendered texts L{i}",
        )
        require(f'href="{row["source_url"]}"' in markup and row["source_url"] == patch["facsimile"][0]["url"],
                f"Printed edition L{i}")
        if "translation" in evidence:
            require("AI-assisted translation" in markup and row["translation_source"] == "roman_letters_project",
                    f"English provenance L{i}")
    require("De xenodochiis itaque Hortulani atque Thomae" in rows[732]["latin_text"]
            and "atque Hortulani" not in rows[732]["latin_text"], "MGH XIV.2 conjunction")
    require(len(rows[6458]["latin_text"].split("\n\n")) == 6 and "Facundus" in rows[6458]["interesting_note"],
            "Julian's quotations and framing")
    require("[...] ⟨perp⟩eram" in rows[13900]["latin_text"] and "Wikisource" not in rows[13900]["english_text"],
            "Fronto lacuna and cleaned English")
    print(f"{len(current)} directory indexes. Verified all 14 originals, ten new English fields, fifteen kept English fields and three SQL NULLs.")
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
                receipts.append({"id": i, "url": url, "sha256": sha(data)})
        print(json.dumps(receipts, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    verify(parser.parse_args().live)
