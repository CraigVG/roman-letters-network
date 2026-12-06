"""Rebuild the reversible wave 5 journal from a wave 4 catalogue and batch 1 v3."""

import argparse
import csv
import gzip
import json
import sqlite3
from collections import Counter
from pathlib import Path

from apply_wave5 import (
    HERE,
    ROOT,
    digest,
    fingerprint,
    queue_bytes,
    require,
    sha,
    write_rows,
)


def lines(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def replace_once(text, old, new):
    require(text.count(old) == 1, f"Expected one audit anchor {old!r}")
    return text.replace(old, new)


def prepare(direction):
    batch = direction / "retranslate/batch1-v3"
    with (batch / "worklist.csv").open(newline="") as f:
        work = list(csv.DictReader(f))
    translations = lines(batch / "translations.jsonl")
    by_id = {r["id"]: r for r in translations}
    require(
        len(work) == len(translations) == len(by_id) == 156
        and set(by_id) == {int(w["id"]) for w in work},
        "Worklist coverage",
    )
    totals = Counter(w["collection"] for w in work)
    require(totals == {"gregory_great": 82, "augustine_hippo": 74}, "Collection scope")
    sources = {
        name: lines(direction / name) for name in {w["patch_file"] for w in work}
    }
    corrections = lines(batch / "audit/corrections.jsonl")
    require(
        sorted(r["db_id"] for r in corrections) == [37, 63, 715],
        "Unexpected audit correction",
    )
    fixes = {r["db_id"]: r for r in corrections}
    gates = json.loads((batch / "audit/work/gate_stats.json").read_text())
    for k in totals:
        require(
            gates[k]["gate_pass"]
            and (gates[k]["n"], gates[k]["gross"], gates[k]["gross_regressions"])
            == (36, 0, 0),
            f"Failed gate {k}",
        )

    wave4, *prior = map(
        json.loads,
        gzip.decompress(
            (HERE.parent / "import_wave4/changes.jsonl.gz").read_bytes()
        ).splitlines(),
    )
    previous_ids = {e["id"] for e in prior}
    db = sqlite3.connect(":memory:")
    with sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    ) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    before = fingerprint(db)
    require(before == wave4["after"], "Wave 4 base required")
    entries = []
    accepted = set()
    for w in work:
        i, physical = int(w["id"]), int(w["patch_letter_id"])
        t = by_id[i]
        patch = sources[w["patch_file"]][int(w["line"]) - 1]
        row = db.execute("SELECT * FROM letters WHERE id=?", (physical,)).fetchone()
        submitted = patch["new_value"]
        require(
            row
            and row["collection"] == t["collection"] == w["collection"]
            and row["ref_id"] == patch["ref_id"]
            and patch["field"] == "latin_text"
            and patch["letter_id"] == physical
            and patch.get("batch_letter_id", physical) == i
            and t["source_field_used"] == "verified_latin_patch"
            and t["replacement_source"]
            == f"{w['patch_file']}#L{w['line']} (letter_id={physical})"
            and t["source_sha256"]
            == w["source_sha256"]
            == patch["new_value_sha256"]
            == digest(submitted)
            and len(submitted) == int(w["source_chars"]),
            f"Source identity or digest L{i}",
        )
        logical = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        require(
            logical["collection"] == w["collection"]
            and str(logical["letter_number"])
            == str(t["letter_number"])
            == w["letter_number"],
            f"Logical identity L{i}",
        )
        if i != physical:
            require(
                (i, physical) == (10269, 9812)
                and logical["latin_text"] is None
                and logical["source_url"] == "/letters/gregory_great/4104/",
                "Canonical target",
            )
        old_hash = digest(row["latin_text"])
        if physical in previous_ids:
            require(old_hash == digest(submitted), f"Wave 4 Latin diverged L{i}")
            accepted.add(physical)
        else:
            require(
                old_hash == patch["old_value_sha256"]
                and patch["old_value_is_null"] == (row["latin_text"] is None),
                f"Unexpected old Latin L{i}",
            )

        latin, english = submitted, t["modern_english"]
        if i in fixes:
            fix = fixes[i]
            require(
                fix["letter_ref"] == row["ref_id"]
                and fix["collection"] == row["collection"],
                "Correction identity",
            )
            if fix["requires_latin_patch"]:
                latin = replace_once(latin, fix["latin_old"], fix["latin_new"])
            english = replace_once(english, fix["old_english"], fix["new_english"])
        edition = patch.get("source_edition")
        if not edition:
            pages = patch["pages"]
            edition = f"{patch['edition']}, {patch['unit']}, pp. {pages[0]}–{pages[-1]}"
        fields = {
            "latin_text": latin,
            "modern_english": english,
            "source_url": patch["source"],
            "translation_source": "roman_letters_project",
        }
        if row["translation_source"] != "roman_letters_project":
            note = f"Latin checked against {edition}. Roman Letters project translation drafted with gpt-6.2-sol and revised with gpt-6.2-astra. The collection passed an independent gross-error audit."
            fields["interesting_note"] = "\n\n".join(
                filter(None, (row["interesting_note"], note))
            )
        if (
            row["english_text"]
            and (row["source_url"] or "").startswith("https://www.newadvent.org/")
            and not row["translation_url"]
        ):
            fields["translation_url"] = row["source_url"]
        after = {k: v for k, v in fields.items() if v != row[k]}
        old = {k: row[k] for k in after}
        require(after, f"Already identical in every field L{i}")
        evidence = {
            "worklist_id": i,
            "collection": w["collection"],
            "source_file": t["replacement_source"],
            "source_url": patch["source"],
            "edition": edition,
            "text_basis": patch.get("text_basis", edition),
            "submitted_source_sha256": digest(submitted),
            "source_sha256": digest(latin),
            "submitted_english_sha256": digest(t["modern_english"]),
            "english_sha256": digest(english),
            "translator": t["translator"],
            "notes": t["notes"],
            "audit_correction": fixes.get(i),
        }
        entries.append(
            {
                "table": "letters",
                "id": physical,
                "ref_id": row["ref_id"],
                "before": old,
                "after": after,
                "old_value_sha256": {k: digest(v) for k, v in old.items()},
                "evidence": evidence,
            }
        )
    resolved = set(by_id) | {e["id"] for e in entries}
    require(
        len({e["id"] for e in entries}) == 156
        and accepted == previous_ids
        and set(map(int, wave4["held"])) <= resolved,
        "Base scope",
    )
    entries.sort(key=lambda e: e["id"])
    write_rows(db, entries, "after")
    queues = {}
    for name in wave4["queues"]:
        raw = (ROOT / name).read_bytes()
        removed = [
            s
            for s in raw.decode().splitlines(keepends=True)[1:]
            if int(s.split(",", 1)[0]) in resolved
        ]
        queues[name] = {
            "before": sha(raw),
            "after": sha(queue_bytes(raw, removed, [])),
            "removed": removed,
            "added": [],
        }
    files = [direction / f for f in sources] + [
        batch / f
        for f in (
            "translations.jsonl",
            "worklist.csv",
            "PROGRESS.md",
            "audit/AUDIT.md",
            "audit/work/gate_stats.json",
            "audit/corrections.jsonl",
        )
    ]
    header = {
        "before": before,
        "after": fingerprint(db),
        "queues": queues,
        "already_applied_latin": sorted(accepted),
        "inputs": {
            str(f.relative_to(direction)): sha(f.read_bytes()) for f in sorted(files)
        },
    }
    raw = b"".join(
        (json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        for r in [header, *entries]
    )
    (HERE / "changes.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (HERE / "journal.sha256").write_text(sha(raw) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", type=Path)
    prepare(parser.parse_args().direction.resolve())
