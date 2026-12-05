"""List source-comparison candidates, one row per live modern text with a signal. Read only."""
import argparse
import csv
import re
import sqlite3
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SUMMARY = re.compile(r"^(?:in this letter|this letter|(?:\w+(?: of \w+)?|the author) (?:writes|asks|tells|addresses|replies|responds|thanks|reports|explains))\b", re.I)
EDITOR = re.compile(r"copyright|medieval sourcebook|edited for New Advent|(?:critical|editorial|textual) apparatus|(?:editorial (?:foot)?notes?|footnote\s*\d*)\s*[:\]]|(?:printed edition|manuscripts?) (?:reads?|omits?|adds?)|Thiel|Sirmond|Baronius|\bMansi\b", re.I)
CONTINUES = re.compile(r"\[(?:(?:this|the) (?:\w+ )?letter continues|(?:Basil|Gregory|Jerome) here summari[sz]es)\b", re.I)
NAME = re.compile(r"\b[A-Z][a-z]{3,}(?:ianus|inus|ius|ippos|ippus|polis|enus|ensis|icum|ium)\b")
LATIN = re.compile(r"[A-Za-z]{4,}")


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s).lower() if not unicodedata.combining(c))


def signals(row):
    modern = row["modern_english"]
    original = row["latin_text"] or ""
    earlier = row["english_text"] or ""
    source = row["translation_source"] or ""
    result = []
    if source.endswith("_epistulae_batch5_v1") or source.startswith("modern_severus_brooks_batch"):
        result.append("batch")
    if SUMMARY.search(modern.strip()):
        result.append("narrative opening")
    if EDITOR.search(modern):
        result.append("editorial marker")
    if CONTINUES.search(modern):
        result.append("omission notice")
    if original and len(modern) < .35 * len(original):
        result.append("short against original")
    if earlier and len(modern) < .35 * len(earlier):
        result.append("short against earlier English")
    # Candidate only. Require Latin script and an independent English comparator.
    # Inflection, an explanatory gloss or a misaligned comparator can all produce a hit.
    if earlier and len(LATIN.findall(original)) > 20:
        comparison = fold(original + " " + earlier)
        names = sorted(n for n in set(NAME.findall(modern)) if fold(n)[:-2] not in comparison)
        if names:
            result.append("unmatched name: " + ", ".join(names))
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "data/roman_letters.db")
    args = parser.parse_args()
    db = sqlite3.connect(args.db.resolve().as_uri() + "?mode=ro", uri=True)
    db.row_factory = sqlite3.Row
    out = csv.writer(sys.stdout)
    out.writerow(("id", "collection", "signals"))
    for r in db.execute("SELECT * FROM letters WHERE length(trim(modern_english))>0 ORDER BY id"):
        found = signals(r)
        if found:
            out.writerow((r["id"], r["collection"], "; ".join(found)))
