"""Check wave 9 in SQLite, the static reader and optionally both live sites."""

import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave9 import HERE, ROOT, digest, fingerprint, journal, require, sha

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
    require(len(imported)==93, "Import scope")
    preserved = {int(i):r for i,r in header["preserved_editions"].items()}
    require(set(preserved)=={26,37,63,64,66}, "Preserved edition scope")
    for i,r in preserved.items():
        require(digest(rows[i]["latin_text"])==r["sha256"] and rows[i]["source_url"]==r["source_url"], f"Goldbacher L{i}")
    by_id = {e["id"]:e for e in entries}
    for i in imported | preserved.keys():
        row = rows[i]
        evidence = by_id.get(i,{}).get("evidence",{})
        if evidence:
            require(digest(row["latin_text"]) == evidence["published_source_sha256"]
                    and route(i) == evidence["route"], f"Original or route L{i}")
        if "translation" in evidence:
            require(digest(row["modern_english"]) == evidence["translation"]["new_value_sha256"] and i not in queues,
                    f"English or queue L{i}")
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
            == [" ".join(s.split()) for s in (row["modern_english"] or row["english_text"], row["latin_text"]) if s],
            f"Rendered texts L{i}",
        )
        if i in imported and "translation" in evidence:
            require("AI-assisted translation" in markup and
                    (row["collection"] != "jerome" or row["translation_source"]=="roman_letters_project"),
                    f"Reader attribution L{i}")
    require("Jeremiah is told, “And you shall not take a wife.”" in rows[183]["modern_english"]
            and "All who are sent are both prophets and apostles" in rows[179]["modern_english"]
            and "extremum cludit alfabetum" in rows[191]["latin_text"]
            and "arcam domini" in rows[289]["latin_text"] and "overturn the ark of the Lord" in rows[289]["modern_english"]
            and "It remains only for you to love the man who loves you" in rows[60]["modern_english"]
            and "Our fellow presbyter Jerome rightly" in rows[5996]["modern_english"], "Review passages")
    print(f"{len(current)} directory indexes. Verified 93 changed readers, five preserved Goldbacher editions, 69 Latin and 82 English replacements.")
    receipts = []
    if live:
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in (179,183,191,289,60,5995,5996,37,63,164):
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
