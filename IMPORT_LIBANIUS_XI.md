# Libanius, Förster XI

The local database now contains Greek and English for every numbered letter from F1 through F1544. The import added 504 letters from Förster XI to the database at `c29481c76c4d5732114af9a07b689000bf9bce2d`. Each new letter has its own citation, such as `/letters/libanius/f901/`.

| Database measure | Before | After |
|---|---:|---:|
| Letters in the corpus | 11,813 | 12,317 |
| Libanius records | 1,042 | 1,546 |
| Distinct numbered Förster letters | 1,040 | 1,544 |
| Libanius records with Greek | 1,040 | 1,544 |
| Libanius records with English | 1,042 | 1,546 |
| Zambicari Book II records | 2 | 2 |

**Skipped-existing list: none (0).** The importer checked all 504 input numbers against the collection's migrated letter numbers, including rows served at older numeric URLs. F1454 and the twelve additions from the earlier migration are present in the starting database and absent from the input. Comparing every column of the base and imported letters tables found exactly 504 additions and zero changed or removed rows. The people and mention tables are identical. The only changed collection field is the Libanius letter count.

## Texts and attribution

The import preserves the supplied Greek, English and notes. Every new page credits Eulogikon for the digitized Greek, links to the relevant Eulogikon work and the opening printed page in Förster XI (1922), and gives the printed page range and Wolf reference. English is stored as `modern_english` with the previous migration's `roman_letters_project` source. The interface labels it AI-assisted and excludes it from first-English counts. The exact input SHA-256 is `af557ee0f3948ba9a348e22b293aee921223d8fbf1331638c640a6d68db60ebd`. [Import packet](data/source_maps/libanius_xi/final_import.jsonl)

Gemini 4 Neon translated the Greek and Gemini 4 Carbon revised the English. OpenAI Codex conducted two audits. The first found substantive errors in 7 of 60 sampled letters. The second passed its threshold with 4 of 60 (6.7%) in a fresh sample and found zero whole-letter misalignments across 504 letters. The final input contains all 13 replacements from the first audit and all six from the second. The 6.7% describes the second sample before those corrections. The remaining letters have no measured post-correction error rate.

All 504 rows preserve the supplied addressee and edition date. Reviewed offices, identified people and letters discussing the same case support 49 links to 12 existing correspondents. The other 455 rows display the edition addressee with an empty person ID. F1171 links to Domninus the law teacher. F1255 addresses a governor also named Domninus. F1123 retains the bounds 363–364 with no point estimate. The notes preserve the question marks in the proposed dates of F1396, F1458 and F1544.

## Verification

- The integration test imported the base database in isolation, checked every incoming Greek and English body, preserved the original Libanius rows, rejected repeated input numbers atomically, skipped fixtures for existing F910 and F1454, and verified a second import inserted zero and skipped all 504. Both tests for the previous edition migration also passed.
- The full scholarly validator checked 12,203 translations, with **0 errors and 5,145 warnings**. All 47 additional warnings concern translations that omit the sender's and recipient's names in the body. F1525 includes a bracketed textual note quoting two Greek variants, each with an English gloss. The validator now recognizes glossed lemmas in bracketed notes. A regression test verifies that unglossed Greek and Greek in running prose still trigger the check.
- Both Step 5 SQL checks returned **0**. Further SQL checks found zero English texts under 50 characters and zero texts longer than 200 characters repeated more than twice. SQLite integrity returned `ok`. The same 75 pre-existing foreign-key violations remain.
- The letter index grew from 11,813 to 12,317 entries. The people, network, timeline, map, regional, hub, hero and road data were regenerated. The network retains 4,213 edges and updates existing correspondence counts. The map retains 4,264 located letters. The source packet supplied no routes for the new letters. Ten existing road routes again lacked a graph path.
- The full production build exited 0 after generating 17,012 static pages. Pagefind indexed 10,955 pages and 417,785 words. Next.js reported the existing multiple-lockfile workspace-root warning.
- The export verifier checked all 839 historical paths, all 1,546 canonical Libanius citations in the browse index and sitemap, and the full Greek and English of 26 pages. A separate check against the input found exact Greek and English in all 504 exported pages, with the correct numbered headings, addressees, edition links and AI attribution. Across 11 exported correspondence threads, 48 new links resolve to the right letters. The remaining linked letter belongs to a pair below the site's three-letter thread threshold.

### Ten spot-checks in the static export

Each check used the numbered heading and the full Greek and English stored in the page.

| Förster | Edition addressee | Matching detail |
|---|---|---|
| F901 | Entrechius | Nicaea and the household of Aristaenetus occur in the opening wish. |
| F1042 | Gessius | Chryses astonishes the cities with his character and his speeches. |
| F1053 | Priscio | Priscio's victories in the law courts and theaters open the letter. |
| F1111 | Brasidas | Rufinus adds honors to those already given at his lodgings. |
| F1123 | Hierius | Demetrius fits the arrow to the bowstring, then makes peace. |
| F1156 | Elpidius | Aristaenete and her daughter lead to the wish for a second Elpidius. |
| F1171 | Domninus | Apringius comes from the bar to study law. |
| F1395 | Alypius | Hierocles faces an accusation from his father as he leaves boyhood. |
| F1502 | Ecdicius | Ecdicius calls Libanius's school Athens. |
| F1544 | Optimus | Libanius reconsiders a quarrel and recalls Optimus delivering speeches. |

## Reproduction and release

The test starts from the named Git baseline. Running the importer on the committed database reports 0 inserted and all 504 skipped. From the repository root, using Node 22 for the site build:

```sh
python3 scripts/test_import_libanius_foerster11_translations.py
python3 scripts/import_libanius_foerster11_translations.py --dry-run
python3 scripts/import_libanius_foerster11_translations.py
python3 scripts/scholarly_validate.py
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english IS NULL AND latin_text IS NOT NULL AND length(latin_text) > 100"
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
(
  set -e
  cd site
  npm ci
  for data in letters-index viz-data people-data map-data regionalization-data hub-cities; do
    node "scripts/generate-${data}.js"
  done
  node scripts/generate-hero-data.js --arcs-only
  node scripts/generate-road-heatmap.js
  NODE_OPTIONS='--max-old-space-size=8192' npm run build
)
python3 scripts/verify_libanius_export.py
```

The verified local export is in `site/out/`. Release remains with the orchestrator. The two deploy commands from CLAUDE.md run from the repository root.

```sh
rsync -avz --delete site/out/ cvg-primary:/var/www/lateromanletters.org/public_html/
rsync -avz --delete site/out/ cvg-primary:/var/www/scholarly.romanletters.org/public_html/
```
