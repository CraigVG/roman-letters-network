"""Check the final 28 against the audit snapshot and wave 11, then prepare a reversible journal."""
import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

from apply_wave12 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

AUDIT_COMMIT = "0d2f954d0a2eec1f4973bd31de4f64a710d9c4e3"
AUDIT_DB = "5a71094bd8f89ab26d9eed216e2a0dbeea3876e0"
LEO_SUBMITTED = "that loving‑kindness must not be forgotten, even if the error is dispelled."
LEO_PUBLISHED = "that loving‑kindness must not be forgotten if the error is dispelled."


def records(path):
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_bytes().splitlines()]
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def prepare(folder, baseline):
    require(subprocess.check_output(["git","hash-object",baseline],text=True).strip()==AUDIT_DB,"Pinned database differs")
    discovery = Path(subprocess.check_output(["git","-C",folder,"rev-parse","--show-toplevel"],text=True).strip())
    inputs = {}
    for name in ("translations.jsonl","modernizations.jsonl","review_neon/verdicts.csv","review_neon/REVIEW.md",
                 "CHANGES.csv","../../work/source_witnesses.jsonl"):
        p=(folder/name).resolve()
        raw=p.read_bytes()
        require(raw==subprocess.check_output(["git","-C",discovery,"show",f"{AUDIT_COMMIT}:{p.relative_to(discovery)}"]),f"Packet drift {name}")
        inputs[name]=sha(raw)
    db=sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro",uri=True) as src:
        src.backup(db)
    db.row_factory=sqlite3.Row
    db.execute("attach database ? as audit",(baseline.as_uri()+"?mode=ro&immutable=1",))
    previous=json.loads(gzip.decompress((HERE.parent/"import_wave11/changes.jsonl.gz").read_bytes()).splitlines()[0])
    before=fingerprint(db)
    require(before==previous["after"],"Expected wave 11 catalogue")
    verdicts={int(r["id"]):r for r in records(folder/"review_neon/verdicts.csv")}
    expected={int(i) for i,r in previous["held"].items() if r["status"]!="guard_drift"}
    require(len(expected)==28 and verdicts.keys()==expected and
            {i for i,v in verdicts.items() if v["import_status"]!="import_ready"}=={762},"Final cohort")
    source_witnesses={r["id"]:r for r in records(folder/"../../work/source_witnesses.jsonl")}
    entries=[]
    witnesses={}
    seen=set()
    for file,kind in (("translations.jsonl","trans"),("modernizations.jsonl","mod")):
        for r in records(folder/file):
            i=r["id"]
            v=verdicts[i]
            cur=db.execute("select * from letters where id=?",(i,)).fetchone()
            old=db.execute("select * from audit.letters where id=?",(i,)).fetchone()
            require(i not in seen and cur["ref_id"]==old["ref_id"]==r["ref_id"]==v["ref_id"] and
                    cur["collection"]==r["collection"]==v["collection"] and v["source_file"]==kind and
                    r["route"]==f"/letters/{cur['collection']}/{cur['route_slug'] or cur['letter_number']}/",f"Identity L{i}")
            seen.add(i)
            guards=r["guards"]
            require(set(guards)=={"latin_text","english_text","modern_english"} and
                    all(digest(cur[k])==digest(old[k])==s for k,s in guards.items()),f"Catalogue guard L{i}")
            target,=r["target_fields"]
            require(v["target_fields"]==target and target in {"modern_english","english_text"} and
                    r["replaced_field_sha256"]=={target:guards[target]} and r["source_sha256"]==guards[r["source_field_used"]],
                    f"Target guard L{i}")
            text=r["translation"]
            require(digest(text)==r["output_sha256"],f"Packet output L{i}")
            if kind=="mod":
                require(text==r["modern_english"] and target=="modern_english" and r["source_field_used"]=="english_text",f"Modernization L{i}")
            else:
                witness=source_witnesses.get(i)
                original=witness["translation_input"] if witness else cur["latin_text"]
                require(digest(original)==r["translation_input_sha256"] and r["passes"]["final_sha256"]==digest(text),f"Translation passes L{i}")
            ev=dict(kind=kind,route=r["route"],collection=r["collection"],target_fields=[target],verdict=v,
                    submitted_sha256=r["output_sha256"],source_sha256=r["source_sha256"],source_field_used=r["source_field_used"])
            if i==762:
                require(v["verdict"]=="fix" and cur["ref_id"]=="leo_great.31" and text.count(LEO_SUBMITTED)==1,
                        "Leo correction anchor")
                text=text.replace(LEO_SUBMITTED,LEO_PUBLISHED,1)
                ev["correction"]={"before":LEO_SUBMITTED,"after":LEO_PUBLISHED,"latin":"ut charitas non negligatur, si error aboletur"}
            else:
                require(v["verdict"]=="pass" and v["import_status"]=="import_ready",f"Audit L{i}")
            ev["output_sha256"]=digest(text)
            fields={target:text}
            if kind=="trans":
                ev.update(translation_input_sha256=r["translation_input_sha256"],edition_url=r["edition_url"],previous_attribution=cur["translation_source"])
                fields["translation_source"]="roman_letters_project"
                if witness:
                    fields["interesting_note"]=f"The project English follows the complete parallel at {witness['locator']}. The original on this page is the catalogue witness."
                if target=="english_text":
                    witnesses[str(i)]={"kind":"project","sha256":digest(text)}
            after={k:x for k,x in fields.items() if x!=cur[k]}
            require(target in after and all(old[k]==cur[k] for k in after),f"Additional guard L{i}")
            entries.append(dict(table="letters",id=i,ref_id=r["ref_id"],before={k:cur[k] for k in after},after=after,
                                old_value_sha256={**guards,**{k:digest(cur[k]) for k in after}},evidence=ev))
    require(seen==expected and Counter(e["evidence"]["kind"] for e in entries)=={"trans":2,"mod":26} and set(witnesses)=={"739"},"Selection")
    entries.sort(key=lambda e:e["id"])
    queues={}
    for name,info in previous["queues"].items():
        raw=(ROOT/name).read_bytes()
        require(sha(raw)==info["after"],f"Queue drift {name}")
        removed=[s for s in raw.decode().splitlines(keepends=True)[1:] if int(s.split(",",1)[0]) in expected]
        require(len(removed)==1 and removed[0].startswith("739,"),f"Queue scope {name}")
        added=(["739,gregory_great,modern field left empty,The audited complete wave 12 project translation is in english_text.\n"]
               if name=="RETRANSLATE_QUEUE.csv" else
               ["739,gregory_great,complete audited project translation in english_text,False,True,Wave 12 supplies the full English reply to Felix.\n"])
        queues[name]=dict(before=sha(raw),after=sha(queue_bytes(raw,removed,added)),removed=removed,added=added)
    write_rows(db,entries,"after")
    registry=(json.dumps(witnesses,indent=2)+"\n").encode()
    (HERE/"english_witnesses.json").write_bytes(registry)
    head=dict(before=before,after=fingerprint(db),queues=queues,inputs=inputs,audit_db_blob=AUDIT_DB,witnesses_sha256=sha(registry))
    raw=b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in [head,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print("Verified 28 guarded transfers, including the corrected Leo text.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("baseline",type=Path)
    a=p.parse_args()
    prepare(a.folder.resolve(),a.baseline.resolve())
