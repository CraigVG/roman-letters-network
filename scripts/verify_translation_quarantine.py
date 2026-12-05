"""Verify the reviewed packet, its reversal, the queue and the actual reader-visible export."""
import csv
import html
import json
import re
import sqlite3
from contextlib import closing

from fix_integrity_phase1 import ROOT, apply_record, fingerprint
from verify_integrity_phase1_export import LETTER_QUERY, OUT

PACKET = ROOT / "data/source_maps/translation_quarantine"


def verify():
    expected = json.loads((PACKET / "fingerprints.json").read_text())
    records = [json.loads(line) for line in (PACKET / "changes.jsonl").read_text().splitlines()]
    with (ROOT / "RETRANSLATE_QUEUE.csv").open() as stream:
        queue = list(csv.DictReader(stream))
    withheld = {int(r["id"]): r for r in queue}
    with (PACKET / "stripped.csv").open() as stream:
        stripped = {int(r["id"]) for r in csv.DictReader(stream)}
    if len(withheld) != len(queue) or len({r["id"] for r in records}) != len(records):
        raise ValueError("Duplicate ID in quarantine packet or queue")
    if withheld.keys() != {r["id"] for r in records if r["after"].get("modern_english", "") is None}:
        raise ValueError("Retranslation queue differs from withheld IDs")
    if stripped != {r["id"] for r in records if r["after"].get("modern_english")}:
        raise ValueError("Strip manifest differs from changed bodies")

    with closing(sqlite3.connect((ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        if fingerprint(db) != expected["after"]:
            raise ValueError("Unexpected final database fingerprint")
        if db.execute("PRAGMA integrity_check").fetchone()[0] != "ok" or db.execute("PRAGMA foreign_key_check").fetchone():
            raise ValueError("SQLite integrity or foreign-key failure")
        missing = {r[0] for r in db.execute("SELECT id FROM letters WHERE modern_english IS NULL AND length(latin_text)>100")}
        if missing - withheld.keys():
            raise ValueError("Unavailable source-backed rows outside the reviewed queue")
        with closing(sqlite3.connect(":memory:")) as restored:
            db.backup(restored)
            for r in reversed(records):
                apply_record(restored, {**r, "before": r["after"], "after": r["before"]})
            if fingerprint(restored) != expected["before"]:
                raise ValueError("Reversal did not recover the full baseline")

        protected_cards = 0
        for r in records:
            i = r["id"]
            row = db.execute(LETTER_QUERY, (i,)).fetchone()
            path = OUT / "letters" / row["collection"] / str(row["route"]) / "index.html"
            markup = path.read_bytes().decode('utf-8').split("<script>self.__next_f.push", 1)[0]
            bodies = {html.unescape(s) for s in re.findall(
                r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', markup, re.S)}
            if bodies != {row[f] for f in ("latin_text", "english_text", "modern_english") if row[f]} or "data-pagefind-body" not in markup:
                raise ValueError(f"Reader page or search bodies differ at {path}")
            visible = html.unescape(re.sub(r"<[^>]+>", " ", markup))
            if i in withheld:
                card = OUT / "og" / f"{row['collection']}-{row['route']}.png"
                if card.exists():
                    if card.read_bytes() != (OUT / "og" / f"collection-{row['collection']}.png").read_bytes():
                        raise ValueError(f"Stale social preview at {card}")
                    protected_cards += 1
                notice = "No modern English translation available" if row["english_text"] else "No translation available"
                if notice not in visible or row["quick_summary"] or row["translation_source"] or withheld[i]["collection"] != row["collection"]:
                    raise ValueError(f"Incorrect quarantine state at {path}")
            if i in withheld or "translation_source" in r["after"]:
                if "Human translated" in visible or "Human translation" in visible:
                    raise ValueError(f"Incorrect published badge at {path}")
            if i in stripped and row["modern_english"] not in r["before"]["modern_english"]:
                raise ValueError(f"Strip changed surviving prose at {path}")
    print(f"Verified {len(records)} exported rows, {len(withheld)} queue IDs, {len(stripped)} strips, "
          f"{protected_cards} social previews, {len(missing)} intentional Step 5 exceptions and full logical restoration.")


if __name__ == "__main__":
    verify()
