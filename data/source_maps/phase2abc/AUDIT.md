# Independent Adversarial Audit: Phase 2A, 2B, and 2C Roman Letters Correction Packages

**Audit date:** 2026-12-05. **Claim level:** `vetted` (independent cross-provider adversarial audit of Codex-produced Phase 2A, 2B, and 2C packages using fixed RNG seed `20261207`, `n = 457` primary stratified/census items + `1` targeted Cyprian crosswalk item = `458` verdicts, plus full-corpus structural and forensic scans across all 1,106 active records).

## Executive Summary

- **Package 2A (`A-source-recovery`, 358 recovered + 1 editorial entry):** **FAIL** on constituent patch-type gates (`both` 1/50 = 2.00%, Wilson 95% upper bound 10.50% >= 10%; `original_only` 3/39 = 7.69%, Wilson 95% upper bound 20.32% >= 10%). Overall primary rate is 4/132 (3.03%, Wilson 95% CI 1.18%–7.53%, 0 regressions). `english_only` (0/42, upper bound 8.38%) and `editorial_entry` (0/1, 100% census) **PASS**. All 82/82 Cyprian ANF-to-CSEL pairings, including **ANF 65 (`L4191`) = Hartel CSEL 3.2 Ep. 1**, verified live against Open Greek and Latin GitHub XML and New Advent. **Safe to apply after 6 defective exclusions + 4 duplicate holdbacks:** **348 of 358** recovered rows (plus editorial entry `L7736`; strip stray PL/PG column numbers on 19 remaining rows).
- **Package 2B (`B-realignment`, 321 patches):** **PASS** overall (0/125 = 0.00%, Wilson 95% CI 0.00%–2.98%, 0 regressions, 1 `unclear`) and **3/3 patch types PASS** (`whole_field_move` 0/40, `replacement_text` 0/45 wrong + 1 `unclear`, `needs_retranslation` 0/40; all Wilson 95% upper bounds <= 8.76%). Zero SHA-256 or donor mismatches across all 321 patches; zero retranslation regressions across all 75 requests. **Safe to apply immediately:** **320 of 321** patches, holding back only **`2B#174`** (`L8578`, Pearse 2025 translation with unverified PD dedication, self-flagged in `publication_rights`). For strict human-only publication, also hold **23** medium-confidence Sophia Scriptura CC0 AI `modern_english` patches (**297/321**), and coordinate 13 `2A∩2B` overlaps and 18 `2B∩2C` collisions (prefer 2C on 6 Isidore OCR moves).
- **Package 2C (`C-text-repair`, 402 patches + 25 proposed new entries):** **`patches.jsonl` PASS (8/8 patch types PASS)** (0/175 = 0.00%, Wilson 95% CI 0.00%–2.15%, 0 regressions; `replace:latin_text` 0/60, Wilson upper bound 6.02%; all 7 smaller patch types 100% census-audited with exact 0/115 = 0.00% errors). **`new_rows.jsonl` FAIL** (3/25 = 12.00%, Wilson 95% CI 4.17%–29.96%) due solely to the 3 Innocent I appendix/Arabic items (`2C_NEW#19–#21`, two Byzantine forgeries and one 17th-century Latin translation of a dubious Arabic fragment). All other **22/22** proposed new entries—including all 13 Gregory the Great PL 77 letters—are real ancient letters verified absent from `roman_letters.db` under both PL and MGH numbering. **Safe to apply immediately:** **395 of 402** patches (hold and strip leaked Maurist footnotes / PL column numbers on 7 out-of-sample rows before applying) and **22 of 25** `new_rows` (excluding `2C_NEW#19–#21`).

## Sampling Design, Reproducibility, and Input Fingerprints

- **Fixed RNG seed:** `20261207`, implemented in [draw_sample.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/draw_sample.py).
- **Read-only database:** `/Users/craigvandergalien/Documents/GitHub/roman-letters-network/data/roman_letters.db` opened strictly with `?mode=ro`.
- **Wilson 95% CI formula:** two-sided Wilson score interval (`z = 1.959963984540054`), matching Phase 2D (`audit_neon_v2/work/compute_stats.py`).
- **Gate rule:** per package and per patch type, Wilson 95% upper bound on `wrong + regression` strictly `< 10.0%` and `regression <= 1`. For small patch types (`N < 35`) audited by **100% census** (`n = N`), both the infinite-population Wilson 95% CI and the exact zero-variance finite-population rate (`0/N = 0.00%` -> PASS, or `k/N > 0` -> FAIL) are reported.
- **Input SHA-256 fingerprints:**
  - `2A_recovered`: `ffec6ee3147b6cc4ee6a1922ac167f928a21ec1a0b69fe810ace8742172f466b`
  - `2A_sources`: `9ff8d1662161cc27df8b4dbbf748ec896e889e1b294c68af20f47f7c93cf78f0`
  - `2B_patches`: `cde39c0854b2e16b19111b436d6b3a9804bac4effa241d1927a86b35fee52a39`
  - `2B_review`: `2bb411b802a34705f00d8aa8ff3e5558863b7e6cf94c50f141c97a7c581d968f`
  - `2C_patches`: `77881221ac3aa6982b0b26e7271013911e4f48bec5caf155038822f47406b5a5`
  - `2C_constituents`: `4bb23c8441bccbda877392eee5cb811b565977581eea86310b7ca10b494563f4`
  - `2C_new_rows`: `61db40a8c9369c5f1755b6f255097eec74e2cc7b04ca27c7b0e09c75ab752dd0`
