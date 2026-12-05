# Libanius and Isidore edition migration

The local database contains every numbered letter in Förster volume X as a separate Greek and English text. The corrected Libanius citation uses an edition-qualified URL such as `/letters/libanius/f14/`. Old numeric links continue to identify the content a reader originally saw. The Capo supplement uses `/letters/isidore_pelusium/capo1339/` through `capo1341/`.

| Records or texts | Before | After |
|---|---:|---:|
| Whole corpus | 11,791 | 11,813 |
| Libanius records | 1,023 | 1,042 |
| Distinct numbered Förster letters represented | 1,018 | 1,040 |
| Libanius records with Greek | 1,007 | 1,040 |
| Libanius records with modern or published English | 1,023 | 1,042 |
| Isidore records | 1,753 | 1,756 |
| Isidore records with Greek | 1,742 | 1,745 |

## How the records changed

- **814 volume X singleton rows** retain their database IDs and original Greek. Both English fields were checked against that Greek. Separate edition headings were removed from the English body. Existing teasers that could not be found in either English version were replaced with a short opening sentence or omitted. For example, F14 opens with Dionysius keeping his oath and is addressed to Priscianus. The former page called its recipient Aristaenetus and opened its title with a question about being remembered.
- **Seven composite rows** split into fifteen letters. The first constituent retains the composite row's ID. The seven former local numbers and their Förster destinations are 1 → 1, 2 · 4 → 5, 6 · 13 → 15, 16, 17 · 410 → 414, 415 · 639 → 644, 645 · 678 → 684, 685 · 700 → 707, 708.
- **Ten dropped volume X letters** have new rows and complete translations. They are F37, F228, F376, F530, F591, F596, F607, F627, F676 and F720. The twenty-five split and restored bodies come from the numbered First1KGreek TEI. The transcription omits marginal numbers and apparatus, joins words divided at printed line ends and uses the edition concordance for the Greek address. Attribution belongs to the University of Leipzig's Open Greek and Latin / First1KGreek project. The TEI input SHA-256 is `4ad3886e2dbbb5ecbc005904581e485d063bcef7e7fbd71c7596a54cfbcda6b5`. [Pinned TEI edition](https://github.com/OpenGreekAndLatin/First1KGreek/blob/ed91552c52530c8f5a3ddf2dd767e899372a804c/data/tlg2200/tlg001/tlg2200.tlg001.1st1K-grc1.xml) · [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/)
- **Fourteen Duncombe witnesses** now have their correct Förster identities. Eleven merge into existing volume X Greek records. The other three retain their IDs, gain numbered Greek and new modern English, and preserve Duncombe's published translation in a separate tab. His editorial notes are available at the linked edition. Wolf 602a is F689. Duncombe's printed 622 is Wolf 722 / F811, and 1392 is Wolf 1394 / F1318. F1236 addresses Ulpianus. The heading of F1318 names Julian, and its editorial date of 364 precludes the emperor who died in 363. The two Latin-transmitted Zambicari items retain their own Book II citations. The unsupported year 315 was removed from II.14. [Duncombe's sixteen published texts](https://www.tertullian.org/fathers/libanius_02_16_letters_to_julian.htm) · [Superseded English witnesses with their Förster identities](data/source_maps/libanius_fix/superseded_witnesses.jsonl)
- **186 existing volume XI letters** retain all their IDs, reference IDs and texts. Only F1035 needed a route override. In the actual database, 185 of these reference IDs start with `libanius.ep.`, and F1035 uses `libanius.foerster11.ep.1035`.
- **Twelve volume XI additions** preserve the project's supplied Greek and English. Each has a named addressee, Förster's editorial year, printed page and scan, Wolf reference and the supplied textual notes. F1117 is addressed to Teutomeres, F1127 and F1206 to Ulpianus, F1200 to Domitianus, F1201 to Euethius, and F1314, F1321, F1428, F1450, F1462, F1467 and F1474 to Salutius. Published English priority remains open. The new translations are excluded from the site's first-English filter and counts. [Transcriptions, translations and sources](data/source_maps/libanius_fix/volume_xi.jsonl)
- **Three Isidore additions** use Capo 1339–1341, equivalent to Évieux 1340–1342 and Lake S 1341–1343. Each goes to Eutonius, Oursenouphios and Alphius. A text-valued edition identifier preserves the unrelated PG 78 sequence. Manuscript variants are recorded beside the English so the body can be read continuously. The base edition is N. Capo, *Studi italiani di filologia classica* 9 (1901), pp. 464–465. [Capo p. 464](https://archive.org/details/studiitalianidif09fireuoft/page/n474/mode/1up) · [Capo p. 465](https://archive.org/details/studiitalianidif09fireuoft/page/n475/mode/1up)

## URLs, people and dates

The [old-to-new URL map](data/source_maps/libanius_fix/old-urls.json) contains 839 legacy paths. Both keys and values are relative to `/letters/libanius/`. After Pagefind indexes the canonical pages, the static exporter writes 832 redirect pages and seven pages offering all the constituents of a former composite. A single-destination redirect preserves query parameters and fragments in JavaScript, with a meta-refresh and a plain link as fallbacks. These static files work under Apache on both domains. The HTTP response for a redirect page is 200.

The historical numeric `/1035/` and the published `/libanius.ep.1035/` lead to F493, the letter mentioning Ablabius. The published `/libanius.foerster11.ep.1035/` leads to F1035, addressed to Bonus. The seven composite landing pages let readers follow any constituent. The remaining 185 existing volume XI numeric paths retain their original destinations.

The edition addressee is stored separately from the person ID. A Greek heading can identify a name without establishing which person of that name is in the network. The [recipient review](data/source_maps/libanius_fix/recipient_review.csv) records 140 old links that warranted reassignment or removal, including conflated addressees, people of another century and institutional recipients. Libanius rows with no person ID increased from 31 to 171. Their edition names remain visible where the heading survives. Dates use the supplied edition's year or bounds, and disjoint proposed dates remain recorded in the [edition concordance](data/source_maps/libanius_fix/edition.csv). A point year is omitted when several years are possible.

The five existing Libanius person mentions survive, including four reassigned from merged witnesses. There were no Libanius place mentions. Collection counts, letter browse and search, sender profiles, correspondence, network edges, map and timeline data, regional aggregates and the sitemap were checked or regenerated. Corrections to recipient identity and uncertain dates change which letters qualify for dated map views. The source database already contained 75 foreign-key violations outside this migration. The integration test compares their exact identities before and after.

## Verification and open readings

The production build exited successfully after generating 16,506 static pages. Pagefind indexed 10,451 pages and 411,108 words. All 1,045 Libanius and Capo pages include a Pagefind body and reproduce their stored English and available Greek in full. The 839 historical paths were checked against their map, and four single-destination redirects were executed with both a query and a fragment. All 1,042 Libanius entries occur at the correct URLs in the browse index and sitemap. The Salutius and Ulpianus correspondence pages exist in the export.

The 13 Libanius spot-checks covered F1, F2, F14, F16, F37, F228, F493, F689, F811, F1035, F1236, F1314 and F1467. All three Capo titles, originals and translations were checked separately. F14 pairs Dionysius with his oath, F228 pairs Heracleides with Memphis and Heracles, F689 names Ulpianus and Palladius, and F811 concerns Alexander's appointment. F1314 asks for help for Evagrius and F1467 thanks the prefect for lifting the penalty.

The full scholarly validator checked 11,699 translations and reported **0 errors and 5,098 warnings**. The two Step 5 SQL counts were both zero. The additional checks found zero English texts under 50 characters and zero English texts longer than 200 characters occurring more than twice. SQLite integrity returned `ok`. Compared with the 4,983 baseline warnings, the only category that increased was the check for a sender or recipient name in the translation body, up by 115. Edition headings were moved out of the English body. All 646 validator warnings attached to edition-qualified rows are listed individually. Ten road-heatmap entries lacked a usable graph route in both the baseline and rebuilt generator runs. [Affected validator warnings](data/source_maps/libanius_fix/validation_warnings.csv)

A separate Greek reading pass compared each of the 43 new or supplied English texts to its source. Three readings were revised and checked again. F1 renders the disputed noun as Clearchus's purpose, F16 leaves the possessor of the return unstated, and F530 makes the brother the person through whom Demophilus meant to honor Libanius. The reader recorded a concrete Greek–English correspondence for every text. The 25 split/restored Greek bodies were also compared in full with the numbered TEI divisions. Capo's editorial Greek forms were retained in the notes after the validator detected them inside two English bodies. [New translation readings and corrections](data/source_maps/libanius_fix/new_translation_review.csv)

The separate reading check of **828 pre-migration singleton rows** covers all 814 renumbered volume X Greek records and all 14 numbered Duncombe records. Each record has a concrete matching passage. The reviewer flagged possible wording, interpretation or textual problems in **335 old rows covering 331 distinct Förster letters**. The other 493 old rows received no reading flag. For example, the older modern English of F3 makes Olympius the ally, where the reviewer reads Clearchus as the ally to whom Olympius turns. The recorded findings are candidates for editorial review. They do not establish that all the inherited translations are accurate. Each finding identifies the English field, the former ID, the new ID and the corrected citation. Published Duncombe readings remain available as printed. [All 828 Greek–English comparisons and their flags](data/source_maps/libanius_fix/legacy_translation_review.csv)

The build also reported the existing Next.js multiple-lockfile warning and a Node module-registration deprecation warning. The completed work and its static export are local to the repair worktree.

## Reproduction and release

The baseline is commit `25cc258f8565dbed3db5c1faf359346e038ae103`, database SHA-256 `c208ea10948f0708dd7f52804831f7c480fc82cfeb789ffa59232b371063219f`. The committed migrated database SHA-256 is `053f73bc8f6cc5bd64a469b37cd4bf3ab10266afd57bc16268e8f422a9e425e9`. The migration checks all 1,023 audited IDs, old numbers, reference IDs and fingerprints of the Greek and English fields before writing. It updates the database in one transaction with foreign-key enforcement. The default database is the database in this checkout. The dry run uses an in-memory SQLite backup. The test independently retrieves the baseline from Git and validates all 814 retained Greek/English pairs, all 186 existing volume XI records, rollback on drift, idempotence, mentions and routing.

Run these commands from the repository root.

```sh
python3 scripts/test_fix_libanius_foerster_numbering.py
python3 scripts/fix_libanius_foerster_numbering.py --dry-run
python3 scripts/fix_libanius_foerster_numbering.py
python3 scripts/scholarly_validate.py
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english IS NULL AND latin_text IS NOT NULL AND length(latin_text) > 100"
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
(cd site && NODE_OPTIONS='--max-old-space-size=8192' npm run build)
python3 scripts/verify_libanius_export.py
```

After reviewing the data and static export, the release orchestrator can run the project's two documented deploy commands from the repository root.

```sh
rsync -avz --delete site/out/ cvg-primary:/var/www/lateromanletters.org/public_html/
rsync -avz --delete site/out/ cvg-primary:/var/www/scholarly.romanletters.org/public_html/
```
