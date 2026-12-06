"""Prepare only the directly cleared round-two text and independent relink decisions."""
import argparse
import csv
import gzip
import json
import re
import sqlite3
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

from apply_wave10 import HERE, ROOT, digest, fingerprint, queue_bytes, require, sha, write_rows

PINNED = "5a71094bd8f89ab26d9eed216e2a0dbeea3876e0"
PACKET = "5530e4f52bdd939e51df5dcfa0a84c5dc21a8063"
REVIEW = "11615a3f47fbd38ede6b17d0bc3cd9cda5d4c1dd"
TEXT_FIELDS = ("latin_text","english_text","modern_english")
HELD_LINKS = {
    16: "The PL XI.33 identification points to L675, whose modernization is unaudited. L674 also awaits source repair.",
    27: "Separating the Greek of V.72 requires the held L17541 source split.",
    28: "Separating the English of V.72 requires the held L17541 source split.",
    30: "Recovering IX.9 from L4757 is the explicitly held L454 source or duplicate repair.",
}


def csv_rows(path):
    with path.open(newline="") as f:
        return list(csv.DictReader(f))


def json_rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def prepare(folder, baseline):
    require(subprocess.check_output(["git","hash-object",baseline],text=True).strip()==PINNED, "Audit baseline")
    discovery = Path(subprocess.check_output(["git","-C",folder,"rev-parse","--show-toplevel"],text=True).strip())
    inputs = {}
    for name in ("translations.jsonl","modernizations.jsonl","relink.csv","skipped.csv","split_proposals.md",
                 "work/source_witnesses.jsonl","work/terentianus.latin.txt","review_neon/verdicts.csv","review_neon/REVIEW.md"):
        path = folder/name
        commit = REVIEW if name.startswith("review_neon/") else PACKET
        raw = path.read_bytes()
        require(raw == subprocess.check_output(["git","-C",discovery,"show",f"{commit}:{path.relative_to(discovery)}"]), f"Input changed: {name}")
        inputs[name] = sha(raw)
    verdicts = {int(r["id"]):r for r in csv_rows(folder/"review_neon/verdicts.csv")}
    proposals = {}
    for name,kind in (("modernizations.jsonl","mod"),("translations.jsonl","trans")):
        for r in json_rows(folder/name):
            require(r["id"] not in proposals, "Duplicate proposal")
            proposals[r["id"]] = (kind,r)
    require(len(proposals)==249 and len(verdicts)==126, "Audit census")
    source_witnesses = {r["id"]:r for r in json_rows(folder/"work/source_witnesses.jsonl")}
    db=sqlite3.connect(":memory:")
    with sqlite3.connect((ROOT/"data/roman_letters.db").as_uri()+"?mode=ro",uri=True) as src:
        src.backup(db)
    db.row_factory=sqlite3.Row
    db.execute("attach database ? as baseline",(baseline.as_uri()+"?mode=ro&immutable=1",))
    previous=json.loads(gzip.decompress((HERE.parent/"import_wave9/changes.jsonl.gz").read_bytes()).splitlines()[0])
    before=fingerprint(db)
    require(before==previous["after"],"Expected wave 9 catalogue")

    def row(i,schema="main"):
        return db.execute(f"select * from {schema}.letters where id=?",(i,)).fetchone()

    def guards(r):
        return {k:digest(r[k]) for k in TEXT_FIELDS}

    held, drift, entries, witnesses = {}, {}, [], {}
    for i,(kind,r) in sorted(proposals.items()):
        pinned=row(i,"baseline")
        current=row(i)
        require(pinned["ref_id"]==current["ref_id"]==r["ref_id"] and r["guards"]==guards(pinned)
                and r["source_sha256"]==r["guards"][r["source_field_used"]]
                and digest(r["translation"])==r["output_sha256"], f"Pinned proposal L{i}")
        v=verdicts.get(i)
        if v:
            require(v["ref_id"]==r["ref_id"] and v["source_file"]==kind,"Verdict identity")
        different=[k for k in TEXT_FIELDS if digest(current[k])!=r["guards"][k]]
        if different:
            drift[i]=different
        if not v or v["import_status"]!="import_ready":
            held[i]=v["import_status"] if v else "unaudited_"+kind
            continue
        require(v["verdict"]=="pass" and not different, f"Cleared row drift L{i}: {different}")
        target=r["target_fields"]
        require(target and set(target)<={"modern_english","english_text"} and
                r["replaced_field_sha256"]=={k:r["guards"][k] for k in target},f"Target fields L{i}")
        fields=dict.fromkeys(target,r["translation"])
        if kind=="mod":
            require(target==["modern_english"] and current["latin_text"] is None and r["source_field_used"]=="english_text","Modernization scope")
        else:
            witness=source_witnesses.get(i)
            src=witness["translation_input"] if witness else current["latin_text"]
            require(digest(src)==r["translation_input_sha256"],f"Translation input L{i}")
            if "modern_english" in target or current["modern_english"] is None:
                fields["translation_source"]="roman_letters_project"
            if "english_text" in target:
                witnesses[str(i)]={"kind":"project","sha256":r["output_sha256"]}
            if witness:
                note = f"The round-two English translation uses the complete parallel text at {witness['locator']}. The original displayed on this page is the catalogue witness."
                fields["interesting_note"]="\n\n".join(filter(None,(current["interesting_note"],note)))
        if i==6412:
            fields["quick_summary"]="Julian asks Eutherius to offer a sacrifice of thanksgiving and invites him to Constantinople."
        if i==7916:
            fields["interesting_note"]="The Roman Letters project revised this translation against the Greek and its published parallel in round two."
        if i==14619:
            fields["interesting_note"]="The translation uses the 27-line DDbDP witness of TM 27083. Brackets mark damage in the papyrus. The catalogue Latin is a shorter extract."
        after={k:x for k,x in fields.items() if current[k]!=x}
        require(set(target)<=after.keys() and all(current[k]==pinned[k] for k in after), f"Metadata guard L{i}")
        ev={k:x for k,x in r.items() if k not in {"translation","modern_english","guards","passes"}}
        ev.update(kind=kind,verdict=v,previous_attribution={k:current[k] for k in ("translation_source","translation_url","source_url")})
        entries.append(dict(table="letters",id=i,ref_id=r["ref_id"],before={k:current[k] for k in after},after=after,
                            old_value_sha256={**r["guards"],**{k:digest(current[k]) for k in after}},evidence=ev))
    split,=csv_rows(folder/"skipped.csv")
    require(int(split["id"])==5438 and json.loads(split["guards"])==guards(row(5438))==guards(row(5438,"baseline")), "Structural hold")
    held[5438]=verdicts[5438]["import_status"]
    require(Counter(e["evidence"]["kind"] for e in entries)=={"mod":65,"trans":39} and
            Counter(held.values())=={"hold_prerequisite":11,"hold_defect":10,"hold_french_relay_cleanup":1,"unaudited_trans":36,"unaudited_mod":88},
            "Selection mismatch")
    dispositions=[]
    archives=defaultdict(list)
    for n,link in enumerate(csv_rows(folder/"relink.csv"),1):
        i=int(link["id"]); field=link["field"]; body=row(i)[field]
        target=int(link["target_id"]) if link["target_id"] else None
        require(link["ref_id"]==row(i)["ref_id"] and json.loads(link["guards"])==guards(row(i))==guards(row(i,"baseline"))
                and link["source_sha256"]==(digest(body) or "SQL NULL"), f"Relink {n} source guard")
        if target:
            require(json.loads(link["target_guards"])==guards(row(target))==guards(row(target,"baseline"))
                    and link["destination_field_sha256"]==(digest(row(target)[field]) or "SQL NULL"),f"Relink {n} destination guard")
        m=re.search(r"offsets \[(\d+), (\d+)\).*?SHA-256 ([\da-f]{64})",link["evidence"])
        if m:
            excerpt=body[int(m[1]):int(m[2])]
            require(digest(excerpt)==m[3],f"Relink {n} passage")
        record=dict(number=n,**link)
        if n in HELD_LINKS:
            require(i in held or target in held,f"Unsubstantiated hold {n}")
            record.update(status="held",reason=HELD_LINKS[n])
        elif n<=18:
            require(link["action"] in ("retain on catalogue row","identify fragment or parallel; no whole-field move"), "Gregory action")
            record["status"]="retained" if n<=8 else "identification_only"
        elif 19<=n<=26:
            require(m and target is None and i in (7457,7538),f"Pliny appendix {n}")
            record["status"]="archived"
            archives[f"pliny-{i}-appendices.txt"].append(link["reference"]+" | "+field+"\n"+excerpt)
        else:
            require(n==29 and i==6412 and target==6411,"Julian notes")
            record["status"]="archived"
            archives["julian-8-wright-notes.txt"].append("W. C. Wright, notes to Julian, Letter 8 to Maximus\nhttps://en.wikisource.org/wiki/The_Works_of_the_Emperor_Julian/Letters/Letter_8\n\n"+body)
        dispositions.append(record)
    require(len(dispositions)==30 and len(archives)==3,"Relink scope")
    archive_hashes={}
    for name,parts in archives.items():
        credit = "Pliny, Letters, Book X. Earlier and modern catalogue versions of the appendices.\n"+row(int(name.split("-")[1]))["translation_url"]+"\n\n" if name.startswith("pliny") else ""
        raw=(credit+"\n\n".join(parts)+"\n").encode()
        (ROOT/"site/public/data"/name).write_bytes(raw)
        archive_hashes[name]=sha(raw)
    registry=(json.dumps(witnesses,indent=2,sort_keys=True)+"\n").encode()
    (HERE/"english_witnesses.json").write_bytes(registry)
    resolved={e["id"] for e in entries if "modern_english" in e["after"]}
    queues={}
    for name,info in previous["queues"].items():
        raw=(ROOT/name).read_bytes()
        require(sha(raw)==info["after"],f"Queue drift {name}")
        removed=[s for s in raw.decode().splitlines(keepends=True)[1:] if int(s.split(",",1)[0]) in resolved|{937}]
        added=["937,basil_caesarea,modern field left empty,Round two supplies the audited project translation in english_text.\n"] if any(s.startswith("937,") for s in removed) else []
        queues[name]=dict(before=sha(raw),after=sha(queue_bytes(raw,removed,added)),removed=removed,added=added)
    write_rows(db,entries,"after")
    header=dict(before=before,after=fingerprint(db),queues=queues,inputs=inputs,held=held,drift=drift,relinks=dispositions,
                audit_db_blob=PINNED,witnesses_sha256=sha(registry),archives=archive_hashes)
    raw=b"".join((json.dumps(r,ensure_ascii=False,separators=(",",":"))+"\n").encode() for r in [header,*entries])
    (HERE/"changes.jsonl.gz").write_bytes(gzip.compress(raw,mtime=0))
    (HERE/"journal.sha256").write_text(sha(raw)+"\n")
    print(f"{len(entries)} text repairs; {len(held)} text holds; {len(dispositions)} relink dispositions; drift {drift}.")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("baseline",type=Path)
    a=p.parse_args()
    prepare(a.folder.resolve(),a.baseline.resolve())
