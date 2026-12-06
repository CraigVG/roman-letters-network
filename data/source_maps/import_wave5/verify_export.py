"""Check wave 5 in SQLite, the static reader and optionally both live sites."""

import argparse
import csv
import gzip
import html
import json
import re
import sqlite3
import urllib.request

from apply_wave5 import HERE, ROOT, digest, fingerprint, journal, require, sha

OUT = ROOT / "site/out"
LIVE_IDS = (
    92,
    44,
    37,
    63,
    66,
    77,
    91,
    93,
    120,
    715,
    9674,
    9753,
    9784,
    9796,
    9895,
    10295,
    9812,
    10269,
)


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
    require(
        len(imported) == 156 and not (imported | {10269}) & queues, "Worklist or queue"
    )
    for entry in entries:
        i = entry["id"]
        require(
            digest(rows[i]["latin_text"]) == entry["evidence"]["source_sha256"]
            and digest(rows[i]["modern_english"])
            == entry["evidence"]["english_sha256"],
            f"Witness hash L{i}",
        )
    for i in imported | {10269}:
        row = rows[i]
        markup = path(i).read_text().split("<script>self.__next_f.push", 1)[0]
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
        if i == 10269:
            require(
                row["latin_text"] is None
                and row["modern_english"] is None
                and f'href="{route(9812)}"' in markup,
                "Alias",
            )
        else:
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
                == [" ".join(row[k].split()) for k in ("modern_english", "latin_text")],
                f"Rendered texts L{i}",
            )
            require(
                row["interesting_note"] in html.unescape(markup)
                and "AI-assisted translation" in markup
                and row["translation_source"] == "roman_letters_project"
                and f'href="{row["source_url"]}"' in markup,
                f"Reader credits L{i}",
            )
    for i in (37, 63):
        require(
            all("παλινῳδίαν" in rows[i][k] for k in ("modern_english", "latin_text"))
            and "[...]" not in rows[i]["modern_english"],
            f"Restored Greek L{i}",
        )
    require(
        "the odium their acquittal will bring upon their accusers"
        in rows[92]["modern_english"]
        and "Eudoxius" in rows[44]["modern_english"]
        and "ordinari. Si vero nullo tempore" in rows[715]["latin_text"]
        and "might suppress our decrees at any time." in rows[715]["modern_english"]
        and "excitavi?" in rows[9784]["latin_text"],
        "Regression passages",
    )
    print(
        f"{len(current)} directory indexes. Verified 156 rendered Latin and modern English pairs, their hashes, credits and the canonical alias."
    )
    receipts = []
    if live:
        for host in ("romanletters.org", "scholarly.romanletters.org"):
            for i in LIVE_IDS:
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
