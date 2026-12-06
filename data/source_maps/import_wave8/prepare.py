"""Build the wave 8 source-repair journal against wave 7 and the pinned audit DB."""
import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from pathlib import Path

from apply_wave8 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

BASE_BLOB = "73af67071c35109a1d7e6745ee43bfd92709d0ec"
INPUTS = ("patches.jsonl", "translations.jsonl", "FIXES.md", "audit_neon/AUDIT.md", "audit_neon/checks.csv")
ENGLISH = {"english_text", "modern_english"}


def by_id(path):
    rows = [json.loads(s) for s in path.read_text().splitlines()]
    result = {r["id"]: r for r in rows}
    require(len(rows) == len(result), f"Duplicate IDs in {path}")
    return result


def prepare(folder, baseline):
    require(subprocess.check_output(["git", "hash-object", baseline], text=True).strip() == BASE_BLOB, "Audit baseline")
    db = sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro", uri=True) as src:
        src.backup(db)
    db.row_factory = sqlite3.Row
    db.execute("ATTACH DATABASE ? AS audit", (baseline.as_uri()+"?mode=ro",))
    previous = json.loads(gzip.decompress((HERE.parent/"import_wave7/changes.jsonl.gz").read_bytes()).splitlines()[0])
    wave6 = json.loads(gzip.decompress((HERE.parent/"import_wave6/changes.jsonl.gz").read_bytes()).splitlines()[0])
    before = fingerprint(db)
    require(before == previous["after"], "Expected wave 7 catalogue")
    patches = by_id(folder/INPUTS[0])
    translations = by_id(folder/INPUTS[1])
    require(set(patches) == {int(r["id"]) for r in wave6["skips"]} and len(patches) == 14, "Skipped route scope")
    targets = {(i,k) for i,p in patches.items() for k,d in p["english_decisions"].items() if d["action"] == "replace"}
    require(len(translations) == len(targets) == 10 and targets == {(i,k) for i,t in translations.items() for k in t["target_fields"]}, "Translation targets")
    with (folder/INPUTS[-1]).open() as stream:
        checks = list(csv.DictReader(stream))
    expected = {(i,k,p["route"],p["ref_id"],v) for i,p in patches.items()
                for k,v in [(p["field"],p["action"]),*((k,d["action"]) for k,d in p["english_decisions"].items())]}
    require(len(checks) == len(expected) == 42 and
            all(r["verdict"] == "PASS" and r["hash_ok"] == "True" and r["gross_errors"] == "0" for r in checks)
            and {(int(r["id"]),r["field"],r["route"],r["ref_id"],r["action"]) for r in checks} == expected, "Audit coverage")
    entries = []
    witnesses = {}
    for i,p in sorted(patches.items()):
        row = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        old = db.execute("SELECT * FROM audit.letters WHERE id=?", (i,)).fetchone()
        require(old and row and row["ref_id"] == old["ref_id"] == p["ref_id"] and
                p["route"].split("/")[2] == row["collection"], f"Identity L{i}")
        decisions = p["english_decisions"]
        require(p["field"] == "latin_text" and p["action"] == "replace" and set(decisions) == ENGLISH, f"Fields L{i}")
        guards = {"latin_text":p["old_value_sha256"], **{k:d["old_value_sha256"] for k,d in decisions.items()}}
        for k,v in guards.items():
            require(digest(old[k]) == v and digest(row[k]) == v, f"Guard drift L{i} {k}")
        require((row["latin_text"] is None) == (p["old_value_state"] == "SQL NULL") == (i == 13900), f"Original state L{i}")
        src = p["new_value"]
        require(digest(src) == p["new_value_sha256"], f"New original L{i}")
        if i == 732:
            require(src.count("atque Hortulani") == 1, "Hortulani anchor")
            src = src.replace("atque Hortulani", "itaque Hortulani")
        scan = p["facsimile"][0]["url"]
        fields = {"latin_text":src, "source_url":scan, "scan_url":scan}
        note = p["edition"] + "."
        if p.get("editorial_note"):
            note += " " + p["editorial_note"]
        if i == 13900:
            fields["scan_url"] = p["facsimile"][1]["url"]
        if row["collection"] == "gregory_great":
            fields["translation_url"] = row["translation_url"] or row["source_url"]
            note += " The earlier English follows the Maurist text in the NPNF translation."
        fields["interesting_note"] = "\n\n".join(filter(None, (old["interesting_note"], note)))
        for k,d in decisions.items():
            require(d["action"] in {"replace","keep","leave_null"} and
                    (d["action"] == "leave_null") == (row[k] is None), f"English state L{i} {k}")
        evidence = dict(patch={k:v for k,v in p.items() if k!="new_value"}, published_source_sha256=digest(src))
        if i in translations:
            t = translations[i]
            require(t["ref_id"] == p["ref_id"] and t["route"] == p["route"] and t["collection"] == row["collection"]
                    and t["letter_number"] == row["letter_number"] and t["source_field_used"] == "latin_text" and
                    t["source_sha256"] == t["translation_input_sha256"] == digest(src), f"Translation source L{i}")
            require(t["replaced_field_sha256"] == {k:guards[k] for k in t["target_fields"]} and
                    t["translation_sha256"] == digest(t["translation"]) and len(t["passes"]) == 1 and
                    t["passes"][0]["source_sha256"] == digest(src) and
                    (t["passes"][0]["revision_sha256"] == t["translation_sha256"] or (i == 722 and t["post_revision_edit"] and "granddaughters" in t["translation"])),
                    f"Translation verification L{i}")
            fields.update(dict.fromkeys(t["target_fields"],t["translation"]))
            fields["translation_source"] = "roman_letters_project"
            evidence["translation"] = {k:v for k,v in t.items() if k != "translation"}
            if "english_text" in t["target_fields"]:
                witnesses[str(i)] = {"sha256":t["translation_sha256"],"kind":"project"}
        for k in fields:
            require(digest(old[k]) == digest(row[k]), f"Additional field drift L{i} {k}")
            guards[k] = digest(old[k])
        after = {k:v for k,v in fields.items() if row[k]!=v}
        entries.append(dict(table="letters", id=i, ref_id=p["ref_id"], before={k:row[k] for k in after}, after=after,
                            old_value_sha256=guards, evidence=evidence))
    require(set(witnesses) == {"13900"}, "Earlier-field attribution")
    queues = {}
    for name,info in previous["queues"].items():
        raw = (ROOT/name).read_bytes()
        require(sha(raw) == info["after"], f"Queue drift {name}")
        removed = [s for s in raw.decode().splitlines(keepends=True)[1:] if int(s.split(",",1)[0]) in patches]
        added = []
        if name == "RETRANSLATE_QUEUE.csv":
            require({int(s.split(",",1)[0]) for s in removed} == {732,6458}, "Queue coverage")
            added = ["732,gregory_great,modern English left empty,Wave 8 verifies the complete historical English against MGH XIV.2.\n",
                     "6458,julian_emperor,modern English left empty,Wave 8 verifies Wright's published English against the surviving Latin.\n"]
        else:
            added = ["13900,fronto,complete audited translation in english_text,False,False,Wave 8 supplies the full project English and preserves the lacuna.\n"]
        queues[name] = dict(before=sha(raw),after=sha(queue_bytes(raw,removed,added)),removed=removed,added=added)
    write_rows(db, entries, "after")
    registry = (json.dumps(witnesses,indent=2)+"\n").encode()
    (HERE/"english_witnesses.json").write_bytes(registry)
    header = dict(before=before,after=fingerprint(db),queues=queues,audit_db_blob=BASE_BLOB,
                  inputs={f:sha((folder/f).read_bytes()) for f in INPUTS},witnesses_sha256=sha(registry))
    raw = b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in [header,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print("14 originals and all 28 English decisions verified against the audit baseline and wave 7.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    parser.add_argument("baseline", type=Path)
    a=parser.parse_args()
    prepare(a.folder.resolve(),a.baseline.resolve())
