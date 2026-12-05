"""Check repaired reader pages, unavailable translations, redirects and the baseline URL set."""
import argparse
import gzip
import html
import json
import re
import sqlite3
from pathlib import Path

from fix_integrity_phase1 import PACKET, ROOT

OUT = ROOT / "site/out"
LETTER_QUERY = """
    SELECT l.*, s.name AS sender, coalesce(l.addressed_to, r.name) AS recipient,
        coalesce(l.route_slug, CASE WHEN EXISTS (
            SELECT 1 FROM letters peer WHERE peer.collection=l.collection
            AND peer.letter_number=l.letter_number AND peer.id!=l.id
        ) THEN l.ref_id END, l.letter_number) AS route
    FROM letters l LEFT JOIN authors s ON s.id=l.sender_id
    LEFT JOIN authors r ON r.id=l.recipient_id WHERE l.id=?
"""
# Each pair tests a particular visible consequence of the repair.
SPOTS = {
    7621: "No translation available", 4247: "No translation available", 9169: "No translation available",
    16612: "Isidore of Pelusium", 17937: "Isidore of Pelusium", 777: "Clergy and people of Constantinople",
    6018: "Anastasius I, Constantinople", 6030: "Synod of Old Epirus", 6091: "Empress Euphemia",
    652: "Columbanus", 6718: "Ethelbert II, king of Kent", 3271: "Beatus, the exalted young man",
    3085: "Benenatus, a man", 2947: "Beatus the cancellarius", 13135: "Brundisium"
}


def check(baseline=None):
    db = sqlite3.connect((ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    records = [json.loads(line) for line in (PACKET / "changes.jsonl").read_text().splitlines()]
    changed = {r["id"]: r for r in records if r["table"] == "letters"}
    missing = {i for i, r in changed.items() if "modern_english" in r["after"]
               and r["after"]["modern_english"] is None and r["before"]["modern_english"]}
    isidore = {r[0] for r in db.execute("SELECT id FROM letters WHERE collection='isidore_pelusium' "
                                         "AND route_slug GLOB 'new-*'")}
    for i in sorted(missing | isidore | SPOTS.keys()):
        row = db.execute(LETTER_QUERY, (i,)).fetchone()
        page = (OUT / "letters" / row["collection"] / str(row["route"]) / "index.html").read_text()
        markup = page.split("<script>self.__next_f.push", 1)[0]
        blocks = {html.unescape(s) for s in re.findall(
            r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', markup, re.S)}
        expected = {row[f] for f in ("latin_text", "english_text", "modern_english") if row[f]}
        if "data-pagefind-body" not in markup or blocks != expected:
            raise ValueError(f"Exported letter {i} has missing or extra text")
        visible = html.unescape(re.sub(r"<[^>]+>", " ", markup))
        if i in missing and ("No translation available" not in visible or "Human translated" in visible):
            raise ValueError(f"Incorrect source status on unavailable letter {i}")
        if i in SPOTS and SPOTS[i] not in visible:
            raise ValueError(f"Expected {SPOTS[i]!r} on letter {i}")
    db.close()

    aliases = json.loads((PACKET / "redirects.json").read_text())
    for source, target in aliases.items():
        page = (OUT / source.strip("/") / "index.html").read_text()
        if f'content="0;url={target}"' not in page or not (OUT / target.strip("/") / "index.html").is_file():
            raise ValueError(f"Invalid historical redirect {source}")
    if baseline:
        if baseline.suffix == ".gz":
            with gzip.open(baseline, "rt") as stream:
                old = set(stream.read().splitlines())
        else:
            old = set(baseline.read_text().splitlines())
        current = {str(p.relative_to(ROOT)) for p in OUT.rglob("index.html")}
        removed = sorted(old - current)
        if removed:
            raise ValueError(f"Removed export paths: {removed[:20]}")
        print(f"Baseline paths {len(old)}, final paths {len(current)}, removed 0, added {len(current-old)}")
    print(f"Verified {len(missing)} unavailable pages, {len(isidore)} Isidore bodies, "
          f"{len(aliases)} historical redirects and {len(SPOTS)} targeted page checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline", type=Path, default=PACKET / "baseline_paths.txt.gz", help="List of site/out/.../index.html paths, one per line")
    check(parser.parse_args().baseline)