- **Stratification (Hamilton largest-remainder proportional apportionment by collection / collection×field):**
  - **2A (`n = 132` primary + 1 targeted):** `both` `n = 50` of `277` ({'ambrose_milan': 1, 'athanasius_alexandria': 5, 'bede': 1, 'chrysostom': 1, 'cyprian_carthage': 15, 'theodoret_cyrrhus': 27}); 100% census of `original_only` (`39/39`), `english_only` (`42/42`), and `editorial_entry` (`1/1`); plus separate `targeted_check` on Cyprian ANF 65 (`L4191`, `2A#270`, excluded from primary pools to prevent pooling bias).
  - **2B (`n = 125` primary):** `whole_field_move` `n = 40` of `119`; `replacement_text` `n = 45` of `127`; `needs_retranslation` `n = 40` of `75`, covering all 7 collections and all active `(collection, field)` cells.
  - **2C (`n = 200` primary):** `replace:latin_text` `n = 60` of `287`; 100% census of all 7 remaining patch types (`115/115`) and 100% census of `new_rows.jsonl` (`25/25`).

## Gate Results: Per Package and Per Patch Type

### Package-Level Summary

| Package | Scope | Pop (`N`) | Sample (`n`) | Correct | Wrong | Reg. | Unclear | Error Rate | Wilson 95% CI | Gate |
|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| **2A** | Active (`recovered + editorial`) | 359 | 132 | 128 | 4 | 0 | 0 | 3.03% | 1.18%–7.53% | **FAIL (patch types 'both' and 'original_only' fail gate; safe with exclusions)** |
| **2B** | All patches (`patches.jsonl`) | 321 | 125 | 124 | 0 | 0 | 1 | 0.00% | 0.00%–2.98% | **PASS** |
| **2C (patches)** | `patches.jsonl` only | 402 | 175 | 175 | 0 | 0 | 0 | 0.00% | 0.00%–2.15% | **PASS (8/8 patch types)** |
| **2C (new_rows)** | `new_rows.jsonl` (100% census) | 25 | 25 | 22 | 3 | 0 | 0 | 12.00% | 4.17%–29.96% | **FAIL (3/25 spurious)** |
| **2C (combined)** | `patches + new_rows` | 427 | 200 | 197 | 3 | 0 | 0 | 1.50% | 0.51%–4.32% | **PASS (patches.jsonl 8/8 PASS) / FAIL (new_rows.jsonl 3/25 spurious Innocent entries)** |

### Per-Patch-Type Breakdown

