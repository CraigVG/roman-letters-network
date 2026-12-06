"""Compile the Gregory-only release from the audited batch against the wave 3 base."""

import argparse
import csv
import difflib
import gzip
import json
import sqlite3
from pathlib import Path

from apply_wave4 import (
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
    require(text.count(old) == 1, f"Expected unique anchor {old!r}")
    return text.replace(old, new)


def differences(old, new):
    left, right = old.split(), new.split()
    return [
        [left[a:b], right[c:d]]
        for op, a, b, c, d in difflib.SequenceMatcher(
            None, left, right, autojunk=False
        ).get_opcodes()
        if op != "equal"
    ]


def compile_packet(direction):
    batch = direction / "retranslate/batch1-v2"
    sf = direction / "retranslate/batch1/source-fix"
    with (batch / "worklist.csv").open(newline="") as f:
        work = [r for r in csv.DictReader(f) if r["collection"] == "gregory_great"]
    translations = {
        r["id"]: r
        for r in lines(batch / "translations.jsonl")
        if r["collection"] == "gregory_great"
    }
    require(
        len(work) == len(translations) == 70
        and set(translations) == {int(w["id"]) for w in work},
        "Gregory scope",
    )
    sources = {
        name: lines(direction / name) for name in {r["patch_file"] for r in work}
    }
    cleanup = {
        p["letter_id"]: p["new_value"] for p in lines(sf / "cleanup/patches.jsonl")
    }
    fixes = [
        r
        for r in lines(batch / "audit/corrections.jsonl")
        if r["collection"] == "gregory_great"
    ]
    gate = json.loads((batch / "audit/work/gate_stats.json").read_text())[
        "full_sample"
    ]["gregory_great"]
    require(
        gate["gate_pass"]
        and (gate["n"], gate["substantive_total"], gate["regressions"]) == (36, 0, 0),
        "Gregory gate",
    )
    db = sqlite3.connect(":memory:")
    with sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    ) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    before = fingerprint(db)
    prev = json.loads(
        gzip.decompress(
            (HERE.parent / "import_wave3/changes.jsonl.gz").read_bytes()
        ).splitlines()[0]
    )
    require(before == prev["after"], "Expected wave 3 catalogue")
    entries, held, resolved = [], {}, set()
    for w in work:
        batch_id, i = int(w["id"]), int(w["patch_letter_id"])
        t = translations[batch_id]
        p = sources[w["patch_file"]][int(w["line"]) - 1]
        row = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        require(
            row["collection"] == "gregory_great"
            and row["ref_id"] == p["ref_id"]
            and p["letter_id"] == i
            and p["field"] == "latin_text"
            and t["source_field_used"] == "verified_latin_patch"
            and str(t["letter_number"]) == w["letter_number"]
            and t["replacement_source"]
            == f"{w['patch_file']}#L{w['line']} (letter_id={i})",
            f"Identity L{i}",
        )
        if batch_id != i:
            alias = db.execute(
                "SELECT * FROM letters WHERE id=?", (batch_id,)
            ).fetchone()
            require(
                (batch_id, i) == (10269, 9812)
                and alias["latin_text"] is None
                and alias["source_url"] == "/letters/gregory_great/4104/"
                and str(alias["letter_number"]) == w["letter_number"],
                "Canonical alias",
            )
        else:
            require(str(row["letter_number"]) == w["letter_number"], f"Number L{i}")
        raw = p["new_value"]
        require(
            digest(row["latin_text"]) == p["old_value_sha256"]
            and p["old_value_is_null"] == (row["latin_text"] is None)
            and digest(raw) == p["new_value_sha256"] == w["patch_sha256"],
            f"Latin guard L{i}",
        )
        prompt_latin = latin = raw
        punctuation = []
        for change in filter(None, t["notes"].split(", ")):
            old, new = change.split(" → ")
            prompt_latin = replace_once(prompt_latin, old, new)
            if (i, old, new) != (9784, "excitavi?", "excitavi."):
                latin = replace_once(latin, old, new)
                punctuation.append([old, new])
        drift = i in cleanup and cleanup[i] != raw and cleanup[i] != prompt_latin
        english = t["modern_english"]
        applied = [c for c in fixes if c["db_id"] == batch_id]
        for c in applied:
            require(c["letter_ref"] == row["ref_id"], "Correction identity")
            english = replace_once(english, c["old_english"], c["new_english"])
        if drift:
            held[i] = {
                "ref_id": row["ref_id"],
                "drift": differences(prompt_latin, cleanup[i]),
                "validated_punctuation": punctuation,
                "english_corrections": applied,
                "prepared_latin": latin,
                "prepared_english": english,
                "submitted_latin_sha256": digest(raw),
                "used_latin_sha256": digest(prompt_latin),
                "cleanup_latin_sha256": digest(cleanup[i]),
                "wave3_row_sha256": sha(
                    json.dumps(list(row), ensure_ascii=False).encode()
                ),
            }
            continue
        if i == 715:
            latin = replace_once(
                latin, "ordinari vero nullo tempore", "ordinari. Si vero nullo tempore"
            )
        edition = (
            p.get("source_edition")
            or f"{p['edition']}, Registrum {p['unit']}, pp. {p['pages'][0]}–{p['pages'][-1]}"
        )
        note = f"Latin text from {edition}. Roman Letters project translation drafted with gpt-6.2-sol and revised with gpt-6.2-astra. The Gregory collection passed an independent cross-provider batch audit."
        after = dict(
            latin_text=latin,
            modern_english=english,
            source_url=p["source"],
            translation_source="roman_letters_project",
            interesting_note="\n\n".join(filter(None, [row["interesting_note"], note])),
        )
        if (
            row["english_text"]
            and (row["source_url"] or "").startswith("https://www.newadvent.org/")
            and not row["translation_url"]
        ):
            after["translation_url"] = row["source_url"]
        after = {k: v for k, v in after.items() if v != row[k]}
        old = {k: row[k] for k in after}
        entries.append(
            dict(
                table="letters",
                id=i,
                ref_id=row["ref_id"],
                before=old,
                after=after,
                old_value_sha256={k: digest(v) for k, v in old.items()},
                evidence=dict(
                    batch_id=batch_id,
                    edition=edition,
                    source=p["source"],
                    input=t["replacement_source"],
                    patch_sha256=w["patch_sha256"],
                    translator=t["translator"],
                    submitted_english_sha256=digest(t["modern_english"]),
                    punctuation=punctuation,
                    english_corrections=applied,
                ),
            )
        )
        resolved.update((batch_id, i))
    require(
        set(held) == {9674, 9753, 9784, 9796, 9895, 10295}
        and len({e["id"] for e in entries}) == 64,
        "Expected drift holds",
    )
    require(
        sum(len(e["evidence"]["punctuation"]) for e in entries) == 10
        and sum(len(v["validated_punctuation"]) for v in held.values()) == 6
        and "excitavi?" in held[9784]["prepared_latin"],
        "Punctuation scope",
    )
    entries.sort(key=lambda e: e["id"])
    write_rows(db, entries, "after")
    queues = {}
    for name in (
        "RETRANSLATE_QUEUE.csv",
        "data/source_maps/phase2abc/retranslation_queue.csv",
    ):
        raw = (ROOT / name).read_bytes()
        removed = [
            line
            for line in raw.decode().splitlines(keepends=True)[1:]
            if int(line.split(",", 1)[0]) in resolved
        ]
        queues[name] = dict(
            before=sha(raw),
            after=sha(queue_bytes(raw, removed, [])),
            removed=removed,
            added=[],
        )
    files = [direction / name for name in sources] + [
        batch / "worklist.csv",
        batch / "translations.jsonl",
        batch / "audit/corrections.jsonl",
        batch / "audit/AUDIT.md",
        batch / "audit/work/gate_stats.json",
        sf / "cleanup/patches.jsonl",
    ]
    header = dict(
        before=before,
        after=fingerprint(db),
        queues=queues,
        held=held,
        gate=gate,
        inputs={
            str(f.relative_to(direction)): sha(f.read_bytes()) for f in sorted(files)
        },
    )
    raw = b"".join(
        (json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        for r in [header, *entries]
    )
    (HERE / "changes.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (HERE / "journal.sha256").write_text(sha(raw) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("direction", type=Path)
    compile_packet(parser.parse_args().direction.resolve())
