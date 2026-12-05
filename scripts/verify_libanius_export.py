#!/usr/bin/env python3
"""Verify canonical and legacy citations in the actual production export."""
import html
import json
import re
import sqlite3
from contextlib import closing
from xml.etree import ElementTree

from fix_libanius_foerster_numbering import PACKET, ROOT

EXPORT = ROOT / "site/out"
SAMPLE = ("f1", "f2", "f14", "f16", "f37", "f228", "f493", "f689", "f811",
          "f1035", "f1236", "f1314", "f1467", "capo1339", "capo1340", "capo1341")
XI_SAMPLE = ("f901", "f1042", "f1053", "f1111", "f1123", "f1156", "f1171", "f1395", "f1502", "f1544")


def check():
    aliases = json.loads((PACKET / "old-urls.json").read_text())
    letters = EXPORT / "letters/libanius"
    for old, targets in aliases.items():
        page = (letters / old / "index.html").read_text()
        links = re.findall(r'<a href="/letters/libanius/([^/]+)/">', page)
        if links != targets or ("location.replace" in page) != (len(targets) == 1):
            raise ValueError(f"Legacy citation {old} resolves incorrectly")
        if not all((letters / target / "index.html").is_file() for target in targets):
            raise ValueError(f"Broken target from {old}")

    with closing(sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro", uri=True)) as db:
        expected_slugs = {str(row[0]) for row in db.execute(
            "SELECT coalesce(route_slug, letter_number) FROM letters WHERE collection='libanius'")}
        sample = SAMPLE + tuple(slug for slug in XI_SAMPLE if slug in expected_slugs)
        for slug in sample:
            collection = "isidore_pelusium" if slug.startswith("capo") else "libanius"
            page = (EXPORT/"letters"/collection/slug/"index.html").read_text()
            n, greek, english = db.execute("SELECT letter_number,latin_text,modern_english FROM letters "
                                           "WHERE collection=? AND route_slug=?", (collection, slug)).fetchone()
            blocks = {html.unescape(s) for s in re.findall(
                r'<div data-pagefind-weight="[12]" class="hidden">(.*?)</div>', page, re.S)}
            title = html.unescape(re.search(r'<h1[^>]*>(.*?)</h1>', page, re.S).group(1))
            expected = "Letter " + str(n).replace("capo", "Capo ")
            if not {greek, english} <= blocks or not re.match(re.escape(expected)+r"(?:$|:)", title):
                raise ValueError(f"Static heading, Greek or English differs at {slug}")

    index = json.loads((EXPORT/"data/letters-index.json").read_text())
    entries = [str(r.get("k", r["n"])) for r in index["letters"] if r["c"] == "libanius"]
    listed = set(entries)
    sitemap = ElementTree.parse(EXPORT/"sitemap-letters-libanius.xml")
    urls = {loc.text for loc in sitemap.findall(".//{*}loc")}
    base_url = "https://romanletters.org/letters/libanius/"
    expected_urls = {base_url} | {f"{base_url}{slug}/" for slug in expected_slugs}
    if len(entries) != len(listed) or listed != expected_slugs or listed & aliases.keys() or urls != expected_urls:
        raise ValueError("Browse and sitemap entries do not match canonical Libanius citations")
    if not (EXPORT/"pagefind/pagefind.js").is_file():
        raise ValueError("Missing search index")
    print(f"Verified {len(aliases)} legacy paths, {len(listed)} canonical browse/sitemap entries, "
          f"and complete Greek and English in {len(sample)} exported letters.")


if __name__ == "__main__":
    check()