| Package | Patch Type | Pop (`N`) | Sample (`n`) | Design | Correct | Wrong | Reg. | Unclear | Error Rate | Wilson 95% CI | Gate |
|---|---|---:|---:|---|---:|---:|---:|---:|---:|---|---|
| 2A | `both` | 277 | 50 | stratified | 49 | 1 | 0 | 0 | 2.00% | 0.35%–10.50% | **FAIL** |
| 2A | `original_only` | 39 | 39 | 100% census | 36 | 3 | 0 | 0 | 7.69% | 2.65%–20.32% | **FAIL** |
| 2A | `english_only` | 42 | 42 | 100% census | 42 | 0 | 0 | 0 | 0.00% | 0.00%–8.38% | **PASS** |
| 2A | `editorial_entry` | 1 | 1 | 100% census | 1 | 0 | 0 | 0 | 0.00% | 0.00%–79.35% | **PASS (100% census, exact 0.00%)** |
| 2B | `whole_field_move` | 119 | 40 | stratified | 40 | 0 | 0 | 0 | 0.00% | 0.00%–8.76% | **PASS** |
| 2B | `replacement_text` | 127 | 45 | stratified | 44 | 0 | 0 | 1 | 0.00% | 0.00%–7.87% | **PASS** |
| 2B | `needs_retranslation` | 75 | 40 | stratified | 40 | 0 | 0 | 0 | 0.00% | 0.00%–8.76% | **PASS** |
| 2C | `replace:latin_text` | 287 | 60 | stratified | 60 | 0 | 0 | 0 | 0.00% | 0.00%–6.02% | **PASS** |
| 2C | `replace:english_text` | 1 | 1 | 100% census | 1 | 0 | 0 | 0 | 0.00% | 0.00%–79.35% | **PASS (100% census, exact 0.00%)** |
| 2C | `duplicate_reference` | 32 | 32 | 100% census | 32 | 0 | 0 | 0 | 0.00% | 0.00%–10.72% | **PASS (100% census, exact 0.00%)** |
| 2C | `review_spurious_record` | 28 | 28 | 100% census | 28 | 0 | 0 | 0 | 0.00% | 0.00%–12.06% | **PASS (100% census, exact 0.00%)** |
| 2C | `reclassify_apparatus` | 22 | 22 | 100% census | 22 | 0 | 0 | 0 | 0.00% | 0.00%–14.87% | **PASS (100% census, exact 0.00%)** |
| 2C | `retain_edition_witness` | 19 | 19 | 100% census | 19 | 0 | 0 | 0 | 0.00% | 0.00%–16.82% | **PASS (100% census, exact 0.00%)** |
| 2C | `reclassify_appendix` | 8 | 8 | 100% census | 8 | 0 | 0 | 0 | 0.00% | 0.00%–32.44% | **PASS (100% census, exact 0.00%)** |
| 2C | `retain` | 5 | 5 | 100% census | 5 | 0 | 0 | 0 | 0.00% | 0.00%–43.45% | **PASS (100% census, exact 0.00%)** |
| 2C | `new_row` | 25 | 25 | 100% census | 22 | 3 | 0 | 0 | 12.00% | 4.17%–29.96% | **FAIL** |

## Package 2A Audit (`A-source-recovery`)

### Cyprian Crosswalk (`ANF 65 = CSEL 1`) and Full 82-Letter Verification

All **82/82** `cyprian_carthage` rows in `recovered.jsonl` were verified programmatically against live Open Greek and Latin GitHub XML (`stoa0104a.stoa012.opp-lat1.xml` for CSEL 3.2 Epp. 1–81 and `stoa0104a.stoa001.opp-lat1.xml` for CSEL 3.1 *Ad Donatum*) and CCEL ANF V / New Advent (`050601.htm`–`050682.htm`). The 82-entry ANF-to-Hartel bijection is **100% accurate (82/82 exact open+mid+close live matches, 82 unique CSEL units, English/Latin length ratios 1.14–1.46)**. Specifically, **ANF 65 (`L4191`, `cyprian.ep.65`) = Hartel CSEL 3.2 Ep. 1** (*Cyprianus presbyteris et diaconibus et plebi Furnis consistentibus s.*, on Geminius Victor naming the presbyter Geminius Faustinus as guardian), verified live against both New Advent `050665.htm` and CSEL 3.2 Ep. 1. Minor upstream OCR typos in OGL CSEL 3.2 XML (`CVPBIANVS`, `PBESBVTERIS`, leading `s ` on `L4199`) are faithful to the OGL XML witness.

### Public-Domain & Open-Licence Verification (2A)

Every `pd_english` source in 2A is verified US public domain (1844–1908 translations: ANF V 1886, NPNF I.9 1889, NPNF II.3 1892, NPNF II.4 1892, NPNF II.13 1898, Oxford Ambrose 1881 with explicit PD notice verified live on `tertullian.org/fathers/ambrose_letters_00_intro.htm`, Giles Bede 1845, Sellar Bede 1907, Browne Alcuin 1908, Oxford Moralia 1844). Original-language digital editions accurately declare their upstream reuse terms: OGL CSEL and Latin Wikisource (CC BY-SA 4.0 over PD 19th-c. Migne/CSEL prints), Aegean Digital Patrology 2006 (free use with source attribution verified directly in the PDF footer: *Επιτρέπεται η ελεύθερη χρήση του υλικού με αναφορά στην πηγή προέλευσής του*), and Ivo of Chartres (Brett et al., no copyright claimed).

### Systematic Error Patterns in 2A (with All Affected IDs)

