# Roman Letters phase 2D re-audit fixes

**Claim level — candidate.** I confirmed all six mechanisms against the read-only corpus or the cited editions. The v2 sidecars are ready for independent re-audit. Neon's v1 error rate and field gates describe its original sample. They have not been re-estimated on v2.

## What changed

1. **Pliny’s provincial calendar.** The Latin of X.35 records the regular vows. X.100 explicitly renews the vows of the preceding year. With the September arrival in X.17a and the alternative starting years already allowed by v1, the defensible calendar envelopes are 109–111 before X.35, 110–112 for X.35–99 and 111–113 from X.100. These are calendar years spanning parts of two anniversaries of arrival. In `geography.py` both date bounds now advance together and the itinerary distinguishes Pliny from imperial replies. X.118 keeps its original lower bound of 111. There is no claim to date each individual letter to one year. [Pliny X.17a and X.35](https://attalus.org/old/pliny10a.html) and [X.100](https://attalus.org/pliny/ep10b.html).

2. **Existing people.** The old check compared complete display names. The shared person generator now resolves the four reviewed keys wherever they occur. Gregory IV.36 and the Latin of VIII.7 both name Leo of Catania (1688). Gregory IX.98 names the curator of Ravenna, and the same register’s IX.92 and IX.133 name Theodorus curator (1703). Dalton assigns the five relevant Sidonius letters, including the three on “Dear Felix” (1242), to Magnus Felix. Julian’s Priscus is the philosopher whom Libanius 947 associates with Julian (3167). The eight recipient patches point directly to those rows. [Sidonius, Dalton’s index](https://www.tertullian.org/fathers/sidonius_letters_00_5_people.htm) and [Gregory IX.98](https://www.newadvent.org/fathers/360209098.htm).

   The general screen checks both name columns of every author. It normalizes common Latin/English forms, accents, titles and shortened multi-part names. It reports role or contextual token overlap and collections of attestation. Every original or newly proposed key has a record in `identity_candidates.jsonl`, even when the screen finds nothing. Two further pairs deserve prosopographical review. Gregory VIII.14 names a first defensor, while 1696 serves as defensor in Corsica (XI.125). Basil 20–21 address Leontius the sophist, while 908 is a rhetorician linked to Libanius 106, 713 and 749. Office and name alone do not settle either identity. Other hits include a composite Andrew (149, Felix III and Gregory), several bishops combined under John (1666, Hormisdas and Gregory), and the soldier Valerius Paulinus alias Ammonas (2709), whose papyrus biography distinguishes him from Pliny’s correspondent. The screen produces a review list. Unrecognized aliases and Greek-only names still need specialist review. Only the four supported mappings were made. One further v1 proposed person, John IV, loses his only link for the separate salutation issue below.

3. **Endpoint provenance.** V1 erased any endpoint that matched the former authority’s coordinates or had author-derived confidence. It could destroy a valid city and then erase a valid distance. The Hippo clergy’s Latin rubric (78), the Roman Senate rubric (6025), and the five Constantinople rubrics (631, 684, 783, 785, 793) support keeping their original points and confidence. The independently unsupported destinations on 78 and 6025 still clear. Cicero Fam. V.4 (13164) is a further confirmed example. The English heading places Metellus in Rome. The corrected route uses Dyrrachium and Rome.

   The generator checks the new authority or edition and explicit provenance. Equality of coordinates alone now sends the endpoint to review. In particular, Cassiodorus and the issuing royal court can both be associated with Ravenna. A royal salutation establishes a sender but cannot by itself invalidate that city. Withdrawing a v1 deletion leaves the historical location unresolved. A changed opposite endpoint cannot generate a numeric route length from a disputed point. Explicitly authority-derived destinations can still clear, including the old Praetextatus point in Symmachus 4889. This conservative rule accounts for most of the reduction in proposals.

4. **Augustine Ep. 10.** The letter itself distinguishes Augustine’s community from Carthage. Teske’s introduction places the community at Thagaste, and the note to Ep. 8 places Augustine there in this exchange. The isolated Hippo claim in the introduction to Ep. 10 conflicts with that sequence. NPNF dates the letter to 389. The build proposes Thagaste at contextual confidence, keeps Carthage as the contextual destination, estimates 389 inside the existing editorial envelope and recomputes the route. [Augustine Ep. 10](https://www.newadvent.org/fathers/1102010.htm), [Teske, Letters 1–99](https://wesleyscholar.com/wp-content/uploads/2019/04/Augustine-Letters-1-99.pdf), and [Pleiades, Thagaste](https://pleiades.stoa.org/places/315198).

5. **Theodore Studite.** The earlier PBE extractor could take the introductory span of a list when it missed a letter-specific parenthesis. Both extraction paths now restrict prose dates to singular citations and the parenthesis parser recognizes the edition’s “a.”, uncertain dates and semicolon qualifications. I refreshed the PBE part of the offline concordance from the complete indexed dossier cache. Ep. 10 is 801–806. Anna’s biography gives the individual date 809–811 for Ep. 42 later in the same entry. Ep. 55 is tentatively 811–815 in its recipient’s dossier. Ep. 217 is 816–818. Seven of Neon’s ten flagged patches already had the right replacement value (an unknown point year or the correct lower bound) and retain that value with corrected evidence. The changes to upper bounds and corresponding location evidence are in the diff. Group-only evidence is withheld unless the corpus has an independent outer bound such as the third-exile dossier. [PBE Ep. 10](https://pbe.kcl.ac.uk/data/D59/F66.htm), [Ep. 42](https://pbe.kcl.ac.uk/data/D04/F16.htm), [Ep. 55](https://pbe.kcl.ac.uk/data/D23/F18.htm), and [Ep. 217](https://pbe.kcl.ac.uk/data/D42/F59.htm).

6. **Symmachus.** I checked the Seeck OCR headings and the following incipits against the two database bodies. XVII gives 370–379? before the letter beginning “Ambrosium”. XXXVII gives 382–383? before “Litterae tuae”. The parser previously converted the first number into a point whenever it encountered a question mark. It now preserves both bounds with medium confidence and leaves the point year unknown. The same correction also catches row 5366 (Book VII), where the heading before “Amicitiae parentum” gives 399–400?. An uncertain single-year heading still yields an approximate point. [Seeck, MGH AA VI.1, edition OCR](https://archive.org/download/qaureliisymmach00seecgoog/qaureliisymmach00seecgoog_djvu.txt).

## Small collections and re-audit priorities

I compared every v1 field in the twelve unsampled collections to its database value and checked the resulting letter bundles against the available text, edition heading or recovery record. The per-collection findings are below. `small_collection_check.jsonl` lists each source, witness and v1/v2 line number. This was an internal self-check.

The Pelagius II collection needs particular attention. In 10654 the editorial title names John, but the Latin salutation addresses all the bishops convened by him. V2 records the corporate addressee. In 10706 the salutation names Aunarius as sender and Stephen as recipient, while the database still names Pelagius II as sender. The recipient proposal stands. The sender and placement remain a separate attribution question. Bede 7683’s summary describes a request for sources, while PL 94 and Giles describe dispatch of the completed History. Canterbury remains an inference from the recipient’s office. [Giles’s Bede](https://www.elfinspell.com/MedievalMatter/Bede/Giles-MinorHistoricalWorks/Epistle1-ToAlbinus.html).

Start the fresh independent check with the five previously failing fields and their paired coordinates, distances and date bounds. Include the disputed Ravenna origins, PBE citations newly recognized or withdrawn, the unresolved same-name officeholders and the twelve small collections. For Ignatius compare the relevant letter endings with HE III.36. For Nilus distinguish a later literary construction from a dated historical delivery. A conflicting individual rubric, independent dateline or prosopographical attestation should reopen the corresponding proposal. [Eusebius III.36](https://www.newadvent.org/fathers/250103.htm) and [Bossina on the Gainas dossier](https://www.research.unipd.it/handle/11577/2475195).

## Reproduction

Run from this directory with the original Roman Letters database and PHASE2_QUEUE.csv available. The normal build uses the bundled edition_index.json offline. All SQLite reads specify read-only mode. The v1 files preserve the original order used by Neon. The comparison keys are letter ID and field.

```sh
python3 -B scripts/build.py
python3 -B scripts/verify.py
python3 -B scripts/compare_v2.py
```

The verifier tests literal old values, links, gazetteer points, date ordering, derived distances and representative regressions for all six mechanisms. The comparison writes patch_diff.jsonl, identity_candidates.jsonl, small_collection_check.jsonl and the tables below.

## Reproducible counts

12,046 → **10,404** field proposals on **2,133** letters. 119 → **114** proposed people. 9,541 patch records are identical. 431 existing endpoints are explicitly pending review.

“Changed value” compares the replacement for the same letter and field. “Evidence only” includes changes to source, confidence or evidence with the same replacement. Added and removed rows can be distinguished from null replacements by their line numbers in patch_diff.jsonl.

| Reason | removed | changed value | added | evidence only |
|---|---|---|---|---|
| Augustine community, date and dependent route | 0 | 7 | 0 | 5 |
| Bede concordance and contextual destination | 0 | 0 | 0 | 5 |
| Cicero attested Rome destination and distance | 1 | 4 | 0 | 0 |
| Endpoint provenance or dependent distance | 1673 | 0 | 0 | 96 |
| PBE individual citation and dependent fields | 12 | 148 | 3 | 430 |
| Pelagius corporate salutation | 0 | 1 | 1 | 0 |
| Pliny calendar-year bands | 11 | 36 | 45 | 65 |
| Reused historical authority | 0 | 8 | 0 | 0 |
| Seeck uncertain interval | 0 | 3 | 6 | 0 |
| Total | 1697 | 207 | 55 | 601 |

### The original flagged patch IDs

| Pattern | V1 IDs | Removed | Changed value | Evidence only | Identical |
|---|---|---|---|---|---|
| 1 | 47 | 11 | 36 | 0 | 0 |
| 2 | 8 | 0 | 8 | 0 | 0 |
| 3 | 26 | 26 | 0 | 0 | 0 |
| 4 | 5 | 0 | 5 | 0 | 0 |
| 5 | 10 | 0 | 3 | 7 | 0 |
| 6 | 2 | 0 | 2 | 0 | 0 |

### Totals by field

| Field | V1 | V2 | Net |
|---|---|---|---|
| addressed_to | 100 | 101 | +1 |
| dest_confidence | 315 | 202 | -113 |
| dest_lat | 535 | 333 | -202 |
| dest_lon | 535 | 333 | -202 |
| dest_place | 196 | 191 | -5 |
| distance_km | 820 | 412 | -408 |
| origin_confidence | 1097 | 851 | -246 |
| origin_lat | 1164 | 915 | -249 |
| origin_lon | 1164 | 915 | -249 |
| origin_place | 866 | 866 | +0 |
| recipient_id | 517 | 517 | +0 |
| sender_id | 337 | 337 | +0 |
| year_approx | 1604 | 1604 | +0 |
| year_max | 1390 | 1433 | +43 |
| year_min | 1406 | 1394 | -12 |

### Totals by collection

| Collection | V1 | V2 | Net |
|---|---|---|---|
| alcuin_york | 30 | 30 | +0 |
| ambrose_milan | 63 | 25 | -38 |
| athanasius_alexandria | 7 | 7 | +0 |
| augustine_hippo | 213 | 186 | -27 |
| avitus_vienne | 63 | 24 | -39 |
| basil_caesarea | 77 | 33 | -44 |
| bede | 5 | 5 | +0 |
| boniface | 40 | 31 | -9 |
| cassiodorus | 2308 | 1306 | -1002 |
| chrysostom | 9 | 9 | +0 |
| cicero_atticus | 936 | 936 | +0 |
| cicero_familiares | 23 | 22 | -1 |
| cyprian_carthage | 31 | 11 | -20 |
| desiderius_cahors | 4 | 4 | +0 |
| ennodius_pavia | 122 | 41 | -81 |
| epistulae_austrasicae | 350 | 350 | +0 |
| epistulae_langobardorum | 99 | 99 | +0 |
| epistulae_merowingici | 108 | 108 | +0 |
| epistulae_wisigothicae | 207 | 207 | +0 |
| gelasius_i | 4 | 1 | -3 |
| gregory_great | 185 | 109 | -76 |
| gregory_nazianzus | 12 | 12 | +0 |
| hormisdas | 49 | 23 | -26 |
| ignatius_antioch | 38 | 38 | +0 |
| jerome | 380 | 361 | -19 |
| julian_emperor | 93 | 76 | -17 |
| leo_great | 55 | 29 | -26 |
| libanius | 151 | 133 | -18 |
| nilus_ancyra | 21 | 21 | +0 |
| paulinus_nola | 50 | 28 | -22 |
| pelagius_ii | 2 | 3 | +1 |
| pliny_younger | 779 | 813 | +34 |
| pope_felix_iii | 9 | 9 | +0 |
| ruricius_limoges | 38 | 18 | -20 |
| severus_antioch | 201 | 201 | +0 |
| sidonius_apollinaris | 101 | 68 | -33 |
| symmachus | 1043 | 1025 | -18 |
| synesius_cyrene | 34 | 16 | -18 |
| theodore_studite | 3853 | 3844 | -9 |
| theodoret_cyrrhus | 196 | 90 | -106 |
| venantius_fortunatus | 57 | 52 | -5 |

### Collections missed by the Neon patch sample

| Collection | Letters | V1 fields | V2 fields | Quick check |
|---|---|---|---|---|
| alcuin_york | 8 | 30 | 30 | Summary-only stubs share a career point. Withholding the point and its dependent mileage leaves the dispatch city unknown. These rows supply no historical dateline. |
| athanasius_alexandria | 1 | 7 | 7 | NPNF 48 matches the purity incipit and explicitly names Amun before 354. Withhold the Ravenna point inherited from Thrasamund. |
| bede | 1 | 5 | 5 | The A register matches PL 94 Ep. 1 and Giles Ep. 1 to Albinus. Bede sends a completed work. The catalogue calls it a request for sources. Canterbury remains contextual and the route length is conditional on both endpoints. |
| chrysostom | 3 | 9 | 9 | The title-only widow and Theodore rows supply no dispatch dateline. The geographic proposals remove a career point. Dates and authorship need separate evidence. |
| cicero_familiares | 2 | 23 | 22 | Latin AUC dateline and English delivery heading agree on the route. V.2 names Celer proconsul in Cisalpine Gaul. V.4 names Metellus consul at Rome, from Dyrrachium. V1 erased Rome. |
| desiderius_cahors | 1 | 4 | 4 | A textless stub describes Nanthild but links Hereuleva. The A register supplies no edition. Withhold the replacement identity and the former Ravenna endpoint. |
| gelasius_i | 1 | 4 | 1 | Thiel 29 names Natalis episcopus and dates the letter to 495. The salutation gives no see. Check the Salona homonym and destination independently. |
| gregory_nazianzus | 3 | 12 | 12 | NPNF Ep. 40 names Basil and dates the vacancy to 370. Epp. 7 and 20 concern Gregory’s brother Caesarius. Ep. 20’s database summary describes a different document. The Clermont point belongs to the former Gallic bishop. The receiving cities remain open. |
| ignatius_antioch | 7 | 38 | 38 | Eusebius HE III.36 groups four letters at Smyrna and three at Troas. Check representative points and computed route lengths. Removing the common point year leaves inherited date bounds open to review. |
| nilus_ancyra | 7 | 21 | 21 | The Greek Gainas headings or immediately preceding Gainas heading govern the dossier. Bossina questions historical dispatch. Removing calendar values leaves the literary recipient intact. The literary date remains open. |
| pelagius_ii | 2 | 2 | 3 | PL 72 row 10654 names John in the title but addresses bishops in the salutation. In 10706, Aunarius writes to Stephen about the Life of Amator. The sender and catalogue attribution need separate review. |
| pope_felix_iii | 3 | 9 | 9 | The Thiel 18 Latin rubric identifies Andrew of Thessalonica. The other two are textless. The A register found no edition match. Neither the old Antioch points nor exact destinations are established. |

### Identity scan and input fingerprints

Screened 119 person keys against 3,778 existing authors. 107 keys produced 844 candidate pairs, including name-only matches. Each pair records overlapping name tokens, role or context, and shared collections. Four reviewed authority links are recorded in the generator. Other hits are leads.

- patches_v1.jsonl `b4956fc5ba2d1593cb0b896217d5ecb0c586abb00cf9d97ad6236647925c47e1`
- new_people_v1.jsonl `3093386d04b7a796fc8806ad107a2aa447a7a9f71bd51b67d6206565f7560fde`
- patches.jsonl `7ff8dd17e1540e3205204a5eb2b9a93b9a58a9da37a55cd806bc84edc86de118`
- new_people.jsonl `9e04d3cf315f56d8d69b12c1433d444d956f9f5ee79e02d48247bb8d51d1f188`
