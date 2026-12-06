"""Build the reversible gross-sweep journal from wave 5 and the audit's pinned DB."""

import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

from apply_wave6 import (
    HERE,
    ROOT,
    digest,
    fingerprint,
    queue_bytes,
    require,
    sha,
    write_rows,
)

BASE_BLOB = "73af67071c35109a1d7e6745ee43bfd92709d0ec"
EARLIER = "english_text"
MODERN = "modern_english"


def table(path):
    with path.open(newline="") as source:
        return list(csv.DictReader(source))


def prepare(packet, audit_db):
    require(
        subprocess.check_output(["git", "hash-object", audit_db], text=True).strip()
        == BASE_BLOB,
        "Expected d9dda526 audit database",
    )
    pinned = sqlite3.connect(audit_db.as_uri() + "?mode=ro", uri=True)
    pinned.row_factory = sqlite3.Row
    db = sqlite3.connect(":memory:")
    with sqlite3.connect(
        (ROOT / "data/roman_letters.db").as_uri() + "?mode=ro", uri=True
    ) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    before = fingerprint(db)
    prev = json.loads(
        gzip.decompress(
            (HERE.parent / "import_wave5/changes.jsonl.gz").read_bytes()
        ).splitlines()[0]
    )
    require(before == prev["after"], "Expected wave 5 catalogue")
    recs = [
        json.loads(line)
        for line in (packet / "translations.jsonl").read_text().splitlines()
    ]
    links = table(packet / "relink.csv")
    skips = table(packet / "skipped.csv")
    checks = table(packet / "audit_neon/checks.csv")
    require(
        Counter(r["record_type"] for r in checks)
        == {"translation": 60, "relink": 17, "skip": 14}
        and all(
            r["verdict"] == "PASS"
            and r["hash_ok"] == "True"
            and r["new_gross_errors"] == "0"
            for r in checks
        ),
        "Audit gate",
    )
    require(
        len(recs) == len({r["id"] for r in recs}) == 60
        and sum(len(r["target_fields"]) for r in recs) == 61
        and len(links) == 17
        and len(skips) == 14,
        "Packet scope",
    )

    def row(i, conn=db):
        result = conn.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        require(result is not None, f"Missing L{i}")
        return result

    holds = {}

    def guard(i, field, expected):
        if digest(row(i)[field]) != expected:
            holds.setdefault(i, []).append(field)

    for r in recs:
        i = r["id"]
        require(
            row(i)["ref_id"] == r["ref_id"]
            and set(r["replaced_field_sha256"])
            == set(r["target_fields"])
            <= {MODERN, EARLIER},
            f"Identity L{i}",
        )
        guard(i, "latin_text", r["source_sha256"])
        for k, h in r["replaced_field_sha256"].items():
            guard(i, k, h)
    dispositions = []
    for link in links:
        i = int(link["id"])
        guard(i, "latin_text", link["source_sha256"] or None)
        for k, h in json.loads(link["field_sha256"]).items():
            guard(i, k, h)
        if link["target_id"]:
            t = int(link["target_id"])
            require(row(t)["ref_id"] == link["target_ref_id"], f"Target identity L{t}")
            if digest(row(t)["latin_text"]) != (link["target_latin_sha256"] or None):
                holds.setdefault(i, []).append(f"target_L{t}_latin_text")
        dispositions.append(link)
    skip_ids = {int(r["id"]) for r in skips}
    require(not skip_ids & {r["id"] for r in recs}, "Skip overlap")
    for r in skips:
        guard(int(r["id"]), "latin_text", r["source_sha256"] or None)
    require(
        row(13317, pinned)[EARLIER] is None, "Expected empty audit-era transfer target"
    )
    guard(13317, EARLIER, None)
    if 13317 in holds or 13183 in holds:
        for i in (13183, 13317):
            holds.setdefault(i, []).append("paired witness transfer")
    entries = []
    witnesses = {}

    def add(i, fields, evidence):
        old = row(i, pinned)
        for k in fields:
            guard(i, k, digest(old[k]))
        if i in holds:
            return
        after = {k: v for k, v in fields.items() if row(i)[k] != v}
        require(after and i not in skip_ids, f"Invalid write L{i}")
        entries.append(
            dict(
                table="letters",
                id=i,
                ref_id=row(i)["ref_id"],
                before={k: row(i)[k] for k in after},
                after=after,
                old_value_sha256={k: digest(old[k]) for k in after},
                evidence=evidence,
            )
        )

    for r in recs:
        i = r["id"]
        if i in holds:
            continue
        text = r["translation"]
        if i == 4657:
            require(text.count("icy very fibres") == 1, "Sidonius audit anchor")
            text = text.replace("icy very fibres", "very icy fibres")
        fields = dict.fromkeys(r["target_fields"], text)
        if MODERN in fields or row(i)[MODERN] is None:
            fields["translation_source"] = "roman_letters_project"
        if i == 7851:
            fields["interesting_note"] = (
                "Modern English translated from Eulogikon’s Greek text of Förster by the Roman Letters project. Drafted with gpt-6.2-sol and revised with gpt-6.2-astra. The full letter was independently audited."
            )
        if i == 8579:
            fields["interesting_note"] = (
                "The Greek is PG II.212 to Theognostus. Both English renderings are Roman Letters project translations from the Greek."
            )
        ev = {k: v for k, v in r.items() if k != "translation"}
        ev.update(
            submitted_sha256=digest(r["translation"]), published_sha256=digest(text)
        )
        add(i, fields, ev)
        if i not in holds and EARLIER in fields:
            witnesses[str(i)] = {"sha256": digest(text), "kind": "project"}
    if 13183 not in holds and 13317 not in holds:
        old = row(13183)[EARLIER]
        require(
            old.startswith("DCXCVII (Fam. VI, 1)") and old.count("(Fam. VI, 1)") == 1,
            "Shuckburgh header",
        )
        text = old.replace("(Fam. VI, 1)", "(Fam. XI, 1)", 1)
        add(
            13317,
            {EARLIER: text},
            dict(
                action="transfer",
                from_id=13183,
                source_field_sha256=digest(old),
                published_sha256=digest(text),
            ),
        )
        witnesses["13317"] = {"sha256": digest(text), "kind": "shuckburgh"}
    entries.sort(key=lambda e: e["id"])
    write_rows(db, entries, "after")
    queues = {}
    for name in prev["queues"]:
        raw = (ROOT / name).read_bytes()
        require(
            sha(raw) == prev["queues"][name]["after"], f"Wave 5 queue changed: {name}"
        )
        remove = []
        additions = []
        if name.endswith("phase2abc/retranslation_queue.csv"):
            for s in raw.decode().splitlines(keepends=True)[1:]:
                i = int(s.split(",", 1)[0])
                if i == 4763 and i not in holds:
                    remove.append(s)
                if i == 7687 and i not in holds:
                    remove.append(s)
                    additions.append(
                        "7687,alcuin_york,complete audited translation in english_text,False,False,Wave 6 supplies full English in the catalogue English tab\n"
                    )
        queues[name] = dict(
            before=sha(raw),
            after=sha(queue_bytes(raw, remove, additions)),
            removed=remove,
            added=additions,
        )
    files = [
        "translations.jsonl",
        "relink.csv",
        "skipped.csv",
        "PROGRESS.md",
        "audit_neon/AUDIT.md",
        "audit_neon/checks.csv",
    ]
    witness_bytes = (json.dumps(witnesses, indent=2, sort_keys=True) + "\n").encode()
    (HERE / "english_witnesses.json").write_bytes(witness_bytes)
    header = dict(
        before=before,
        after=fingerprint(db),
        queues=queues,
        inputs={n: sha((packet / n).read_bytes()) for n in files},
        holds=holds,
        skips=skips,
        relinks=dispositions,
        witnesses_sha256=sha(witness_bytes),
        audit_db_blob=BASE_BLOB,
    )
    raw = b"".join(
        (json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n").encode()
        for r in [header, *entries]
    )
    (HERE / "changes.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
    (HERE / "journal.sha256").write_text(sha(raw) + "\n")
    print(f"{len(entries)} changed rows; drift holds: {holds}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("packet", type=Path)
    parser.add_argument("audit_db", type=Path)
    args = parser.parse_args()
    prepare(args.packet.resolve(), args.audit_db.resolve())
