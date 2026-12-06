"""Prepare the audited non-Jerome translations against the wave 6 catalogue."""
import argparse
import csv
import gzip
import json
import sqlite3
from collections import Counter
from pathlib import Path

from apply_wave7 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

SCOPE = {"symmachus": 30, "synesius_cyrene": 17, "isidore_pelusium": 16}
FILES = ("translations.jsonl", "translations_fixed.jsonl", "audit/sample.csv",
         "audit/AUDIT.md", "audit/corrections.jsonl", "source-fix/patches.jsonl",
         "source-fix/ready.csv", "source-fix/review_neon/checks.csv",
         "source-fix/review_neon/REVIEW.md")


def records(path):
    with path.open() as stream:
        return list(csv.DictReader(stream)) if path.suffix == ".csv" else list(map(json.loads, stream))


def indexed(rows, key="id"):
    result = {int(r[key]): r for r in rows}
    require(len(rows) == len(result), f"Duplicate {key}")
    return result


def prepare(folder):
    def scoped(file):
        return [r for r in records(folder / file) if r["collection"] in SCOPE]

    samples = indexed(scoped("audit/sample.csv"), "db_id")
    require(Counter(r["collection"] for r in samples.values()) == SCOPE, "Expected complete census")
    require({i for i, r in samples.items() if r["classification"] != "not gross"} == {17951}
            and all(r["gross_regression"] == "false" for r in samples.values()), "Audit verdict")
    corrections = scoped("audit/corrections.jsonl")
    require(len(corrections) == 1 and corrections[0]["db_id"] == 17951, "Isidore correction")
    correction = corrections[0]
    english = {}
    for file in FILES[:2]:
        for r in records(folder / file):
            i = r["id"]
            if i not in samples:
                require(r["route"].startswith("/letters/jerome/"), f"Unexpected exclusion L{i}")
                continue
            require(i not in english and r["route"] == samples[i]["route"]
                    and file == samples[i]["src_file"], f"Translation identity L{i}")
            english[i] = r
    require(english.keys() == samples.keys(), "Incomplete English input")
    eng = english[17951]
    require(eng["final"].count(correction["old_english"]) == 1 and
            correction["new_english"] == correction["old_english"].replace("might [not] be", "might be")
            and eng["route"] == correction["route"], "Correction anchor L17951")
    corrected = eng["final"].replace(correction["old_english"], correction["new_english"])
    patches = indexed(scoped("source-fix/patches.jsonl"))
    ready = indexed(scoped("source-fix/ready.csv"))
    require(set(patches) == {i for i, r in samples.items() if r["source_mode"] == "after_patch"}
            and set(ready) == {i for i, r in samples.items() if r["src_file"] == FILES[1]}, "Source scope")
    signed = [r for r in scoped("source-fix/review_neon/checks.csv") if r["check_type"] == "proposed_patch"]
    require(all(r["status"] == "verified_ok" and r["meaning_changing_error"] == "0" for r in signed)
            and Counter((int(r["id"]), r["old_text"], r["new_text"]) for r in signed)
            == Counter((i, c["old"], c["new"]) for i, p in patches.items() for c in p["changes"]),
            "Facsimile review coverage")
    previous = json.loads(gzip.decompress((HERE.parent/"import_wave6/changes.jsonl.gz").read_bytes()).splitlines()[0])
    db = sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro", uri=True) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    before = fingerprint(db)
    require(before == previous["after"], "Expected post-wave-6 catalogue")
    entries = []
    for i, a in sorted(samples.items()):
        row = db.execute("select * from letters where id=?", (i,)).fetchone()
        require(row and row["ref_id"] == a["letter_ref"] and row["collection"] == a["collection"], f"Identity L{i}")
        src = row["latin_text"]
        r = english[i]
        if i in ready:
            check = ready[i]
            require(check["route"] == a["route"] and digest(src) == check["old_value_sha256"]
                    and r["source_sha256"] == check["new_value_sha256"], f"Ready list mismatch L{i}")
        patch = patches.get(i)
        if patch:
            require(patch["field"] == "latin_text" and patch["route"] == a["route"]
                    and digest(src) == patch["old_value_sha256"], f"Source guard L{i}")
            for change in patch["changes"]:
                old = change["old"]
                require(src.count(old) == 1, f"Source anchor L{i}")
                src = src.replace(old, change["new"])
            require(src == patch["new_value"] and digest(src) == patch["new_value_sha256"], f"Source replay L{i}")
        require(digest(src) == r["source_sha256"], f"Translation source L{i}")
        text = corrected if i == 17951 else r["final"]
        fields = {"modern_english": text, "latin_text": src, "translation_source": "roman_letters_project"}
        if i == 17422:
            obsolete = " The modern English still reads “a gift” at this point and awaits revision."
            require(row["interesting_note"].endswith(obsolete) and "cup of cold water" in text, "Water gloss")
            fields["interesting_note"] = row["interesting_note"].removesuffix(obsolete)
        after = {k: v for k, v in fields.items() if row[k] != v}
        require("modern_english" in after, f"Expected a new translation L{i}")
        evidence = dict(audit=a, source_sha256=digest(src), english_sha256=digest(text),
                        submitted_english_sha256=digest(r["final"]))
        if patch:
            evidence["source_patch"] = patch
        if i == 17951:
            evidence["correction"] = correction
        entries.append(dict(table="letters", id=i, ref_id=row["ref_id"], before={k: row[k] for k in after},
                            after=after, old_value_sha256={k: digest(row[k]) for k in fields}, evidence=evidence))
    write_rows(db, entries, "after")
    queues = {}
    for name, info in previous["queues"].items():
        raw = (ROOT/name).read_bytes()
        require(sha(raw) == info["after"], f"Queue drift {name}")
        removed = [line for line in raw.decode().splitlines(keepends=True)[1:] if int(line.split(",", 1)[0]) in samples]
        queues[name] = dict(before=sha(raw), after=sha(queue_bytes(raw, removed, [])), removed=removed, added=[])
    header = dict(before=before, after=fingerprint(db), queues=queues, inputs={f: sha((folder/f).read_bytes()) for f in FILES})
    raw = b"".join((json.dumps(r, ensure_ascii=False, separators=(",", ":"))+"\n").encode() for r in [header, *entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print(f"{len(entries)} translations, {len(patches)} corrected originals, {len(signed)} reviewed source edits.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    prepare(parser.parse_args().folder)
