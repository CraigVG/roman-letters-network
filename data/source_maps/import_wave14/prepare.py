"""Replay the ten approved round-three English substitutions against the deployed catalogue."""
import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from collections import defaultdict
from pathlib import Path

from apply_wave14 import HERE, ROOT, digest, fingerprint, require, sha, write_rows

AUDIT_COMMIT = "c4cec167b371200eb68c05de3b49c29889d1d9b3"
BASE = "e9cbcd3bad0208753fef292490e0725fddc4d609"
FIELDS = ("latin_text", "english_text", "modern_english")


def prepare(folder, baseline):
    root = Path(subprocess.check_output(["git", "-C", folder, "rev-parse", "--show-toplevel"], text=True).strip())
    inputs = {}
    for name in ("fixes/translations.jsonl", "fixes/modernizations.jsonl", "review_neon/verdicts.csv", "review_neon/REVIEW.md"):
        path = folder / name
        raw = path.read_bytes()
        require(raw == subprocess.check_output(["git", "-C", root, "show", f"{AUDIT_COMMIT}:{path.relative_to(root)}"]), f"Input drift: {name}")
        inputs[name] = sha(raw)
    baseline_blob = subprocess.check_output(["git", "rev-parse", f"{BASE}:data/roman_letters.db"], text=True).strip()
    require(subprocess.check_output(["git", "hash-object", baseline], text=True).strip() == baseline_blob, "Audit snapshot differs")
    db = sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro", uri=True) as source:
        source.backup(db)
    db.row_factory = sqlite3.Row
    db.execute("attach database ? as audit", (baseline.as_uri()+"?mode=ro&immutable=1",))
    prior = json.loads(gzip.decompress((HERE.parent/"import_wave12/changes.jsonl.gz").read_bytes()).splitlines()[0])
    before = fingerprint(db)
    require(before == prior["after"], "Expected wave 12 catalogue")
    browse = {r["id"]: r for r in json.loads((ROOT/"site/public/data/letters-index.json").read_text())["letters"]}
    approved = defaultdict(list)
    with (folder/"review_neon/verdicts.csv").open(newline="") as stream:
        verdicts = list(csv.DictReader(stream))
    require(sorted(int(v["queue_row"]) for v in verdicts) == list(range(1,11)), "Verdict coverage")
    for v in verdicts:
        require(v["verdict"] == "pass" and v["guards_verified"] == "true" and v["field"] == "modern_english", "Unexpected verdict")
        approved[int(v["id"])].append(v)
    seen, held, entries = set(), {}, []
    for kind in ("translations","modernizations"):
        for line in (folder/f"fixes/{kind}.jsonl").read_bytes().splitlines():
            r = json.loads(line)
            i = r["id"]
            current = db.execute("select * from letters where id=?", (i,)).fetchone()
            old = db.execute("select * from audit.letters where id=?", (i,)).fetchone()
            require(i not in seen and i in approved and current and old and r["snapshot"] == BASE and
                    old["ref_id"] == r["ref_id"] and old["collection"] == r["collection"] and old["letter_number"] == r["letter_number"], f"Identity L{i}")
            seen.add(i)
            require(r["guards"] == {k:digest(old[k]) for k in FIELDS} and r["target_fields"] == ["modern_english"]
                    and r["replaced_field_sha256"] == {"modern_english":digest(old["modern_english"])}
                    and r["source_sha256"] == digest(old[r["source_field_used"]]), f"Snapshot guard L{i}")
            if kind == "modernizations":
                require(r["modern_english"] == r["translation"], f"Alias L{i}")
            else:
                require(r["passes"]["final_sha256"] == r["output_sha256"] and r["translation_input_sha256"] == r["source_sha256"], f"Pass hashes L{i}")
            text = old["modern_english"]
            for change in approved[i]:
                require(change["ref_id"] == r["ref_id"] and change["collection"] == r["collection"] and text.count(change["old"]) == 1, f"Ambiguous substitution L{i}")
                text = text.replace(change["old"], change["new"], 1)
            require(text == r["translation"] and digest(text) == r["output_sha256"], f"Replay mismatch L{i}")
            changed = [k for k in old.keys() if current[k] != old[k]]
            if changed:
                held[i] = changed
                continue
            b = browse[i]
            require(b["c"] == current["collection"] and b["n"] == current["letter_number"], f"Reader identity L{i}")
            route = f"/letters/{b['c']}/{b.get('k') or b['n']}/"
            entries.append(dict(table="letters", id=i, ref_id=r["ref_id"], before={"modern_english":current["modern_english"]},
                                after={"modern_english":text}, old_value_sha256=r["guards"],
                                evidence=dict(kind=kind, route=route, supplied_route=r["route"], output_sha256=r["output_sha256"],
                                              source_sha256=r["source_sha256"], substitutions=approved[i])))
    require(seen == set(approved) == {846,883,885,9826,13487,17123}, "Import scope")
    entries.sort(key=lambda e:e["id"])
    for name, info in prior["queues"].items():
        require(sha((ROOT/name).read_bytes()) == info["after"],f"Queue drift {name}")
    queues = {name:dict(before=info["after"],after=info["after"],removed=[],added=[]) for name,info in prior["queues"].items()}
    write_rows(db,entries,"after")
    header = dict(before=before, after=fingerprint(db), inputs=inputs, queues=queues, held=held, audit_blob=baseline_blob)
    raw = b"".join((json.dumps(r, ensure_ascii=False, separators=(",",":"))+"\n").encode() for r in [header,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print(f"{len(entries)} guarded rows; holds {held}.")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("baseline",type=Path)
    args=p.parse_args()
    prepare(args.folder.resolve(),args.baseline.resolve())
