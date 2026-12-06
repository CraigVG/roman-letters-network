"""Reconstruct the wave 3 journal from the base catalogue and the two audited packets."""

import argparse
import csv
import gzip
import io
import json
import sqlite3
from pathlib import Path

from apply_wave3 import (
    HERE,
    ROOT,
    digest,
    fingerprint,
    queue_bytes,
    require,
    sha,
    write_rows,
)


def records(path):
    return [json.loads(line) for line in path.read_text().splitlines()]


def csv_bytes(fields, rows):
    buf = io.StringIO(newline="")
    writer = csv.DictWriter(buf, fields, lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue().encode()


def stage(base):
    review = base / "review_neon"
    patches = {p["letter_id"]: p for p in records(base / "patches.jsonl")}
    require(
        len(patches) == 168
        and sha((base / "patches.jsonl").read_bytes())
        == "3d626396c0203bbb2d53d0bbb4e6747a368a7e2cd17c90ba194a347147ab9a8e",
        "Unreviewed packet",
    )
    rules = json.loads((review / "work/stats.json").read_text())["dispositions_168"]
    verdicts = {p["letter_id"]: p for p in records(review / "verdicts.jsonl")}
    copies = set(rules["isidore_collatio_duplicates_valid_text"])
    matches = json.loads((review / "work/isidore_full_dups.json").read_text())
    aliases = {
        r["letter_id"]: r["matches"][0]["db_id"]
        for r in matches
        if r["letter_id"] in copies and len(r["matches"]) == 1
    }
    require(len(aliases) == len(copies) == 30, "Ambiguous duplicate")
    aliases[292] = 14713
    safe = set(rules["safe_to_apply_distinct_letters"])
    checked = {i for i in safe if patches[i]["collection"] == "synesius_cyrene"}
    require(
        checked == {6504, 6505, 6515, 6533, 6564, 6566}
        and all(
            verdicts[i]["pool"] == "primary_sample"
            and verdicts[i]["verdict"] == "correct"
            and "line-by-line against Hercher" in verdicts[i]["evidence"]
            for i in checked
        ),
        "Missing visual verdict",
    )
    fresh = {r["letter_id"]: r for r in records(HERE / "synesius_recheck.jsonl")}
    require(
        set(fresh) == set(rules["exclude_ocr_corruption"]) - {196, 17969},
        "Unreviewed Synesius scope",
    )
    five = {
        r["letter_id"]: r for r in records(review / "synesius_transcriptions.jsonl")
    }
    require(set(five) == {6490, 6530, 6543, 6553, 6565}, "Five-letter witness scope")
    src = sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    )
    db = sqlite3.connect(":memory:")
    src.backup(db)
    src.close()
    db.row_factory = sqlite3.Row
    original = fingerprint(db)
    require(
        original == "f479e976afe6df0c907e858c6c215615a034b892a11f58151c86434e15702f4f",
        "Require wave 2 catalogue",
    )
    rows = {r["id"]: r for r in db.execute("SELECT * FROM letters")}

    def route(i):
        r = rows[i]
        count = db.execute(
            "SELECT COUNT(*) FROM letters WHERE collection=? AND letter_number=?",
            (r["collection"], r["letter_number"]),
        ).fetchone()[0]
        key = r["route_slug"] or (r["ref_id"] if count > 1 else r["letter_number"])
        return f"/letters/{r['collection']}/{key}/"

    entries, work = [], []

    def add(i, action, fields, note, evidence):
        row = rows[i]
        prior_note = row["interesting_note"]
        if action == "recover_original" and (prior_note or "").startswith(
            "Editorial material. PG 78, apparatus,"
        ):
            location = (
                prior_note.split("The apparatus quotes", 1)[0]
                .removeprefix("Editorial material. ")
                .strip()
                .rstrip(".")
            )
            prior_note = f"The former catalogue entry described an apparatus passage ({location})."
        fields["interesting_note"] = "\n\n".join(filter(None, (prior_note, note)))
        after = {k: v for k, v in fields.items() if v != row[k]}
        before = {k: row[k] for k in after}
        entries.append(
            {
                "id": i,
                "table": "letters",
                "ref_id": row["ref_id"],
                "route": route(i),
                "action": action,
                "before": before,
                "after": after,
                "old_value_sha256": {k: digest(v) for k, v in before.items()},
                "evidence": evidence,
            }
        )
        if "latin_text" in after and after["latin_text"] is not None:
            work.append(
                {
                    "id": i,
                    "collection": row["collection"],
                    "ref_id": row["ref_id"],
                    "route": route(i),
                    "source_sha256": digest(after["latin_text"]),
                    "edition": evidence["reference"],
                    "modern_present": bool(row["modern_english"]),
                    "action": "retranslate" if row["modern_english"] else "translate",
                }
            )

    for i, p in patches.items():
        row = rows[i]
        old = row["latin_text"]
        require(
            row["ref_id"] == p["ref_id"]
            and row["collection"] == p["collection"]
            and p["field"] == "latin_text"
            and (old is None) == p["old_value_is_null"]
            and p["old_value_sha256"] == digest(old)
            and p["new_value_sha256"] == digest(p["new_value"])
            and p["old_value_fingerprint_sha256"]
            == sha(b"null" if old is None else b"string\0" + old.encode()),
            f"Input guards L{i}",
        )
        if i in aliases:
            target = aliases[i]
            require(rows[target]["latin_text"], f"Missing canonical witness L{target}")
            ref = rows[target]["ref_id"]
            note = f"The original is available under the canonical reference {ref} (L{target})."
            if i == 292:
                note += " Procopius of Gaza addressed this Greek letter to an Egyptian Hieronymus."
            add(
                i,
                "duplicate_reference",
                {"source_url": route(target), "latin_text": None},
                note,
                {
                    "canonical_id": target,
                    "canonical_ref": ref,
                    "reference": p["reference"],
                    "edition_url": p["source"],
                },
            )
            continue
        if i == 17969:
            continue
        evidence = {
            k: p.get(k)
            for k in (
                "reference",
                "source",
                "transcription",
                "identification_evidence",
                "new_value_sha256",
            )
        }
        if i in verdicts:
            evidence["verdict"] = verdicts[i]
        body = p["new_value"]
        if i == 196:
            require(body.count("super mei ori meo") == 1, "Jerome lemma")
            body = body.replace("super mei ori meo", "super mel ori meo")
            evidence["adopted_reading"] = (
                "Hilberg CSEL 54, p. 266 line 1: super mel ori meo."
            )
        elif i in fresh:
            witness = fresh[i]
            body = "".join(part["text"] for part in witness["hercher_pages"])
            require(digest(body) == witness["sha256"], f"Hercher transcription L{i}")
            evidence.update(
                source=witness["hercher_pages"][0]["url"]
                .replace("/download/", "/details/")
                .replace(".jpg", "/mode/1up"),
                transcription="synesius_recheck.jsonl",
                identification_evidence=witness["collation"],
                previous_ocr_excluded=True,
            )
        else:
            require(i in safe, f"Outside safe list L{i}")
        note = f"Original text from {evidence['reference']}."
        if i == 6505:
            note += " The reading ὑμῶν follows PG 66. Hercher prints ἡμῶν."
        add(
            i,
            "recover_original",
            {"latin_text": body, "source_url": evidence["source"]},
            note,
            evidence,
        )
    for i, r in five.items():
        require(
            rows[i]["latin_text"] is None
            and rows[i]["ref_id"] == r["ref_id"]
            and digest(r["greek_text"]) == r["sha256"],
            f"Facsimile guard L{i}",
        )
        ref = f"Hercher, Epistolographi Graeci (1873), pp. {r['hercher_pages']}"
        leaf = int(r["hercher_pages"].split("-")[0]) + 93
        note = f"Greek transcribed from {ref} and checked against PG 66, cols. {r['pg66_columns']}."
        if r["uncertainties"]:
            note += (
                " Square brackets with a question mark identify an uncertain reading."
            )
        add(
            i,
            "recover_original",
            {
                "latin_text": r["greek_text"],
                "source_url": f"https://archive.org/details/epistolographoih00hercuoft/page/n{leaf}/mode/1up",
            },
            note,
            dict(reference=ref, **{k: v for k, v in r.items() if k != "greek_text"}),
        )
    phrase = "εἰ ὁ δῶρον παρέχων"
    require(rows[17422]["latin_text"].count(phrase) == 1, "Isidore lemma")
    add(
        17422,
        "repair_original",
        {
            "latin_text": rows[17422]["latin_text"].replace(
                phrase, "εἰ ὁ ὕδωρ παρέχων"
            ),
            "source_url": patches[17969]["source"],
        },
        "PG 78, IV.118, col. 1193A reads ὕδωρ (water). The modern English still reads “a gift” at this point and awaits revision.",
        {
            "reference": "Migne, PG 78 IV.118, col. 1193A",
            "witness": "Leaf 593; Greek ὕδωρ, facing Latin aquam.",
        },
    )
    add(
        16969,
        "flag_split_repair",
        {},
        "This witness combines Isidore II.131 and II.132. The clean text of II.131 is available at isidore_pelusium.ep.478 (L8835). The boundary and the corresponding English await editorial repair.",
        {
            "reference": "Migne, PG 78 II.131–132",
            "related_id": 8835,
            "disposition": "split repair pending",
        },
    )
    entries.sort(key=lambda x: x["id"])
    work.sort(key=lambda x: x["id"])
    require(len(entries) == 174 and len(work) == 142, "Wave 3 scope")
    write_rows(db, entries, "after")
    queue_paths = [
        "RETRANSLATE_QUEUE.csv",
        "data/source_maps/phase2abc/retranslation_queue.csv",
    ]
    queues = {}
    for name in queue_paths:
        raw = (ROOT / name).read_bytes()
        lines = raw.decode().splitlines(keepends=True)[1:]
        removes = [s for s in lines if int(s.split(",", 1)[0]) in aliases]
        additions = []
        if name == queue_paths[1]:
            known = {int(s.split(",", 1)[0]) for s in lines}
            quarantine = {
                int(r["id"]) for r in csv.DictReader((ROOT / queue_paths[0]).open())
            }
            for w in work:
                i = w["id"]
                if i not in known and i not in quarantine:
                    additions.append(
                        f"{i},{w['collection']},prepare audited translation from verified witness,{w['modern_present']},False,Wave 3 corrected original\n"
                    )
        after = queue_bytes(raw, removes, additions)
        queues[name] = {
            "before": sha(raw),
            "after": sha(after),
            "removed": removes,
            "added": additions,
        }
    files = [
        base / "patches.jsonl",
        base / "REPORT.md",
        review / "REVIEW.md",
        review / "verdicts.jsonl",
        review / "synesius_transcriptions.jsonl",
        review / "work/stats.json",
        review / "work/isidore_full_dups.json",
    ]
    work_raw = csv_bytes(work[0].keys(), work)
    header = {
        "before": original,
        "after": fingerprint(db),
        "inputs": {str(f.relative_to(base)): sha(f.read_bytes()) for f in files},
        "scans_sha256": sha((HERE / "synesius_recheck.jsonl").read_bytes()),
        "worklist_sha256": sha(work_raw),
        "queues": queues,
        "held": {
            "17969": "Rejected corrupt Collatio patch. Canonical L17422 corrected; do not translate this appendix record."
        },
    }
    raw = b"".join(
        (json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        for r in [header, *entries]
    )
    (HERE / "changes.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (HERE / "journal.sha256").write_text(sha(raw) + "\n")
    (HERE / "retranslation.csv").write_bytes(work_raw)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("recovery_packet", type=Path)
    stage(parser.parse_args().recovery_packet.resolve())
