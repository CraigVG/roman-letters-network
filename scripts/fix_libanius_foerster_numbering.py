#!/usr/bin/env python3
"""Apply the audited Libanius concordance and Capo supplement in one transaction."""
import argparse
import csv
import hashlib
import json
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PACKET = ROOT / "data/source_maps/libanius_fix"
DUNCOMBE = "https://www.tertullian.org/fathers/libanius_02_16_letters_to_julian.htm"
PROJECT = "roman_letters_project"
CORRECTED_PEOPLE = {"Priscianus": 897, "Themistius": 900, "Emperor Julian": 476}


def read_json(name):
    return json.loads((PACKET / name).read_text())


def read_csv(name):
    with (PACKET / name).open(newline="") as stream:
        return list(csv.DictReader(stream))


def store(db, fields, row_id=None):
    if row_id is None:
        keys = ", ".join(fields)
        values = ", ".join("?" for _ in fields)
        return db.execute(f"INSERT INTO letters ({keys}) VALUES ({values})", list(fields.values())).lastrowid
    assignments = ", ".join(f"{key}=?" for key in fields)
    db.execute(f"UPDATE letters SET {assignments} WHERE id=?", [*fields.values(), row_id])
    return row_id


def dates(raw):
    years = sorted(set(int(n) for n in re.findall(r"\b[34]\d\d\b", raw)))
    return dict(year_approx=years[0] if len(years) == 1 else None,
                year_min=min(years, default=None), year_max=max(years, default=None))


def body_without_address(text):
    if not text:
        return text
    first, newline, body = text.partition("\n")
    # The old translator rendered edition headings as separate paragraphs.
    # A real opening such as F335 ("To you who come from Greece ...") is prose.
    if newline and len(first) < 130 and re.match(r"^(?:\*\*)?To ", first):
        return body.lstrip()
    return text


def fingerprint(row):
    texts = [row[k] for k in ("latin_text", "english_text", "modern_english")]
    return hashlib.sha256(json.dumps(texts, ensure_ascii=False).encode()).hexdigest()


def validate(db, already_migrated=False):
    volume_x = list(db.execute("SELECT letter_number, latin_text, modern_english FROM letters "
                               "WHERE collection='libanius' AND letter_number BETWEEN 1 AND 839 "
                               "ORDER BY letter_number"))
    if [r[0] for r in volume_x] != list(range(1, 840)) or not all(r[1] and r[2] for r in volume_x):
        raise ValueError("Volume X must contain F1–839 exactly once, each with Greek and English")
    for name, count in (("libanius", 1042), ("isidore_pelusium", 1756)):
        actual = db.execute("SELECT count(*) FROM letters WHERE collection=?", (name,)).fetchone()[0]
        catalog = db.execute("SELECT letter_count FROM collections WHERE slug=?", (name,)).fetchone()[0]
        if already_migrated and name == "libanius":
            # Later imports can fill XI gaps. Every migrated citation must still exist.
            numbers = set(range(1, 840)) | {"zambicari-2-3", "zambicari-2-14"}
            for entry in read_csv("concordance.csv"):
                numbers.update(int(n) for n in entry["foerster"].split(" | ") if n)
            numbers.update(json.loads(line)["foerster_no"] for line in
                           (PACKET / "volume_xi.jsonl").read_text().splitlines())
            present = {r[0] for r in db.execute("SELECT letter_number FROM letters WHERE collection='libanius'")}
            if len(numbers) != count or not numbers <= present:
                raise ValueError("Missing migrated Libanius citations")
            count = len(present)
        if (actual, catalog) != (count, count):
            raise ValueError(f"{name} count mismatch: {actual}, catalog {catalog}")
    if db.execute("SELECT letter_number FROM letters WHERE collection='libanius' GROUP BY letter_number "
                  "HAVING count(*)>1").fetchone():
        raise ValueError("Duplicate Libanius number")
    for collection, slugs in (("libanius", ["f"+str(json.loads(line)["foerster_no"]) for line in
                              (PACKET/"volume_xi.jsonl").read_text().splitlines()]),
                              ("isidore_pelusium", [f"capo{n}" for n in range(1339, 1342)])):
        for slug in slugs:
            if not db.execute("SELECT id FROM letters WHERE collection=? AND route_slug=? "
                              "AND latin_text IS NOT NULL AND modern_english IS NOT NULL",
                              (collection, slug)).fetchone():
                raise ValueError(f"Incomplete supplement {slug}")


