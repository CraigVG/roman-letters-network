"""Compile the reviewed package against a single, immutable pre-import snapshot."""

from collections import Counter, defaultdict
import csv
import hashlib
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
RULE = json.loads((HERE / "decisions.json").read_text())


def lines(path):
    return [json.loads(line) for line in Path(path).read_text().splitlines()]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(value):
    return None if value is None else hashlib.sha256(str(value).encode()).hexdigest()


def cleanup(label, value, markers, receipts):
    for marker in markers.split():
        # Match only reviewed, standalone column tokens on this particular row.
        pattern = r"(?<!\S)" + re.escape(marker) + r"(?!\S)"
        hits = list(re.finditer(pattern, value))
        require(len(hits) == 1, f"{label}: unexpected column {marker}")
        start, end = hits[0].span()
        if start and value[start - 1] == " ":
            start -= 1
        if marker in RULE["split_word_markers"]:
            require(value[end : end + 1] == " ", f"{label}: expected bisected Greek word")
            end += 1
        left, right = value[max(0, start - 32) : start], value[end : end + 32]
        receipts.append(
            dict(
                item=label,
                removed=value[start:end],
                before=left + value[start:end] + right,
                after=left + right,
            )
        )
        value = value[:start] + value[end:]
    return value


def strip_exact(label, value, old, new, count, receipts):
    require(value.count(old) == count, f"{label}: expected {count} exact occurrences")
    at = value.index(old)
    left, right = value[max(0, at - 32) : at], value[at + len(old) : at + len(old) + 32]
    receipts.append(
        dict(item=label, removed=old, count=count, before=left + old + right, after=left + new + right)
    )
    return value.replace(old, new)


def new_identity(n):
    # Reader routes use book * 1000 + number for the two book-numbered collections.
    # For the appendix and synodal dossier, reserve unused catalogue numbers and
    # give the reader the actual edition reference on the page.
    identities = {
        1: ("pope_vigilius", 83, "vigilius.avellana.83", 1588, 518, None),
        2: ("paulinus_nola", 52, "pseudo-paulinus.csel29.appendix.1", 3946, None, "Marcella"),
        3: ("sidonius_apollinaris", 2014, "sidonius.ep.2.14", 5, None, "Maurusius"),
        4: ("avitus_vienne", 94, "avitus.peiper.94", 590, 1654, None),
        5: ("avitus_vienne", 96, "avitus.peiper.96", 606, 9, None),
    }
    if n in identities:
        return identities[n]
    if n in range(6, 19):
        number = [1032, 3021, 3034, 3054, 4028, 6039, 7010, 9037, 11072, 11073, 11074, 12021, 14001][n - 6]
        address = [
            "Philip, comes excubitorum",
            "Paschalis, Demetianus and Castorius, sons of Urbicus",
            "Peter, subdeacon of Campania",
            "Theotimus, physician",
            "Candidus, defensor",
            "Cyprian, deacon",
            "Agnellus, abbot of Rimini",
            "Chrysanthus, bishop of Spoleto",
            "Agapitus, abbot",
            "Marinianus, abbot",
            "Eusebius, bishop of Thessalonica",
            "Arogis, dux",
            "Paul, scholasticus of Sicily",
        ][n - 6]
        return ("gregory_great", number, f"gregory.pl77.{number // 1000}.{number % 1000}", 11, None, address)
    index = n - 21
    return (
        "pope_symmachus",
        23 + index,
        f"palmary.synod.mgh.{index}",
        None if n == 24 else 3961,
        3961 if n == 24 else None,
        {
            22: "Laurentius, Marcellianus, Peter and the bishops at Rome",
            23: "Bishops summoned to the synod",
            25: "Bishops summoned to the synod",
        }.get(n),
    )


