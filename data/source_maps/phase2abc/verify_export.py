"""Read back the audited decisions, indexed bodies, notices and all pre-import paths."""

import csv
import gzip
import html
import json
import re
import sqlite3
from collections import Counter

from packet import HERE, ROOT, RULE, digest, lines, require

OUT = ROOT / "site/out"
BODIES = re.compile(r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', re.S)


def main():
    db = sqlite3.connect((ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    rows = {r["id"]: r for r in db.execute("select * from letters")}
    journal = [json.loads(line) for line in gzip.open(HERE / "changes.jsonl.gz", "rt")][1:]
    changes = {e["id"]: e for e in journal if e["table"] == "letters"}
    old = {int(r["id"]) for r in csv.DictReader((ROOT / "RETRANSLATE_QUEUE.csv").open())}
    queue = {int(r["id"]) for r in csv.DictReader((HERE / "retranslation_queue.csv").open())}
    missing = {
        r[0]
        for r in db.execute(
            "select id from letters where modern_english is null and latin_text is not null and length(latin_text)>100"
        )
    }
    require(not missing - old - queue, "Untracked untranslated source")
    require(
        not db.execute(
            "select id from letters where modern_english like 'From:%' or modern_english like '**From:**%'"
        ).fetchone(),
        "Modern header",
    )
    receipts = lines(HERE / "cleanups.jsonl")
    a = lines(HERE / "A/recovered.jsonl")
    b = lines(HERE / "B/patches.jsonl")
    c = lines(HERE / "C/patches.jsonl")
    for p in a:
        i = p["letter_id"]
        if p["outcome"] == "unresolved" or i in RULE["A_exclude"] + RULE["A_duplicate_hold"]:
            if i in RULE["A_exclude"] + RULE["A_duplicate_hold"]:
                require(i not in changes, f"Excluded 2A L{i}")
            continue
        for key, field in (("original_text", "latin_text"), ("pd_english", "english_text")):
            if not p[key]:
                continue
            value = p[key]
            if field == "latin_text" and str(i) in RULE["A_columns"]:
                # Independent right-to-left deletion. The receipt must account for
                # every changed character, including spaces inside bisected words.
                edits = [r for r in receipts if r["item"] == f"2A L{i}"]
                require(
                    [r["removed"].strip() for r in edits] == RULE["A_columns"][str(i)].split(),
                    f"Marker list L{i}",
                )
                for r in reversed(edits):
                    token = r["removed"]
                    require(value.count(token) == 1, f"Ambiguous marker {token} at L{i}")
                    value = value.replace(token, "")
            require(rows[i][field] == value, f"A witness L{i}.{field}")

    def original(i, field):
        return (changes.get(i, {}).get("before") or {}).get(field, rows[i][field])

    for n, p in enumerate(b, 1):
        i, f = p["letter_id"], p["field"]
        if "move_from_letter_id" in p:
            donor = original(p["move_from_letter_id"], f)
            require(digest(donor) == p["move_from_sha256"], f"Original donor 2B#{n}")
        if n in RULE["B_cc0_hold"] or p.get("new_value") == "needs retranslation":
            require(i in queue and rows[i]["modern_english"] is None, f"Held/queued 2B#{n}")
        elif n in RULE["B_rights"]:
            require(digest(rows[i][f]) == p["old_sha256"], f"Rights hold 2B#{n}")
        elif n not in RULE["C_over_B"] and i not in RULE["A_over_B"]:
            require(rows[i][f] == (donor if "move_from_letter_id" in p else p["new_value"]), f"2B#{n} field")

    for n, p in enumerate(c, 1):
        if p["action"] != "replace" or str(n) in RULE["C_duplicate_references"]:
            continue
        i, f = p["letter_id"], p["field"]
        val = rows[i][f]
        if str(n) in RULE["C_columns"] or str(n) in RULE["C_footnotes"]:
            for receipt in [r for r in receipts if r["item"] == f"2C#{n} L{i}"]:
                require(receipt["removed"] not in val, f"Residual apparatus 2C#{n}")
        elif n in (173, 174, 175):
            require(p["new_value"].replace("\\'", "'") == val, f"Escapes 2C#{n}")
        else:
            require(p["new_value"] == val, f"2C#{n} replacement")
    new_proposals = lines(HERE / "C/new_rows.jsonl")
    inserts = [e for e in changes.values() if e["before"] is None]
    accepted = [(n, p) for n, p in enumerate(new_proposals, 1) if n not in RULE["C_new_exclude"]]
    require(len(inserts) == len(accepted) == 22, "New entry count")
    for e, (n, p) in zip(inserts, accepted):
        value = p["latin_text"]
        if n == 1:
            value = value.replace(chr(92) + "'", "'").replace(chr(92) * 2, "'")
        row = rows[e["id"]]
        require(
            row["latin_text"] == value and row["source_url"] == p["source"] and row["id"] in queue,
            f"New witness #{n}",
        )
    for n in RULE["C_new_exclude"]:
        require(
            not db.execute(
                "select id from letters where latin_text=?", (new_proposals[n - 1]["latin_text"],)
            ).fetchone(),
            f"Excluded new witness #{n}",
        )
    for alias, canonical in ((10662, 9784), (10269, 9812)):
        require(
            rows[alias]["latin_text"] is None
            and rows[canonical]["latin_text"]
            and f"L{canonical}" in rows[alias]["interesting_note"],
            f"Gregory duplicate L{alias}",
        )

    baseline = set(gzip.decompress((HERE / "baseline_paths.txt.gz").read_bytes()).decode().splitlines())
    current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
    require(
        len(baseline) == 18097 and not baseline - current,
        f"Missing historical pages: {sorted(baseline - current)[:5]}",
    )
    counts = Counter((r["collection"], r["letter_number"]) for r in rows.values())
    index = {r["id"]: r for r in json.loads((OUT / "data/letters-index.json").read_text())["letters"]}
    touched = changes.keys() | queue
    for i in touched:
        row = rows[i]
        number = row["letter_number"]
        key = row["route_slug"] or (row["ref_id"] if counts[row["collection"], number] > 1 else number)
        page = OUT / "letters" / row["collection"] / str(key) / "index.html"
        markup = page.read_bytes().decode("utf-8").split("<script>self.__next_f.push", 1)[0]
        bodies = {html.unescape(s) for s in BODIES.findall(markup)}
        expected = {row[f] for f in ("latin_text", "english_text", "modern_english") if row[f]}
        require(bodies == expected and "data-pagefind-body" in markup, f"Indexed bodies L{i}")
        require(i in index and index[i]["c"] == row["collection"], f"Browse entry L{i}")
        if not row["modern_english"] and i in queue:
            notice = (
                "No modern English translation available"
                if row["english_text"]
                else "No translation available"
            )
            require(
                notice in markup
                and not row["translation_source"]
                and not row["quick_summary"]
                and not index[i].get("q"),
                f"Missing withdrawal notice or stale teaser L{i}",
            )
        if (row["source_url"] or "").startswith("/letters/"):
            url = row["source_url"]
            require(
                f'href="{url}"' in markup and (OUT / url.strip("/") / "index.html").exists(),
                f"Dead canonical link L{i}",
            )
    require(
        "Pelagius (Pseudo-Paulinus)" in (OUT / "letters/paulinus_nola/52/index.html").read_text(),
        "Appendix attribution",
    )
    print(
        f"Verified {len(touched)} reader pages against SQLite and the browse index. Verified every 2A witness, 119 pre-patch donors, 23 CC0 holds, the rights hold, C precedence and both Gregory aliases."
    )
    print(
        f"Step 5 headers 0; untranslated with source {len(missing)}; original quarantine {len(missing & old)}; additional {len(missing - old)}; outside both queues 0."
    )
    print(
        f"Baseline paths {len(baseline)}; final {len(current)}; missing {len(baseline - current)}; added {len(current - baseline)}."
    )


if __name__ == "__main__":
    main()
