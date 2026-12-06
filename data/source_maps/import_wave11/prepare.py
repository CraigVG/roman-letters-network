"""Build the wave 11 journal from the re-audit and the deployed wave 10 catalogue."""
import argparse
import csv
import gzip
import json
import sqlite3
import subprocess
from collections import Counter
from pathlib import Path

from apply_wave11 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

AUDIT_COMMIT = "f13d704b5ab965306cc70bfdfa9c2d3fb047754a"
PINNED_BLOB = "5a71094bd8f89ab26d9eed216e2a0dbeea3876e0"
TEXT_FIELDS = ("latin_text", "english_text", "modern_english")
DEFECTS = {559,599,739,792,802,6491,6511,6615,6616}
UNAUDITED = {762,772,781,793,806,1194,1207,409,421,442,569,624,635,640,666,672,687,731,737}


def rows(path):
    if path.suffix == ".jsonl":
        return [json.loads(line) for line in path.read_bytes().splitlines()]
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def prepare(folder, baseline):
    require(subprocess.check_output(["git","hash-object",baseline],text=True).strip()==PINNED_BLOB,"Audit database blob")
    discovery = Path(subprocess.check_output(["git","-C",folder,"rev-parse","--show-toplevel"],text=True).strip())
    inputs = {}
    for name in ("translations.jsonl","modernizations.jsonl","CHANGES.csv","review_neon/verdicts.csv",
                 "review_neon/REVIEW.md","../work/source_witnesses.jsonl","../relink.csv"):
        path=(folder/name).resolve()
        raw=path.read_bytes()
        require(raw==subprocess.check_output(["git","-C",discovery,"show",f"{AUDIT_COMMIT}:{path.relative_to(discovery)}"]),f"Input changed: {name}")
        inputs[name]=sha(raw)
    db=sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro",uri=True) as source:
        source.backup(db)
    db.row_factory=sqlite3.Row
    db.execute("attach database ? as baseline",(baseline.as_uri()+"?mode=ro&immutable=1",))
    def row(i,schema="main"):
        return db.execute(f"select * from {schema}.letters where id=?",(i,)).fetchone()
    def guards(r):
        return {k:digest(r[k]) for k in TEXT_FIELDS}
    browse = {item["id"]:item for item in json.loads((ROOT/"site/public/data/letters-index.json").read_text())["letters"]}
    def route(r):
        item = browse[r["id"]]
        require(item["c"] == r["collection"] and item["n"] == r["letter_number"], "Browse identity")
        return f"/letters/{item['c']}/{item.get('k') or item['n']}/"

    prior=json.loads(gzip.decompress((HERE.parent/"import_wave10/changes.jsonl.gz").read_bytes()).splitlines()[0])
    before=fingerprint(db)
    require(before==prior["after"],"Expected wave 10 catalogue")
    verdict={int(v["id"]):v for v in rows(folder/"review_neon/verdicts.csv")}
    require(len(verdict)==135 and {i for i,v in verdict.items() if v["import_status"]=="hold_defect"}==DEFECTS
            and {i for i,v in verdict.items() if v["import_status"]=="hold_unaudited"}==UNAUDITED,"Re-audit scope")
    sources={r["id"]:r for r in rows(folder.parent/"work/source_witnesses.jsonl")}
    seen=set()
    held={}
    entries=[]
    witnesses={}
    for name,kind in (("translations.jsonl","trans"),("modernizations.jsonl","mod")):
        for r in rows(folder/name):
            i=r["id"]
            pinned=row(i,"baseline")
            current=row(i)
            v=verdict[i]
            require(i not in seen and str(i) in prior["held"] and pinned["ref_id"]==current["ref_id"]==v["ref_id"]==r["ref_id"]
                    and v["source_file"]==kind and r["route"]==route(current) and r["collection"]==v["collection"]==current["collection"],f"Identity L{i}")
            seen.add(i)
            target=r["target_fields"]
            require(r["guards"]==guards(pinned) and r["source_sha256"]==r["guards"][r["source_field_used"]]
                    and digest(r["translation"])==r["output_sha256"] and target and set(target)<={"modern_english","english_text"}
                    and r["replaced_field_sha256"]=={k:r["guards"][k] for k in target},f"Pinned text guard L{i}")
            if kind=="mod":
                require(target==["modern_english"] and r["source_field_used"]=="english_text" and r["translation"]==r["modern_english"],f"Modernization L{i}")
            else:
                witness=sources.get(i)
                src=witness["translation_input"] if witness else pinned["latin_text"]
                require(digest(src)==r["translation_input_sha256"] and r["passes"]["final_sha256"]==r["output_sha256"], f"Translation input or pass L{i}")
            differences={k:{"audit":r["guards"][k],"current":digest(current[k])} for k in TEXT_FIELDS if digest(current[k])!=r["guards"][k]}
            if v["import_status"]!="import_ready" or differences:
                held[i]={"status":v["import_status"] if not differences else "guard_drift","verdict":v,"drift":differences}
                continue
            require(v["verdict"]=="pass",f"Missing clearance L{i}")
            fields=dict.fromkeys(target,r["translation"])
            if kind=="trans":
                if "modern_english" in target or current["modern_english"] is None:
                    fields["translation_source"]="roman_letters_project"
                if "english_text" in target:
                    witnesses[str(i)]={"kind":"project","sha256":r["output_sha256"]}
                if witness:
                    fields["interesting_note"]="\n\n".join(filter(None,(current["interesting_note"],
                        f"The wave 11 English uses the complete parallel at {witness['locator']}. The displayed original is the catalogue witness.")))
            if i==7206:
                fields["interesting_note"]=("The Greek is from the University of the Aegean, Cultural Heritage Management Laboratory, Roads of Faith – Digital Patrology (2006), used with acknowledgment. "
                                          "The Roman Letters project translated this letter directly from the Greek. W. R. W. Stephens’s earlier published English is available at CCEL.")
            after={k:x for k,x in fields.items() if current[k]!=x}
            require(set(target)<=after.keys() and all(current[k]==pinned[k] for k in after), f"Metadata drift L{i}")
            ev={k:r[k] for k in ("id","ref_id","route","collection","source_field_used","source_sha256","target_fields","output_sha256","edition_url")}
            ev.update(kind=kind,verdict=v,previous_attribution={k:current[k] for k in ("translation_source","translation_url","source_url")})
            if kind=="trans":
                ev.update(translation_input_sha256=r["translation_input_sha256"],method=r["method"],notes=r["notes"])
            entries.append(dict(table="letters",id=i,ref_id=r["ref_id"],before={k:current[k] for k in after},after=after,
                                old_value_sha256={**r["guards"],**{k:digest(current[k]) for k in after}},evidence=ev))
    require(seen==verdict.keys() and set(held)==DEFECTS|UNAUDITED|{60} and set(held[60]["drift"])=={"latin_text","modern_english"}
            and Counter(e["evidence"]["kind"] for e in entries)=={"trans":41,"mod":65}, "Final selection")
    w9=next(e for e in map(json.loads,gzip.decompress((HERE.parent/"import_wave9/changes.jsonl.gz").read_bytes()).splitlines()[1:]) if e["id"]==60)
    require(all(row(60)[k]==w9["after"][k] for k in held[60]["drift"]), "Unknown Augustine drift")
    imported={e["id"] for e in entries}
    link_updates=[]
    for link in prior["relinks"]:
        if link["status"]!="held":
            continue
        n=link["number"]
        current=row(int(link["id"]))
        require(guards(current)==json.loads(link["guards"]),f"Relink source drift {n}")
        target_id=int(link["target_id"]) if link["target_id"] else None
        if target_id:
            require(guards(row(target_id))==json.loads(link["target_guards"]),f"Relink destination drift {n}")
        decision=dict(link)
        if n==16:
            require(target_id==675 and 675 in imported and current["id"]==674 and row(675)["latin_text"] is None,"Fragment dependency")
            decision.update(status="identified",reason="L675 directly passed and its modernization is imported. Identify the fragment without moving the Latin.")
            reference={"source_id":674,"source_sha256":digest(current["latin_text"]),"target_id":675,"target_route":route(row(675))}
        else:
            require(current["id"] not in imported and n in (27,28,30),f"Unresolved prerequisite {n}")
        link_updates.append(decision)
    require(len(link_updates)==4,"Prior relink scope")
    queues={}
    for name,info in prior["queues"].items():
        raw=(ROOT/name).read_bytes()
        require(sha(raw)==info["after"],f"Queue drift {name}")
        removed=[s for s in raw.decode().splitlines(keepends=True)[1:] if int(s.split(",",1)[0]) in imported]
        added=["7206,chrysostom,complete audited project translation in english_text,False,False,Wave 11 direct Greek translation; modern field intentionally empty.\n"] if any(s.startswith("7206,") for s in removed) else []
        queues[name]=dict(before=sha(raw),after=sha(queue_bytes(raw,removed,added)),removed=removed,added=added)
    entries.sort(key=lambda e:e["id"])
    write_rows(db,entries,"after")
    registry=(json.dumps(witnesses,indent=2,sort_keys=True)+"\n").encode()
    (HERE/"english_witnesses.json").write_bytes(registry)
    refbytes=(json.dumps(reference,indent=2)+"\n").encode()
    (HERE/"gregory_fragment.json").write_bytes(refbytes)
    header=dict(before=before,after=fingerprint(db),queues=queues,inputs=inputs,held=held,prior_relinks=link_updates,
                audit_db_blob=PINNED_BLOB,witnesses_sha256=sha(registry),reference_sha256=sha(refbytes))
    raw=b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in [header,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print("106 text imports, 28 audit holds, 1 guard hold; one fragment reference cleared, three structural operations held.")


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("baseline",type=Path)
    args=parser.parse_args()
    prepare(args.folder.resolve(),args.baseline.resolve())