1. **2A-P1 — Secondary Treatises / Appendices Concatenated in CCEL `pd_english` (2 affected IDs: `L4588` [in sample `2A#646`], `L7194` [outside sample]):**
   - `2A#646` (`L4588`, `theodoret.ep.151`, verdict **`wrong`**): `pd_english` (34,810 chars, live-checked on CCEL `npnf203.iv.x.clii.html`) appends **10,472 chars (30%)** of a distinct treatise, *Proof that after the Incarnation our Lord Jesus Christ, was one Son* (PG 83 cols. 1433–1440 / CPG 6222), starting at char 24,338 immediately after Letter 151 ends (`...Blessed be God which not turned away my prayer nor His mercy from me.`). Absent from `original_text` (22,450 chars, ending at PG 83.1433 *Amen*).
   - `2A#141` (`L7194`, `athanasius.ep.56`, out-of-sample full-corpus hit): `pd_english` (10,618 chars) appends **5,109 chars (48%)** of `Appendix to Letter LVI: Petition made at Antioch to Jovian the Emperor on the part of Lucius and Bernicianus, and certain other Arians against Athanasius` (plus ~400 chars of Jovian's incoming letter), absent from `original_text` (5,122 chars).
2. **2A-P2 — Incomplete Migne PL Extracts Where Complete Public-Domain MGH Editions Exist (3 affected IDs: `L7686` [in census `2A#3`], `L9207` [in census `2A#331`], `L7687` [outside sample `2A#4`]):**
   - `2A#3` (`L7686`, `alcuin.ep.3`, verdict **`wrong`**): supplies only the 678-char 2-sentence extract from PL 100 Ep. XIII (~11% of the letter), although the complete ~6,000-char Latin letter to King Ethelred on Lindisfarne survives in public-domain MGH Epp. 4 no. 16 (Dümmler 1895, pp. 42–44).
   - `2A#331` (`L9207`, `epistulae_austrasicae.seq.8`, verdict **`wrong`**): supplies only the 1,712-char PL 68 col. 405–408 *Excerpta* ending `...quod aeternitas probat, etc.`, although the complete letter of Aurelian of Arles to Theudebert I survives in public-domain MGH Epp. 3, *Epistulae Austrasicae* 10 (Gundlach 1892, pp. 124–126).
   - `2A#4` (`L7687`, `alcuin.ep.4`, out-of-sample full-corpus hit): claims `extent: 'edition text'` (complete), yet `original_text` (PL 100 Ep. 9 on Wikisource) silently omits the entire final paragraph of Dümmler MGH Epp. 4 no. 20 (Alcuin's appeal to Charlemagne to ransom captive Lindisfarne youths, which *is* translated in `pd_english` from Browne 1908) and terminates with a stray closing bracket `proficientes.]`.
3. **2A-P3 — Unverifiable Generic-Slot Match + Severe Wikisource OCR Corruption (1 affected ID: `L9214` [in census `2A#338`]):**
   - `2A#338` (`L9214`, `epistulae_austrasicae.seq.15`, verdict **`wrong`**): DB row holds only the generic placeholder `Brunhild -> Emperor Maurice: 'Queen Brunhild to the emperor'`. Gundlach's *Epistulae Austrasicae* contains 3 distinct letters from Brunhild to Maurice (Epp. 26, 29, 30), violating 2A's own generic-slot exclusion rule. Worse, the copied Wikisource text of Ep. 26 contains gross OCR corruption (`Serenissimi principatus vestri dementia` for `clementia`, `ac deliciter remeantibus` for `feliciter`, missing terminal period). (Note: `L9204` `seq.5` = Ep. 20 is the right letter—Theudebert's territorial claims—but carries similar Wikisource OCR typos `dementia`/`devotions`/`conservetisg` and should be proofread against MGH Epp. 3 p. 133; `L7702` Desiderius I.8 drops `-is` on final word `largitat.`.)
4. **2A-P4 — Duplicate Recovery Across Multiple DB Rows (3 intra/cross-collection pairs + 4 existing-DB overlaps):**
   - `L7719` (`hilary.ep.4`) and `L7721` (`hilary.ep.6`): both receive the identical 9,411-char PL 58 Ep. 1 (Roman Synod of 19 Nov 465 = Thiel Ep. 15), which **already exists in `roman_letters.db` as `L9305`** (`pope_hilary.thiel.15`, repaired by 2C); `L7719` omits `related_letter_ids`. Hold both back and consolidate with `L9305`.
   - `L9413` (`langobard.ep.1`) and `L9419` (`langobard.ep.7`): both receive Gregory PL 77 XIV.12 to Queen Theodelinda (already in `gregory_great` as `L736`); hold back `L9419` (and note `L9414` = Gregory IX.42 already in `gregory_great` as English-only `L615`, `L9249` = Gregory IX.122 already in `gregory_great` as English-only `L649`).
   - `L9160` (`braulio_zaragoza.seq.5`) and `L9469` (`wisi.ep.19`): both receive PL 80 Ep. 7 (Isidore to Braulio, 248 chars); cross-collection duplicate—hold back `L9469` or link as parallel witness.
5. **2A-P5 — Unstripped Migne PL / PG Column Numbers Despite Stripping Claims (22 affected IDs; regex-fixable before apply):**
   - **12 Latin Wikisource rows** with bare mid-sentence PL column numbers despite `licence` stating `'Column numbers stripped'`: `L7579`, `L7597`, `L7618`, `L7629`, `L7635`, `L7640`, `L7709`, `L7710`, `L9249`, `L9413`, `L9414`, `L9419`.
   - **10 Aegean Greek PDF rows** with leaked `vol.col` numbers (including mid-word split `πά 83.1433 λιν` on `L4588`): `L4588`, `L7187`, `L7191`, `L7194`, `L7198`, `L7199`, `L7200`, `L7201`, `L7206`, `L7742`.
   - *(Note on `L7678` `salvian.ep.9`: CSEL 8 Ep. 9 to Salonius IS the real letter explaining Salvian's 'Timothy' pseudonym for *Ad Ecclesiam*; the DB's `recipient='Timothy'` is a pre-existing DB metadata error for Phase 2D.)*

## Package 2B Audit (`B-realignment`)

Package 2B passes every gate (`0/125` wrong+regression, Wilson 95% CI 0.00%–2.98%, 0 regressions). Full-corpus SHA-256 verification confirmed **0/321** `old_sha256` mismatches, **0/119** `move_from_sha256` mismatches, and **0** donor reuses.

- **`whole_field_move` (40/40 correct, Wilson upper bound 8.76% -> PASS):** All 28 sampled Cicero *Ad Atticum* moves (and full-corpus scan of all 83) align opening-to-closing with Perseus Latin and Winstedt Gutenberg volumes; all 12 sampled Isidore moves (and full-corpus scan of all 36) pull the matching PG 78 Greek/modern witness from `isidore_pelusium.pg78.seq.*` donors.
- **`needs_retranslation` (40/40 correct, Wilson upper bound 8.76% -> PASS):** Every sampled row (and all 75 corpus-wide, verified via Jaccard word-overlap scan yielding 0 rows > 0.30 between stored `modern_english` and `english_text`) genuinely held a wrong letter, hallucinated prose, or an empty archived field. Zero regressions.
- **`replacement_text` (44/45 correct, 1 `unclear`, 0 wrong/regression, Wilson upper bound 7.87% -> PASS):** Every sampled replacement puts the right complete letter on the right record (including Augustine 250 `L158`, where DB English was longer solely because NPNF appended Ep. 250A in brackets).

### Systematic Patterns, Rights & Merge Caveats in 2B

1. **2B-P1 — Unverified Publication Rights on Pearse 2025 Translation (1 affected patch: `2B#174` / `L8578`, in sample, verdict `unclear`):** `2B#174` (`isidore_pelusium.ep.371`, `english_text`) philologically repairs a truncated DB snippet from Roger Pearse's 2025 blog post, but 2B itself flags `publication_rights: 'Pearse 2025; separate PD dedication unverified. Research proposal only pending rights review.'` Hold back `2B#174` pending rights clearance.
2. **2B-P2 — Pre-existing Pearse Blog Isidore Translations Cleaned in Place (10 patches: `2B#85`/`L6946`, `2B#110`/`L6958`, `2B#115`/`L6960`, `2B#118`/`L6961`, `2B#121`/`L6962`, `2B#126`/`L6964`, `2B#137`/`L6974`, `2B#140`/`L6975`, `2B#158`/`L6984`, `2B#171`/`L6990`):** These 10 `english_text` patches trim concatenation/chopped-heading boundaries on Roger Pearse 2009–2020 blog translations *already stored* in `roman_letters.db` (unlike `tertullian.org`, individual WordPress blog posts do not always repeat a per-post PD dedication; inline footnote markers `[5]`, `[20]`, `[21]` are retained).
3. **2B-P3 — Sophia Scriptura CC0 AI `modern_english` Renderings Marked Medium Confidence (23 patches: `2B#46`, `2B#49`, `2B#52`, `2B#70`, `2B#82`, `2B#84`, `2B#87`, `2B#89`, `2B#91`, `2B#93`, `2B#95`, `2B#97`, `2B#99`, `2B#105`, `2B#112`, `2B#144`, `2B#147`, `2B#149`, `2B#151`, `2B#153`, `2B#155`, `2B#157`, `2B#178`):** Live verification on `sophiascriptura.com` confirmed its explicit **CC0 1.0 Public Domain** waiver. All sampled AI renderings accurately match the Greek/Latin texts; 2B marks them `confidence: medium` pending editorial review.
4. **CROSS-1 — 13-Letter Overlap Between 2A and 2B (`L4199–L4201` Cyprian 73–75; `L4239–L4248` Theodoret 31–40):** Both packages agree on the exact ancient letter and underlying edition, differing only in prepended headings/numbers (and 2B also patches `modern_english`). Apply one consistent header rule.
5. **CROSS-2 — 18 Exact `(letter_id, field)` Collisions Between 2B and 2C (16 Isidore `latin_text` + 2 Cicero Atticus `latin_text` `L11976`, `L12143`):** Both packages supply the same ancient letter. **Prefer 2C over 2B** on the 6 Isidore moves (`2B#113/L6959`, `2B#116/L6960`, `2B#124/L6963`, `2B#129/L6970`, `2B#138/L6974`, `2B#163/L6986`) because 2B moves noisy PG 78 OCR donors with line-break hyphens/footnote numbers while 2C supplies cleaner Paterika Greek. Prefer 2C on `L11976` and `L12143` for uniform Perseus Cicero headings.

## Package 2C Audit (`C-text-repair`)

All **402/402** `old_value_sha256` digests match the read-only DB (`0` mismatches). **`patches.jsonl` passes all 8/8 patch types** (`0/175` errors, Wilson 95% CI 0.00%–2.15%, 0 regressions), including `replace:latin_text` (`0/60`, Wilson upper bound 6.02%, verified live against OGL CSEL 21/29/35, Perseus, PL 77, MGH AA 6.1/6.2, Thiel, and PG 78) and 100% censuses of `replace:english_text` (1/1 Fronto), `duplicate_reference` (32/32), `review_spurious_record` (28/28 empty Symmachus X.50–77), `reclassify_apparatus` (22/22 genuine Latin/Greek apparatus/catena/scholium rows), `retain_edition_witness` (19/19), `reclassify_appendix` (8/8 Ruricius CSEL 21 appendix letters falsely tagged `book=3`), and `retain` (5/5 false-positive concatenation flags).

### Full 25/25 Census of `new_rows.jsonl`

Every proposed entry was checked against all **12,317** rows of `roman_letters.db` by 14-character-gram overlap (yielding **0/25** existing original-language duplicates across the entire database) AND by English/Latin recipient stems and MGH-vs-PL concordance across all **824** `gregory_great` rows (including all English-only NPNF rows and all MGH-numbered rows).

| Item | Edition Reference | Source ID(s) | Chars | Real Letter? | Absent from DB? | Verdict | Notes |
|---|---|---|---:|---|---|---|---|
| `2C_NEW#1` | Günther, CSEL 35, 83 | `[6010]` | 135287 | YES | YES | **correct** | Vigilius First Constitutum (live CSEL 35 OK; clean 112 `\'` escapes) |
| `2C_NEW#2` | Hartel, CSEL 29, a2 | `[3448]` | 11370 | YES | YES | **correct** | Authentic 5th-c. letter *Ad Marcellam* (modern attribution: Pelagius, not Paulinus) |
| `2C_NEW#3` | Sidonius, Epistulae II.14 | `[4642]` | 911 | YES | YES | **correct** | Sidonius II.14 to Maurusius (L4642=II.13, L4643=III.1) |
| `2C_NEW#4` | Peiper, MGH AA 6.2, Epistula 94 | `[3542, 9408]` | 3781 | YES | YES | **correct** | Authentic Peiper MGH AA 6.2 letter (Sigismund / Heraclius) |
| `2C_NEW#5` | Peiper, MGH AA 6.2, Epistula 96 | `[3543, 9409]` | 877 | YES | YES | **correct** | Authentic Peiper MGH AA 6.2 letter (Sigismund / Heraclius) |
| `2C_NEW#6` | PL 77, Register I.32 | `[9731]` | 854 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#7` | PL 77, Register III.21 | `[9772]` | 890 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#8` | PL 77, Register III.34 | `[392, 9776]` | 544 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#9` | PL 77, Register III.54 | `[9783]` | 952 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#10` | PL 77, Register IV.28 | `[9794]` | 350 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#11` | PL 77, Register VI.39 | `[523]` | 494 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#12` | PL 77, Register VII.10 | `[10282]` | 1518 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#13` | PL 77, Register IX.37 | `[613]` | 1730 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#14` | PL 77, Register XI.72 | `[9904]` | 1176 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#15` | PL 77, Register XI.73 | `[9904]` | 780 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#16` | PL 77, Register XI.74 | `[9904]` | 3157 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#17` | PL 77, Register XII.21 | `[10301]` | 1164 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#18` | PL 77, Register XIV.1 | `[9664]` | 1226 | YES | YES | **correct** | Authentic Gregory Register letter; verified absent under PL, MGH, and NPNF English |
| `2C_NEW#19` | PL 20, XLIII, to Severianus | `[6403]` | 1771 | NO | YES | **wrong** | **FAIL:** 17th-c. Latin trans. (Ecchellensis) of dubious Arabic fragment |
| `2C_NEW#20` | PL 20, appendix I, to Arcadius | `[6403]` | 2681 | NO | YES | **wrong** | **FAIL:** 7th-c. Byzantine forgery (Pseudo-Innocent to Arcadius, *Vita Chrysostomi*) + OCR `_` |
| `2C_NEW#21` | PL 20, appendix II, reply to Innocent | `[6403]` | 707 | NO | YES | **wrong** | **FAIL:** 7th-c. Byzantine forgery (Pseudo-Arcadius reply) + OCR `κολάζουσιν_ ἀλλ`` |
| `2C_NEW#22` | Mommsen, MGH AA XII, Additamentum II, Palmary synod dossier 1 | `[9327]` | 2465 | YES | YES | **correct** | Authentic 501–502 Palmary Synod royal/episcopal letter (Mommsen MGH AA XII) |
| `2C_NEW#23` | Mommsen, MGH AA XII, Additamentum II, Palmary synod dossier 2 | `[9327]` | 4260 | YES | YES | **correct** | Authentic 501–502 Palmary Synod royal/episcopal letter (Mommsen MGH AA XII) |
| `2C_NEW#24` | Mommsen, MGH AA XII, Additamentum II, Palmary synod dossier 3 | `[9327]` | 3007 | YES | YES | **correct** | Authentic 501–502 Palmary Synod royal/episcopal letter (Mommsen MGH AA XII) |
| `2C_NEW#25` | Mommsen, MGH AA XII, Additamentum II, Palmary synod dossier 4 | `[9327]` | 1967 | YES | YES | **correct** | Authentic 501–502 Palmary Synod royal/episcopal letter (Mommsen MGH AA XII) |

### Systematic Error Patterns in 2C (with All Affected IDs)

1. **2C-P1 — Leaked Mid-Sentence Maurist Editorial Footnotes and Bare PL Column Numbers in `replace:latin_text` (7 out-of-sample patches detected by full-corpus scan):**
   - **3 Maurist editorial footnotes injected mid-sentence:** `2C#257` (`L9760`, `gregory_great.2.79`: `...cognovi quia EPIST. XXXII ( Al. 30, indict. 7).—In plur. Mss. desideratur. In collect. Pauli Diac., est 51. monasterium...`), `2C#306` (`L10333`, `gregory_great.14.15`: `...Hic EPIST. XVI.—Epistolam hanc hactenus non excusam reperimus in Corbeiensi, Pratel., Gemet. ac Sagiensi, qui Codices vix una in voce discrepant. autem...`), and `2C#48` (`L470`, `gregory_great.5005`: `[...legitur tamen affectus in omnibus Mss. nostris ]`).
   - **4 bare PL column numbers mid-sentence:** `2C#3`/`L296` (488), `2C#4`/`L299` (491,492), `2C#5`/`L303` (498), `2C#79`/`L1151` (1012).
2. **2C-P2 — Pre-existing Duplicate Gregory Rows Patched with Identical `new_value` (2 pairs = 4 patches):** `2C#262` (`L9784`, `gregory_great.3.104`) and `2C#311` (`L10662`, `gregory_great.2.57`) both hold PL III.57 (which also exists as English-only `L405`); `2C#272` (`L9812`, `gregory_great.4.104`) and `2C#295` (`L10269`, `gregory_great.5.104`) both hold PL V.57. Documented by 2C in `compared_records`; deduplicate/consolidate during application.
3. **2C-P3 — Spurious / Modern-Translated Innocent I Entries Proposed in `new_rows.jsonl` (3 census failures: `2C_NEW#19`, `2C_NEW#20`, `2C_NEW#21`):** Exclude all three from `new_rows.jsonl`.
4. **2C-P4 — Minor Upstream OGL CSEL 35 XML Literal `\'` Escapes & Perseus Heading Typos (non-blocking cleanup):** literal `\'` in `2C#173` (`L6010`, 4x), `2C#174` (`L6127`, 7x), `2C#175` (`L6169`, 5x), and `2C_NEW#1` (112x); unclosed `<senam...` in `2C#250` (`L9726`); Perseus OCR headings `ih. K. SexA` in `2C#345` (`L12144`) and `v Nou. Mai.` in `2C#346` (`L12169`); `intulis` for `infulis` in `2C#333` (`L10707`).

## Precise Safe-to-Apply and Exclusion Lists

### Package 2A (`A-source-recovery/recovered.jsonl`)

- **Safe to apply immediately:** **348 of 358** recovered rows + **1** editorial entry (`L7736`, `chrysostom.olympias.1`).
- **Hard exclusions (6 defective rows — do NOT apply until fixed):** `L4588`, `L7194`, `L7686`, `L7687`, `L9207`, `L9214` (`L4588`, `L7194` concatenated CCEL treatise/appendix; `L7686`, `L7687`, `L9207` incomplete PL extracts/omitted paragraph where complete PD MGH exists; `L9214` generic placeholder + corrupt OCR).
- **Duplicate holdbacks (4 rows — consolidate with existing/twin rows instead of duplicating):** `L7719`, `L7721`, `L9419`, `L9469` (`L7719` & `L7721` duplicate each other and existing `L9305`; `L9419` duplicates `L9413` and `L736`; `L9469` duplicates `L9160`). *(Also note cross-collection overlaps `L9413`=`L736`, `L9414`=`L615`, `L9249`=`L649` in `gregory_great`.)*
- **Pre-apply regex cleanup (19 remaining rows — strip leaked PL/PG column numbers):** `L7187`, `L7191`, `L7198`, `L7199`, `L7200`, `L7201`, `L7206`, `L7579`, `L7597`, `L7618`, `L7629`, `L7635`, `L7640`, `L7709`, `L7710`, `L7742`, `L9249`, `L9413`, `L9414`.
- **Cross-package coordination with 2B (13 IDs):** `L4199`, `L4200`, `L4201`, `L4239`, `L4240`, `L4241`, `L4242`, `L4243`, `L4244`, `L4245`, `L4246`, `L4247`, `L4248` — choose one heading convention.

### Package 2B (`B-realignment/patches.jsonl`)

- **Safe to apply immediately:** **320 of 321** patches (or **297 of 321** if holding the 23 medium-confidence CC0 AI `modern_english` patches for human proofreading).
- **Hard exclusion (1 patch — unverified rights):** **`2B#174`** (`L8578`, `isidore_pelusium.ep.371`, `english_text`, Pearse 2025 translation with unverified PD status).
- **Optional human-review holdback (23 patches — CC0 AI `modern_english`):** `2B#46`, `2B#49`, `2B#52`, `2B#70`, `2B#82`, `2B#84`, `2B#87`, `2B#89`, `2B#91`, `2B#93`, `2B#95`, `2B#97`, `2B#99`, `2B#105`, `2B#112`, `2B#144`, `2B#147`, `2B#149`, `2B#151`, `2B#153`, `2B#155`, `2B#157`, `2B#178`.
- **Merge rule with 2C (18 collisions):** skip 2B on the 6 Isidore PG 78 OCR move collisions (`2B#113`, `2B#116`, `2B#124`, `2B#129`, `2B#138`, `2B#163`) and on `2B#184`/`L11976` & `2B#276`/`L12143` in favor of 2C's cleaner texts; apply one consistent Greek heading rule on the other 10 Isidore `latin_text` overlaps (`L6946, L6947, L6949, L6950, L6952, L6953, L6956, L6957, L6958, L6976`). *(Always read all 119 whole-field moves from the pre-patch DB snapshot before writing any replacements.)*

### Package 2C (`C-text-repair/patches.jsonl` + `new_rows.jsonl`)

- **`patches.jsonl` — Safe to apply immediately:** **395 of 402** patches.
- **`patches.jsonl` — Hold & strip leaked PL footnotes / column numbers before apply (7 patches):** `2C#3`, `2C#4`, `2C#5`, `2C#48`, `2C#79`, `2C#257`, `2C#306` (`L296`, `L299`, `L303`, `L470`, `L1151`, `L9760`, `L10333`). *(Also deduplicate pre-existing Gregory pairs `L9784`/`L10662` [with `L405`] and `L9812`/`L10269`, and optionally unescape `\'` on `L6010, L6127, L6169`.)*
- **`new_rows.jsonl` — Safe to insert:** **22 of 25** entries (`2C_NEW#1`–`2C_NEW#18` and `2C_NEW#22`–`2C_NEW#25`; clean 112 `\'` escapes on `2C_NEW#1` and attribute `2C_NEW#2` to Pelagius / Pseudo-Paulinus).
- **`new_rows.jsonl` — Hard exclusions (3 entries):** `2C_NEW#19`, `2C_NEW#20`, `2C_NEW#21` (Innocent I 17th-c. Arabic translation + two 7th-c. Byzantine forgeries).

## Artifacts and Scripts Produced

- Report: [AUDIT.md](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/AUDIT.md)
- Item-level verdicts (`458` JSONL records): [verdicts.jsonl](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/verdicts.jsonl)
- Fixed-seed sampler (`seed = 20261207`): [draw_sample.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/draw_sample.py) and [sample_manifest.json](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/sample_manifest.json)
- Verdict emitters: [emit_2A_verdicts.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/emit_2A_verdicts.py), [emit_2B_verdicts.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/emit_2B_verdicts.py), [emit_2C_verdicts.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/emit_2C_verdicts.py)
- Statistics & full-corpus verifier: [compute_stats.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/compute_stats.py) -> [audit_summary.json](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/audit_summary.json)
- Report renderer: [render_audit_md.py](/Users/craigvandergalien/discovery/directions/017-roman-letters-quality-audit/phase2/audit_neon_ABC/work/render_audit_md.py)
