#!/usr/bin/env python3
"""Check the SQLite, queue, browse-index and rendered reader states after the build."""
import csv
import gzip
import html
import json
import re
import sqlite3
from collections import Counter

from apply_wave1 import HERE, ROOT, fingerprint, journal, require, sha

OUT = ROOT / "site/out"
BODIES = re.compile(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', re.S)


def verify():
    header, entries = journal()
    db = sqlite3.connect((ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    require(fingerprint(db) == header["after"], "Database differs from the journal")
    queues = []
    for name, q in header["queues"].items():
        path = ROOT / name
        require(sha(path.read_bytes()) == q["after"], f"{name} differs from journal")
        with path.open(newline="") as f:
            queues.append({int(row["id"]) for row in csv.DictReader(f)})
    missing = {r[0] for r in db.execute("SELECT id FROM letters WHERE modern_english IS NULL "
                                         "AND latin_text IS NOT NULL AND length(latin_text)>100")}
    headers = db.execute("SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR "
                         "modern_english LIKE '**From:**%'").fetchone()[0]
    require(not headers and not missing.difference(*queues), "Untracked Step 5 exception")
    print(f"Step 5: headers {headers}; untranslated with source {len(missing)} "
          f"({len(missing & queues[0])} in original queue, {len(missing - queues[0])} additional in ABC queue).")

    baseline = set(gzip.decompress((HERE / "baseline_paths.txt.gz").read_bytes()).decode().splitlines())
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(len(baseline) == 18120 and not baseline - current, f"Missing paths: {sorted(baseline - current)}")
    print(f"Paths: {len(baseline)} baseline; {len(current)} exported; all baseline paths present. "
          f"Added: {sorted(current - baseline)}")

    browse = {r["id"]: r for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]}
    translated = Counter()
    for entry in entries[1:]:
        i = entry["id"]
        row = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        collection, number = row["collection"], row["letter_number"]
        count = db.execute("SELECT count(*) FROM letters WHERE collection=? AND letter_number=?",
                           (collection, number)).fetchone()[0]
        route = row["route_slug"] or (row["ref_id"] if count > 1 else str(number))
        page = OUT / "letters" / collection / route / "index.html"
        markup = page.read_text().split("<script>self.__next_f.push", 1)[0]
        bodies = {html.unescape(s) for s in BODIES.findall(markup)}
        expected = {row[f] for f in ("latin_text", "english_text", "modern_english") if row[f]}
        require(bodies == expected and "data-pagefind-body" in markup, f"Indexed bodies L{i}")
        require(browse[i]["c"] == collection and browse[i].get("y") == row["year_approx"], f"Browse L{i}")
        if "modern_english" in entry["after"]:
            translated[collection] += 1
            require(not any(i in q for q in queues) and row["translation_source"] == "roman_letters_project"
                    and all(s in markup for s in ("Roman Letters project", "gpt-6.2-sol", "gpt-6.2-astra",
                                                  "batch audit", "AI-assisted")), f"Translation credit L{i}")
        if (row["source_url"] or "").startswith("/letters/"):
            url = row["source_url"]
            require(f'href="{url}"' in markup and (OUT / url.strip("/") / "index.html").is_file(),
                    f"Canonical link L{i}")
        if i == 7194:
            require(browse[i]["r"] == "Emperor Jovian" and "Emperor Jovian" in markup and "363 AD" in markup,
                    "Jovian attribution or date")
        if i in (9305, 9413):
            require(f"{row['year_approx']} AD" in markup, f"Canonical date L{i}")
    require(translated == {"symmachus": 16, "isidore_pelusium": 29}, "Translation count")
    person = OUT / "authors/emperor-jovian/index.html"
    require(person.is_file() and 'href="/letters/athanasius_alexandria/56/"' in person.read_text(), "Jovian profile")
    db.close()
    print(f"Verified {len(entries)-1} reader pages, their indexed text and browse entries; "
          f"{sum(translated.values())} translation credits; Emperor Jovian's profile and letter link.")


if __name__ == "__main__":
    verify()