def migrate(db):
    db.row_factory = sqlite3.Row
    if db.execute("SELECT 1 FROM letters WHERE ref_id='libanius.foerster.ep.1'").fetchone():
        validate(db, already_migrated=True)
        return False

    rows = {r["id"]: r for r in db.execute("SELECT * FROM letters WHERE collection='libanius'")}
    concordance = read_csv("concordance.csv")
    if set(rows) != {int(r["local_id"]) for r in concordance}:
        raise ValueError("Libanius inventory differs from the audited baseline")
    for entry in concordance:
        row = rows[int(entry["local_id"])]
        if (row["ref_id"], str(row["letter_number"]), fingerprint(row)) != (
                entry["ref_id"], entry["old_number"], entry["text_sha256"]):
            raise ValueError(f"Source drift at {entry['ref_id']}")

    columns = {r["name"] for r in db.execute("PRAGMA table_info(letters)")}
    for col in ("route_slug", "addressed_to"):
        if col not in columns:
            db.execute(f"ALTER TABLE letters ADD COLUMN {col} TEXT")
    db.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_letters_route_slug ON letters(collection,route_slug) WHERE route_slug IS NOT NULL")
    db.execute("CREATE INDEX IF NOT EXISTS idx_letters_collection_number ON letters(collection,letter_number)")
    edition = {int(r["foerster"]): r for r in read_csv("edition.csv")}
    greek = read_json("greek.json")
    translations = read_json("translations_x.json")
    duncombe = read_json("duncombe.json")
    modern_xi = read_json("translations_duncombe_xi.json")
    uncertain = {int(r["local_id"]) for r in read_csv("recipient_review.csv")}
    keepers = {}
    for entry in concordance:
        old = rows[int(entry["local_id"])]
        if str(old["id"]) in duncombe or old["source_url"].endswith("2011_djvu.xml"):
            continue
        for i, number in enumerate(entry["foerster"].split(" | ")):
            keepers[int(number)] = old["id"] if i == 0 else None

    for n in range(1, 840):
        ed = edition[n]
        row_id = keepers.get(n)
        separated = str(n) in translations
        name = ed["addressed_to"] or None
        fields = dict(collection="libanius", sender_id=366, ref_id=f"libanius.foerster.ep.{n}",
                      letter_number=n, route_slug=f"f{n}", addressed_to=name,
                      subject_summary=f"Letter to {name}" if name else "Addressee lost",
                      scan_url=ed["scan"], **dates(ed["date"]))
        if not separated:
            fields["modern_english"] = body_without_address(rows[row_id]["modern_english"])
            fields["english_text"] = body_without_address(rows[row_id]["english_text"])
            # Legacy summaries came from an earlier, sometimes misaligned translation.
            # Show a literal excerpt of the current text wherever the old teaser lacks support.
            old_summary = rows[row_id]["quick_summary"] or ""
            if old_summary and not any(old_summary in (fields[k] or "") for k in ("english_text", "modern_english")):
                opening = fields["modern_english"].split("\n")[0]
                sentence = re.split(r"(?<=[.!?])\s", opening, maxsplit=1)[0]
                fields["quick_summary"] = sentence if len(sentence) <= 180 else None
        if separated or row_id in uncertain or name == "Emperor Julian":
            fields.update(recipient_id=CORRECTED_PEOPLE.get(name), dest_place=None, dest_lat=None,
                          dest_lon=None, dest_confidence="unknown", distance_km=None)
        if separated:
            fields.update(latin_text=greek[str(n)]["greek"], modern_english=translations[str(n)],
                          english_text=None, translation_source=PROJECT, source_url=greek[str(n)]["source"],
                          quick_summary=None, topics=None, carrier_name=None, carrier_role=None,
                          carrier_mentioned=None, interesting_note=(
                              f"Förster, Libanii opera X (1921), pp. {ed['pages']}. "
                              f"Edition date: {ed['date']}. Greek from First1KGreek (CC BY-SA 4.0), "
                              "with editorial apparatus omitted. English by the Roman Letters project."))
            if row_id and any(db.execute(f"SELECT 1 FROM {t} WHERE letter_id=?", (row_id,)).fetchone()
                              for t in ("people_mentioned", "places_mentioned")):
                raise ValueError(f"Composite {row_id} has mentions that require assignment")
        keepers[n] = store(db, fields, row_id)

    for entry in concordance:
        old = rows[int(entry["local_id"])]
        oid = str(old["id"])
        if oid not in duncombe:
            continue
        link = DUNCOMBE + "#C" + str(int(oid)-6722)
        if not entry["foerster"]:
            item = old["ref_id"].split(".")[-1]
            label = f"Zambicari II.{item}"
            slug = f"zambicari-2-{item}"
            store(db, dict(letter_number=slug, route_slug=slug, addressed_to="Julian",
                           recipient_id=476, year_approx=363 if item=="3" else None,
                           year_min=363 if item=="3" else None, year_max=363 if item=="3" else None,
                           subject_summary=f"{label}, addressed to Julian",
                           interesting_note=f"{label}. Transmitted in Zambicari’s Latin. English by John Duncombe (1784).",
                           english_text=duncombe[oid], translation_url=link), old["id"])
            continue
        n = int(entry["foerster"])
        ed = edition[n]
        note = (f"John Duncombe (1784), item {int(oid)-6722}, printed as {entry['old_number']}. "
                f"Wolf {ed['wolf']} corresponds to Förster {n}.")
        if n == 1236:
            note += " Duncombe attributes the letter to Julian. Förster’s heading addresses Ulpianus."
        if n in keepers:
            target = keepers[n]
            prior = db.execute("SELECT interesting_note FROM letters WHERE id=?", (target,)).fetchone()[0]
            store(db, dict(english_text=duncombe[oid], translation_url=link,
                           interesting_note="\n\n".join(filter(None, (prior, note)))), target)
            for table in ("people_mentioned", "places_mentioned"):
                db.execute(f"UPDATE {table} SET letter_id=? WHERE letter_id=?", (target, old["id"]))
            db.execute("DELETE FROM letters WHERE id=?", (old["id"],))
        else:
            store(db, dict(ref_id=f"libanius.foerster.ep.{n}", letter_number=n, route_slug=f"f{n}",
                           addressed_to=ed["addressed_to"], recipient_id=None, latin_text=greek[str(n)]["greek"],
                           modern_english=modern_xi[str(n)], english_text=duncombe[oid], source_url=greek[str(n)]["source"],
                           translation_source=PROJECT,
                           scan_url=ed["scan"], translation_url=link, interesting_note=note+" Modern English by the Roman Letters project.",
                           subject_summary="Letter to "+ed["addressed_to"], **dates(ed["date"])), old["id"])

    # Numeric 1035 historically served Duncombe's F493. Preserve the XI row and its original ref_id.
    db.execute("UPDATE letters SET route_slug='f1035' WHERE ref_id='libanius.foerster11.ep.1035'")
    # The supplied dossiers identify the offices/persons independently of homonymous database rows.
    dossier_names = {"Salutius": "Saturninus Secundus Salutius", "Euethius": "Euethius, assessor to Domitianus",
                     "Domitianus": "Domitianus, governor of Euphratensis",
                     "Teutomeres": "Teutomeres, correspondent of Libanius",
                     "Ulpianus": "Ulpianus, governor of Arabia"}
    for line in (PACKET / "volume_xi.jsonl").read_text().splitlines():
        item = json.loads(line)
        n, name, year = item["foerster_no"], item["addressee"], item["date"]
        person = dossier_names[name]
        db.execute("INSERT INTO authors(name,notes) VALUES (?,?) ON CONFLICT(name) DO NOTHING",
                   (person, item["notes"].split("\n")[0]))
        pid = db.execute("SELECT id FROM authors WHERE name=?", (person,)).fetchone()[0]
        if name == "Ulpianus":
            db.execute("UPDATE letters SET recipient_id=? WHERE ref_id='libanius.foerster.ep.1236'", (pid,))
        ed = item["sources"][0]
        store(db, dict(collection="libanius", sender_id=366, recipient_id=pid, addressed_to=name,
                       ref_id=f"libanius.foerster.ep.{n}", route_slug=f"f{n}", letter_number=n,
                       year_approx=year, year_min=year, year_max=year,
                       subject_summary="Letter to "+name, latin_text=item["greek"], modern_english=item["english"],
                       source_url=ed["url"], scan_url=ed["url"], translation_source=PROJECT,
                       interesting_note=f"{ed['label']}. Wolf {item['wolf_no']}. English by the Roman Letters project.\n\n{item['notes']}"))

    isidore = db.execute("SELECT id FROM authors WHERE name='Isidore of Pelusium'").fetchone()[0]
    addressees = "Eutonius, Oursenouphios, and Alphius"
    for item in read_json("capo.json"):
        n, page = item["number"], item["page"]
        slug = f"capo{n}"
        # Capo’s critical apparatus belongs beside the translation, outside the English body.
        variants = re.findall(r" \[([^\]]+)\]", item["english"])
        body = re.sub(r" \[[^\]]+\]", "", item["english"])
        scan = f"https://archive.org/details/studiitalianidif09fireuoft/page/n{page+10}/mode/1up"
        store(db, dict(collection="isidore_pelusium", sender_id=isidore, addressed_to=addressees,
                       letter_number=slug, route_slug=slug, ref_id=f"isidore_pelusium.{slug}",
                       subject_summary="Letter to "+addressees, latin_text=item["greek"],
                       modern_english=body, translation_source=PROJECT, source_url=scan, scan_url=scan,
                       interesting_note=f"Nazareno Capo, Studi italiani di filologia classica 9 (1901), p. {page}. "
                                        f"Capo {n}, Évieux {n+1}, Lake S {n+2}. Omitted in PG 78. "
                                        "English by the Roman Letters project." + (" " + ". ".join(variants) + "." if variants else "")))
    db.execute("UPDATE collections SET letter_count=(SELECT count(*) FROM letters WHERE collection=slug) "
               "WHERE slug IN ('libanius','isidore_pelusium')")
    validate(db)
    return True


def apply(path, dry_run=False):
    if not path.is_file():
        raise FileNotFoundError(path)
    # Run the real migration against an in-memory snapshot for a read-only rehearsal.
    db = sqlite3.connect(":memory:" if dry_run else path)
    try:
        if dry_run:
            source = sqlite3.connect(path.resolve().as_uri()+"?mode=ro", uri=True)
            try:
                source.backup(db)
            finally:
                source.close()
        db.execute("PRAGMA foreign_keys=ON")
        db.execute("BEGIN IMMEDIATE")
        changed = migrate(db)
        db.commit()
        return changed
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=ROOT/"data/roman_letters.db")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    changed = apply(args.database, args.dry_run)
    print(("Dry run: " if args.dry_run else "") +
          ("1042 Libanius and 1756 Isidore rows validated" if changed else "Already migrated and validated"))