def compile_plan(db):
    base = {r["id"]: dict(r) for r in db.execute("select * from letters order by id")}
    rows = {i: r.copy() for i, r in base.items()}
    stats, receipts, reasons = Counter(), [], defaultdict(list)
    a, b, c, new = [
        lines(HERE / name)
        for name in ("A/recovered.jsonl", "B/patches.jsonl", "C/patches.jsonl", "C/new_rows.jsonl")
    ]
    quarantine = {r["id"]: r for r in lines(HERE.parent / "translation_quarantine/changes.jsonl")}
    old_queue = {
        int(r["id"]) for r in csv.DictReader((ROOT / "RETRANSLATE_QUEUE.csv").read_text().splitlines())
    }
    donors, repaired_moderns = {}, set()

    def flag(i, reason):
        if reason not in reasons[i]:
            reasons[i].append(reason)

    def withdraw(i):
        rows[i].update(modern_english=None, translation_source=None, quick_summary=None)

    def note(i, text):
        rows[i]["interesting_note"] = "\n\n".join(filter(None, (rows[i]["interesting_note"], text)))

    def link(i, canonical):
        target = base[canonical]
        count = db.execute(
            "select count(*) from letters where collection=? and letter_number=?",
            (target["collection"], target["letter_number"]),
        ).fetchone()[0]
        route = target["route_slug"] or (target["ref_id"] if count > 1 else target["letter_number"])
        rows[i]["source_url"] = f"/letters/{target['collection']}/{route}/"
        note(i, f"The original is available under the canonical reference {target['ref_id']} (L{canonical}).")

    # Validate targets and materialize every move, including superseded moves.
    for n, p in enumerate(b, 1):
        i, f = p["letter_id"], p["field"]
        require(base[i]["ref_id"] == p["ref_id"], f"2B#{n}: identity")
        if digest(base[i][f]) != p["old_sha256"]:
            q = quarantine.get(i, {})
            require(
                f == "modern_english"
                and base[i][f] is None
                and i in old_queue
                and q.get("after", {}).get(f, "missing") is None
                and digest(q["before"][f]) == p["old_sha256"],
                f"2B#{n}: unexpected old value",
            )
            stats["B previously quarantined hashes verified"] += 1
        if "move_from_letter_id" in p:
            donors[n] = base[p["move_from_letter_id"]][f]
            require(digest(donors[n]) == p["move_from_sha256"], f"2B#{n}: donor")
    require(len(donors) == 119, "Expected 119 initial donor values")
    c_keys = {(p["letter_id"], p["field"]) for p in c}
    require(
        [n for n, p in enumerate(b, 1) if (p["letter_id"], p["field"]) in c_keys] == RULE["C_over_B"],
        "Collision manifest changed",
    )

    for p in a:
        i = p["letter_id"]
        if p["outcome"] == "unresolved" or i in RULE["A_exclude"] + RULE["A_duplicate_hold"]:
            continue
        require(
            base[i]["ref_id"] == p["ref_id"]
            and all(base[i][f] is None for f in ("latin_text", "english_text", "modern_english")),
            f"2A L{i}: old fields",
        )
        if p["outcome"] == "editorial_entry":
            rows[i]["source_url"] = p["source_urls"]["notice"]
            note(i, "Editorial introduction to the letters to Olympias. The first letter is L7737.")
            stats["A editorial"] += 1
            continue
        for key, f, url in [
            ("original_text", "latin_text", "source_url"),
            ("pd_english", "english_text", "translation_url"),
        ]:
            if p[key]:
                rows[i][f] = (
                    cleanup(f"2A L{i}", p[key], RULE["A_columns"].get(str(i), ""), receipts)
                    if f == "latin_text"
                    else p[key]
                )
                rows[i][url] = p["source_urls"][key]
                edition = p["edition_matches"].get(key, "")
                extent = p["extent"].get(key, "edition text")
                credit = p["licence"].get(key, "")
                note(
                    i,
                    " ".join(
                        filter(
                            None, (edition + ".", extent + "." if extent != "edition text" else "", credit)
                        )
                    ),
                )
        flag(i, "2A recovered witness; prepare an audited modern translation")
        stats["A recovered"] += 1

    for n, p in enumerate(b, 1):
        i, f = p["letter_id"], p["field"]
        if n in RULE["B_rights"]:
            stats["B rights excluded"] += 1
        elif n in RULE["B_cc0_hold"] or p.get("new_value") == "needs retranslation":
            held = n in RULE["B_cc0_hold"]
            flag(
                i,
                f"2B#{n} "
                + (
                    "CC0 rendering held for project retranslation"
                    if held
                    else "audited retranslation request"
                ),
            )
            withdraw(i)
            stats["B CC0 held" if held else "B retranslation requests"] += 1
        elif n in RULE["C_over_B"]:
            stats["B merged into C"] += 1
        elif i in RULE["A_over_B"] and f in ("latin_text", "english_text"):
            require(rows[i][f], f"2B#{n}: missing A witness")
            stats["B merged into A"] += 1
        else:
            rows[i][f] = donors[n] if n in donors else p["new_value"]
            if f == "modern_english":
                repaired_moderns.add(i)
                donor = p.get("move_from_letter_id") or p["excerpt_from_letter_ids"][0]
                rows[i]["translation_source"] = (
                    base[donor]["translation_source"] or "project_english_unverified"
                )
                rows[i]["quick_summary"] = None
            else:
                urls = p["source"].split(" | ")
                rows[i]["source_url" if f == "latin_text" else "translation_url"] = (
                    urls[0] if f == "latin_text" else urls[-1]
                )
            stats["B field repairs"] += 1

    for n, p in enumerate(c, 1):
        i, f, action = p["letter_id"], p["field"], p["action"]
        require(
            base[i]["ref_id"] == p["ref_id"] and digest(base[i][f]) == p["old_value_sha256"],
            f"2C#{n}: old value",
        )
        label = f"2C#{n} L{i}"
        status = p["translation_status"]
        alias = p.get("canonical_letter_id") or RULE["C_duplicate_references"].get(str(n))
        if alias:
            rows[i]["latin_text"] = None
            link(i, alias)
            stats["C duplicate references"] += 1
        elif action == "replace":
            value = cleanup(label, p["new_value"], RULE["C_columns"].get(str(n), ""), receipts)
            if str(n) in RULE["C_footnotes"]:
                value = strip_exact(label, value, RULE["C_footnotes"][str(n)], "", 1, receipts)
            if n in (173, 174, 175):
                value = strip_exact(label, value, "\\'", "'", {173: 4, 174: 7, 175: 5}[n], receipts)
            rows[i][f] = value
            rows[i]["source_url" if f == "latin_text" else "translation_url"] = p["source"]
            stats["C replacements"] += 1
        elif action == "reclassify_apparatus":
            rows[i]["latin_text"] = None
            rows[i]["source_url"] = p["source"]
            withdraw(i)
            note(i, f"Editorial material. {p['reference']}. {p['evidence']}")
            stats["C apparatus"] += 1
        elif action == "review_spurious_record":
            require(
                not any(rows[i][f] for f in ("latin_text", "modern_english", "english_text")),
                label + ": catalogue entry unexpectedly has a body",
            )
            withdraw(i)
            note(i, "Catalogue entry under review. " + p["evidence"])
            stats["C catalogue review"] += 1
        elif action == "reclassify_appendix":
            rows[i]["book"] = None
            note(i, "Appendix. " + p["reference"] + ".")
            stats["C appendix"] += 1
        else:
            require(action in ("retain", "retain_edition_witness"), f"{label}: unknown action")
            stats["C retained"] += 1
        if status == "needs retranslation" and i not in repaired_moderns:
            withdraw(i)
            flag(i, label + " " + status + (f"; consult canonical L{alias}" if alias else ""))
        if status == "same letter; remove trailing site credit" and rows[i]["modern_english"]:
            text = rows[i]["modern_english"]
            text, count = re.subn(r"\s+Apollinaris Sidonius\s*$", "", text)
            require(count == 1, label + ": missing site credit")
            rows[i]["modern_english"] = text
        if i in (9311, 9726):
            flag(i, label + " " + status)
            if i == 9311:
                note(
                    i,
                    "The English subscription counts 77 bishops. This edition counts 67. The readings await collation.",
                )
        if i in (9784, 9812):
            note(
                i,
                p["reference"]
                + (". An earlier English witness is catalogued as L405." if i == 9784 else "."),
            )
    link(405, 9784)
    for key, caveat in RULE["reader_caveats"].items():
        note(int(key), caveat)

    seq = db.execute("select seq from sqlite_sequence where name='letters'").fetchone()[0]
    inserts = []
    added = Counter()
    for n, p in enumerate(new, 1):
        if n in RULE["C_new_exclude"]:
            continue
        collection, number, ref, sender, recipient, address = new_identity(n)
        require(
            not db.execute(
                "select id from letters where ref_id=? or (collection=? and letter_number=?)",
                (ref, collection, number),
            ).fetchone(),
            f"2C_NEW#{n}: occupied identity",
        )
        i = seq + len(inserts) + 1
        value = p["latin_text"]
        if n == 1:
            value = strip_exact("2C_NEW#1", value, "\\'", "'", 104, receipts)
            # Four further pairs of literal backslashes end quotations in CSEL 35.
            value = strip_exact("2C_NEW#1 quotation endings", value, chr(92) * 2, "'", 4, receipts)
        title = p["edition_reference"]
        if n == 2:
            title += ". Ad Marcellam, attributed to Pelagius (Pseudo-Paulinus); transmitted in the Paulinus appendix."
        if n == 24:
            title += ". The bishops' response to King Theoderic."
        data = dict(
            id=i,
            collection=collection,
            letter_number=number,
            ref_id=ref,
            sender_id=sender,
            recipient_id=recipient,
            addressed_to=address,
            book=number // 1000 if collection in ("sidonius_apollinaris", "gregory_great") else None,
            latin_text=value,
            source_url=p["source"],
            interesting_note=title,
            created_at="2026-12-05 00:00:00",
            origin_confidence="unknown",
            dest_confidence="unknown",
        )
        # Complete records make post-import edits, even to defaults, visible to rollback.
        data = {f: data.get(f) for f in next(iter(base.values()))}
        inserts.append(dict(table="letters", id=i, before=None, after=data))
        added[collection] += 1
        flag(i, f"2C_NEW#{n} new source; no verified modern translation")

    changes = []
    for i, row in rows.items():
        if row["latin_text"] != base[i]["latin_text"] and not row["modern_english"]:
            withdraw(i)
        before = {f: v for f, v in base[i].items() if row[f] != v}
        if before:
            changes.append(dict(table="letters", id=i, before=before, after={f: row[f] for f in before}))
        if "latin_text" in before and i not in repaired_moderns and base[i]["modern_english"]:
            flag(
                i,
                "Source changed; review surviving English against the canonical witness"
                if row["modern_english"]
                else "Previous modern body withdrawn; consult the catalogue disposition before translating",
            )
        if "latin_text" in before and row["latin_text"] and not row["modern_english"] and not reasons.get(i):
            flag(i, "Repaired original; prepare an audited modern translation")
    for collection, count in sorted(added.items()):
        row = db.execute("select id,letter_count from collections where slug=?", (collection,)).fetchone()
        changes.append(
            dict(
                table="collections",
                id=row["id"],
                before={"letter_count": row["letter_count"]},
                after={"letter_count": row["letter_count"] + count},
            )
        )
    complete = {**rows, **{e["id"]: e["after"] for e in inserts}}
    missing = {
        i for i, r in complete.items() if r["modern_english"] is None and len(r["latin_text"] or "") > 100
    }
    require(
        not (missing - old_queue - reasons.keys()),
        f"Untracked untranslated-with-source IDs: {sorted(missing - old_queue - reasons.keys())}",
    )
    apparatus = {p["letter_id"] for p in c if p["action"] == "reclassify_apparatus"}
    aliases = {p["letter_id"]: p["canonical_letter_id"] for p in c if "canonical_letter_id" in p}
    aliases.update({c[int(n) - 1]["letter_id"]: i for n, i in RULE["C_duplicate_references"].items()})

    def queue_action(i):
        if i in apparatus:
            return "catalogue only; do not translate editorial material"
        if i in aliases:
            return f"review canonical L{aliases[i]} before translating alias"
        if complete[i]["modern_english"]:
            return "review surviving translation against repaired source"
        return "prepare audited translation from verified witness"

    queue = [
        dict(
            id=i,
            collection=complete[i]["collection"],
            action=queue_action(i),
            modern_present=bool(complete[i]["modern_english"]),
            already_in_quarantine=i in old_queue,
            reason=" | ".join(reasons[i]),
        )
        for i in sorted(reasons)
    ]
    stats.update(
        {
            "donors read": len(donors),
            "C new": len(inserts),
            "queue": len(queue),
            "Step 5 exceptions": len(missing),
            "new queue IDs": len(reasons.keys() - old_queue),
            "old modern bodies newly withdrawn": sum(
                bool(r["modern_english"]) and rows[i]["modern_english"] is None for i, r in base.items()
            ),
        }
    )
    return changes + inserts, queue, receipts, dict(sorted(stats.items()))
