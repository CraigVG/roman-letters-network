"""Prepare the Hilberg corrections and English replacements for the wave 8 catalogue."""
import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

from apply_wave9 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

BASE = "d66b3287b7e646848bef56f9fedbf4b2c1c8d1ee"
PACKET_SHA = {"source_patches.jsonl": "16423961f587d35c75d251e19e286190cc8516c8a16663ad3073d8e90a607b9d",
              "translations.jsonl": "c1de5edd1c777dc2340a8e5b42b2bafefaec6173db6f35757e788c30a5f540a8"}


def packet_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def wave_rows(wave):
    raw = gzip.decompress((HERE.parent/f"import_wave{wave}"/"changes.jsonl.gz").read_bytes())
    header, *rows = map(json.loads, raw.splitlines())
    return header, {r["id"]: r for r in rows}


def prepare(folder):
    require(all(sha((folder/name).read_bytes()) == value for name,value in PACKET_SHA.items()), "Packet hashes")
    pinned_path = folder.parent/"work/.cache"/f"main-{BASE}.db"
    expected_blob = subprocess.check_output(["git", "rev-parse", f"{BASE}:data/roman_letters.db"], text=True).strip()
    require(subprocess.check_output(["git","hash-object",pinned_path],text=True).strip() == expected_blob, "Audit baseline")
    db = sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro",uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    db.execute("ATTACH DATABASE ? AS pinned", (pinned_path.as_uri()+"?mode=ro&immutable=1",))
    prior,_ = wave_rows(8)
    _,wave5 = wave_rows(5)
    before = fingerprint(db)
    require(before == prior["after"], "Expected wave 8 catalogue")
    patches = packet_rows(folder/"source_patches.jsonl")
    translations = packet_rows(folder/"translations.jsonl")
    english = {r["id"]: r for r in translations}
    main = {r["id"]: r for r in patches if "main" in r["targets"]}
    ids = {r["id"] for r in patches} | english.keys()
    require(len(ids)==98 and len(patches)==109 and len(main)==69 and len(english)==len(translations)==82, "Import scope")
    with (folder.parent/"review_neon/checks.csv").open() as stream:
        fixes = [r for r in csv.DictReader(stream) if r["status"] == "missed_error"]
    require(len(fixes)==1 and fixes[0]["locus"]=="191-11" and fixes[0]["new_text"]=="extremum cludit alfabetum", "Review correction")
    correction = fixes[0]
    entries, preserved = [], {}
    for i in sorted(ids):
        row = db.execute("SELECT * FROM letters WHERE id=?", (i,)).fetchone()
        old = db.execute("SELECT * FROM pinned.letters WHERE id=?", (i,)).fetchone()
        require(row and old and tuple(row)==tuple(old), f"Row changed after audit L{i}")
        route = f"/letters/{row['collection']}/{row['route_slug'] or row['letter_number']}/"
        source = row["latin_text"]
        evidence = {"route":route, "collection":row["collection"]}
        fields = {}
        patch = main.get(i)
        t = english.get(i)
        if patch:
            require(patch["ref_id"] == row["ref_id"] and patch["route"] == route and patch["field"] == "latin_text"
                    and digest(source) == patch["old_value_sha256"], f"Latin guard L{i}")
            for edit in patch["changes"]:
                require(source.count(edit["old"]) == 1, f"Ambiguous {edit['locus']}")
                source = source.replace(edit["old"],edit["new"],1)
            require(source == patch["new_value"] and digest(source)==patch["new_value_sha256"], f"Latin replay L{i}")
            evidence["source_patch"] = {k:v for k,v in patch.items() if k!="new_value"}
            fields["latin_text"] = source
        elif not t:
            require(i in wave5 and wave5[i]["after"].get("latin_text") == source, f"Unexplained edition L{i}")
            preserved[i] = {"ref_id":row["ref_id"],"sha256":digest(source),"source_url":row["source_url"],
                            "reason":"Wave-3-only patch; wave 5 imported Goldbacher."}
            continue
        if t:
            require(t["field"]=="modern_english" and "main" in t["targets"] and t["ref_id"]==row["ref_id"]
                    and t["route"]==route and digest(row["modern_english"])==t["old_value_sha256"]
                    and source and digest(source) in (t["source_sha256"],t["alternate_source_sha256"])
                    and digest(t["final"]) == t["new_value_sha256"], f"English guard L{i}")
            fields["modern_english"] = t["final"]
            evidence["translation"] = {k:v for k,v in t.items() if k!="final"}
            if row["collection"] == "jerome":
                fields["translation_source"] = "roman_letters_project"
            else:
                note = "The Roman Letters project revised this modern English against the corrected source. The earlier wording and revised passage are recorded in the wave 9 import journal."
                fields["interesting_note"] = "\n\n".join(filter(None,(row["interesting_note"],note)))
        if i == 191:
            require(patch and t and not t["changes"] and source.count(correction["old_text"])==1
                    and "works through the alphabet" in t["final"], "Jerome 30 dependency")
            fields["latin_text"] = source.replace(correction["old_text"],correction["new_text"],1)
            evidence["additional_source_correction"] = correction
        evidence["published_source_sha256"] = digest(fields.get("latin_text",source))
        after = {k:v for k,v in fields.items() if v!=row[k]}
        require(after and bool(patch)==("latin_text" in after) and bool(t)==("modern_english" in after),f"Expected write L{i}")
        guards = {k:digest(old[k]) for k in sorted({*after,"latin_text"})}
        entries.append(dict(table="letters",id=i,ref_id=row["ref_id"],before={k:row[k] for k in after},
                            after=after,old_value_sha256=guards,evidence=evidence))
    require(set(preserved)=={26,37,63,64,66} and Counter(e["evidence"]["collection"] for e in entries)
            == {"jerome":82,"augustine_hippo":8,"innocent_i":3}, "Final scope")
    queues = {}
    for name, info in prior["queues"].items():
        raw = (ROOT/name).read_bytes()
        require(sha(raw)==info["after"],f"Queue drift {name}")
        removed = [s for s in raw.decode().splitlines(keepends=True)[1:] if int(s.split(",",1)[0]) in english]
        queues[name] = dict(before=sha(raw),after=sha(queue_bytes(raw,removed,[])),removed=removed,added=[])
    write_rows(db,entries,"after")
    files = list(PACKET_SHA)+["MANIFEST.md","work/passages.jsonl","../review_neon/REVIEW.md","../review_neon/checks.csv"]
    header = dict(before=before,after=fingerprint(db),queues=queues,preserved_editions=preserved,
                  inputs={f:sha((folder/f).read_bytes()) for f in files})
    raw = b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in [header,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print(f"{len(entries)} changed records, {len(main)} Latin replacements, {len(english)} English replacements.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    prepare(parser.parse_args().folder.resolve())
