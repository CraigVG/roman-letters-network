#!/usr/bin/env python3
"""Read back all 82 rendered translations, their Latin, and the wave-1 route baseline."""
import csv
import gzip
import html
import json
import re
import sqlite3
from contextlib import closing

from apply_wave2 import HERE, ROOT, fingerprint, journal, require, sha

OUT = ROOT / "site/out"
INDEXED = re.compile(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', re.S)
PROSE = re.compile(r'<div class="prose-letter">(.*?)</div>', re.S)
SPOTS = {
    4047: ("perseuerantium fiducia glorietur.", "the brave and steadfast confidence"),
    4057: ("nec ad [uos] recedendum esse", "[there should be no going back to you]"),
    4060: ("CELERINVS LVCIANO.", "Celerinus to Lucianus."),
    4070: ("in unum sententiam dicere", "a single judgment is pronounced [unilaterally]"),
    4082: ("item Repostum de extorribus", "Caldonius, together with his colleagues Herculanus and Victor "
           "and the presbyters Rogatianus and Numidicus.", "likewise Repostus, one of the exiles"),
    4104: ("EVCRATIO FRATRI S.", "Cyprian to his brother Eucratius, greetings."),
}


def words(text):
    return " ".join(text.split())


def verify(db):
    header, entries = journal()
    require(fingerprint(db) == header["after"], "Catalogue fingerprint differs")
    queues = []
    for name, info in header["queues"].items():
        path = ROOT / name
        require(sha(path.read_bytes()) == info["after"], f"Queue drift: {name}")
        with path.open(newline="") as f:
            queues.append({int(row["id"]) for row in csv.DictReader(f)})
    nulls = {r[0] for r in db.execute("SELECT id FROM letters WHERE modern_english IS NULL "
                                      "AND latin_text IS NOT NULL AND length(latin_text)>100")}
    headers = db.execute("SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' "
                         "OR modern_english LIKE '**From:**%'").fetchone()[0]
    require(not nulls.difference(*queues) and not headers, "Untracked Step 5 exception or header")
    print(f"Step 5: {len(nulls)} untranslated with source; {len(nulls & queues[0])} original queue, "
          f"{len(nulls - queues[0])} additional ABC queue, 0 untracked; {headers} headers.")
    baseline = set(gzip.decompress((HERE / "baseline_paths.txt.gz").read_bytes()).decode().splitlines())
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(len(baseline) == 18121 and baseline <= current, f"Baseline missing: {sorted(baseline - current)}")
    print(f"Paths: all {len(baseline)} wave-1 indexes present; {len(current)} exported.")
    browse = {r["id"]: r for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]}
    require(len(entries) == 82 and set(SPOTS) <= {e["id"] for e in entries}, "Packet scope")
    for entry in entries:
        i = entry["id"]
        row = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        require(row["collection"] == "cyprian_carthage" and i not in queues[0] | queues[1], f"Identity L{i}")
        number = row["letter_number"]
        require((browse[i]["c"], browse[i]["n"]) == (row["collection"], number), f"Browse L{i}")
        page = OUT / "letters" / row["collection"] / str(row["route_slug"] or number) / "index.html"
        markup = page.read_text().split("<script>self.__next_f.push", 1)[0]
        expected = {row[k] for k in ("modern_english", "english_text", "latin_text") if row[k]}
        require({html.unescape(s) for s in INDEXED.findall(markup)} == expected and "data-pagefind-body" in markup,
                f"Search-index text L{i}")
        rendered = [words(html.unescape(re.sub(r"<[^>]*>", "", s.replace("<br>", " ").replace("</p>", " "))))
                    for s in PROSE.findall(markup)]
        require(rendered == [words(row["modern_english"]), words(row["latin_text"])], f"Visible reader L{i}")
        require(row["translation_source"] == "roman_letters_project" and all(s in html.unescape(markup) for s in
                (row["interesting_note"], "Roman Letters project", "gpt-6.2-sol", "gpt-6.2-astra",
                 "AI-assisted translation", "cross-provider batch audit", entry["evidence"]["edition"])),
                f"Reader provenance L{i}")
        if i in SPOTS:
            latin, *english = SPOTS[i]
            require(latin in rendered[1] and all(s in rendered[0] for s in english), f"Spot check L{i}")
            if i == 4057:
                require("ab eo" in row["interesting_note"], "Missing apparatus reading")
            print(f"L{i} /letters/{row['collection']}/{number}/: {latin} | {' | '.join(english)}")
    print(f"Verified {len(entries)} rendered modern and Latin bodies, earlier English index text, "
          f"browse records and project credits. {len(SPOTS)} passage checks passed.")


if __name__ == "__main__":
    with closing(sqlite3.connect((ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        verify(db)
