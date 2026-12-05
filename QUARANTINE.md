# Translation quarantine

Local release candidate based on `b7a4abd` (Phase 1). The review scanned 12,317 letter records, including all 11,527 live modern English bodies. It withdrew 906 modern texts, trimmed 122 translations, and corrected the published attribution on 1,035 retained modern texts. Two trimmed texts also needed attribution changes. The packet therefore changes 2,061 distinct letters. All 906 withdrawals have individual source evidence and a retranslation work order. [Retranslation queue](RETRANSLATE_QUEUE.csv)

**Release decision.** The final export retains every one of the 17,934 baseline page paths. The literal Step 5 requirement for zero untranslated rows with a substantial original is incompatible with retaining those originals during quarantine. It returns 579. Every one of those IDs appears in the new queue, and the same query outside the queue returns zero. The local release awaits orchestrator review. There was no production write.

## What readers see

A withdrawn modern body, its provenance tag and its teaser use the Phase 1 null state. Original texts, IDs and routes survive. On 561 withdrawn pages a separate earlier English witness remains available alongside an explicit modern-translation notice. On 345 pages readers see the existing translation-unavailable notice. The repair also removes 40 earlier English fields that would otherwise serve the same contaminated body, a catalogue epitome, or the wrong document. Each previous value is recoverable. The browse index, map, static HTML and search index were rebuilt. At 232 previously issued social-image URLs the corresponding collection image replaces an old letter teaser.

461 withdrawn pages previously carried an `existing_*` badge. Among surviving bodies, 825 New Advent, 114 Livius and 55 Tertullian-source attributions now distinguish the project wording from the earlier English. A further 41 Isidore bodies have unverified published attribution. Some corresponding Roger Pearse imports have different subjects altogether. Their source tag can no longer certify the modern text as human-translated.

## Findings and boundaries

| Primary reason for withdrawal | Rows |
|---|---:|
| Severe abridgement | 324 |
| Abridgement or substituted conclusion | 74 |
| Third-person narrative | 86 |
| Published editorial synopsis used in place of a letter | 34 |
| Wrong letter or invented passage | 85 |
| Invented or replaced passage | 57 |
| Edition apparatus or adjacent letter | 210 |
| Edition apparatus | 32 |
| Edition apparatus and damaged body | 4 |

* **Wrong text.** John III 10710 discusses Italian devastation and captives while the Latin addresses the powers of chorepiscopi. Basil 854, 855 and 865 replace their witnesses’ arguments. In 865 the warning against taking money for ordinations and the reference to Aceldama disappear. The correct Basil references in this database are letters 42, 43 and 53. Identification followed the row, Greek and separately stored Jackson witness. A wrong topic, displaced correspondent or substituted closing supplied evidence beyond the source tag. For additional modern misalignments, the Direction 017 phase 2 numbered-witness comparisons were checked against the exact old modern-field digest.
* **Chrysostom.** The PG 52 batch 5 tag selected 30 rows. The recurring added request for news of the recipient’s health often displaces a quite different closing. Even when the closing matches, the middle can lose a named carrier or a whole episode. 14941 loses the safe journey to Cucusus. 14945 adds a request for health news after Antiochus’s recommendation. 28 were withheld. In 14939 and 14947 the substantive Greek material continues through the end, so both remain readable.
* **Severus.** The comparison witness is Brooks’s English translation from Syriac, the text actually present in this corpus. Batches 4–9 and 11–14 contain narratives including “Severus tells” and constructions where the addressee is the subject. ID 15343 in batch 15 and all four batch 16 rows show the same defect. Batch 10 is first person but substantially abridged. Batch 3 has 15 first-person abridgements, including 15187 and 15200. ID 15256 actually belongs to batch 7. A third-person opening alone also catches genuine letters with editorial headnotes, including Ambrose 1159, 1164 and 1165.
* **Short prose.** Both witness fields were searched. The high-confidence length screen compared a modern body below 35% of a substantial earlier prose text against its opening, interior or closing. The review checked shorter witnesses, both language columns, explicit continuation notices and larger ratios when a specific omitted passage was identifiable. It excluded edition front matter, manuscript lacuna counts, poems, duplicated sources and concatenated originals as independent grounds for withdrawal. A numerical ratio cannot distinguish these cases. Basil 886 loses the account of the marketplace, while 972 loses much of the argument about prohibited marriage. In Jerome the NPNF edition sometimes contains only a précis. Converting that précis into a first-person letter creates a different defect even when the modern text is longer than its witness.
* **Apparatus, footnotes and joins.** The search covered editorial labels, manuscript sigla and variants, running headers, independent numbered rubrics, named editors and copyright language. This exposed Thiel commentary inside Simplicius 6132–6133 and Pope Symmachus 9324–9325, interleaved Talbot notes in 6705 and 6717, and notes on catena readings ingested as Isidore letters. A complete date, closing formula, final subscription, or boundary with an independently identifiable appendix allowed the body to be kept. Boniface 6722 now ends with “God be with us.” Both English copies lost the Fordham footer. In 6700 the detached biographical headnote precedes the salutation to Grifo and was also removed from the teaser. Group 1–4 verdicts were checked for these categories. They also contain historical metadata and ordinary lexical criticisms outside this withdrawal pass. [Trimmed rows and boundaries](data/source_maps/translation_quarantine/stripped.csv)
* **Names and published attribution.** Apparent extra names were compared to the original and the separate English where available. Inflection, expanded Roman praenomina, spelling, bracketed glosses and transposition of adjacent letters all occur. For the provenance review, the fraction of distinct contiguous five-word sequences in the modern text also present in the earlier text identified rewrites in the implicated source families (below 70% with at least eight sequences). The retained text and source credit remain separate. A low wording match alone was never grounds to remove the body.

## Verification samples and precision

The figures below are the observed positive fraction in the recorded diagnostic comparisons. These were targeted comparisons, including known controls and examples supplied by the audit. They do not estimate the corpus-wide prevalence or the probability that an unseen translation is sound. Batch 5 and Brooks batch 3 were checked in full. Greek or Latin was used where present. For material available only in published English, the sample file identifies the earlier witness and reproduces the compared readings. [Row-level verification samples](data/source_maps/translation_quarantine/verification_samples.csv)

| Diagnostic | Positive / checked | Observed precision |
|---|---:|---:|
| wrong text / substituted passage | 12/12 | 100.0% |
| Chrysostom PG 52 batch 5 | 28/30 | 93.3% |
| Severus narrative or narrative opening | 14/20 | 70.0% |
| Brooks batch 3 | 15/15 | 100.0% |
| short prose / missing sections | 14/18 | 77.8% |
| editorial synopsis as witness | 15/15 | 100.0% |
| apparatus or alien text | 13/14 | 92.9% |
| detachable suffix | 13/13 | 100.0% |
| published wording / badge | 15/17 | 88.2% |
| absent or divergent name | 5/12 | 41.7% |

The broad read-only screen returned 990 candidate IDs. It is a discovery tool. Batch collation, the four sample groups, source-alignment research, and individual body and attribution comparisons supplied additional decisions. Among the 215 screen hits whose bodies were retained without cuts, 84 had a rejected diagnostic and 131 still need comparison with a correctly bounded edition. Some of these retained bodies received attribution corrections. They are tracked separately so an unconfirmed lead cannot be mistaken for a retranslation order. No assertion of exhaustive semantic recall follows from this scan. [Review dispositions](data/source_maps/translation_quarantine/screening_review.csv)

## Changes by collection

| Collection | Withheld | Stripped | Attribution corrected on surviving body |
|---|---:|---:|---:|
| `ambrose_milan` | 7 | 0 | 5 |
| `augustine_hippo` | 102 | 1 | 58 |
| `ausonius` | 1 | 0 | 0 |
| `avitus_vienne` | 2 | 1 | 0 |
| `basil_caesarea` | 84 | 2 | 240 |
| `benedict_i` | 1 | 0 | 0 |
| `boniface` | 3 | 2 | 0 |
| `chrysostom` | 33 | 0 | 0 |
| `cicero_atticus` | 2 | 0 | 0 |
| `cicero_familiares` | 35 | 0 | 0 |
| `claudius_terentianus` | 3 | 0 | 0 |
| `ennodius_pavia` | 2 | 2 | 0 |
| `gelasius_i` | 7 | 1 | 0 |
| `gregory_great` | 150 | 28 | 357 |
| `gregory_nazianzus` | 30 | 0 | 62 |
| `hormisdas` | 13 | 15 | 0 |
| `innocent_i` | 10 | 3 | 0 |
| `isidore_pelusium` | 53 | 2 | 41 |
| `jerome` | 80 | 2 | 49 |
| `julian_emperor` | 27 | 0 | 55 |
| `leo_great` | 19 | 0 | 54 |
| `nilus_ancyra` | 0 | 1 | 0 |
| `paulinus_nola` | 0 | 1 | 0 |
| `pelagius_i` | 14 | 4 | 0 |
| `pelagius_ii` | 10 | 0 | 0 |
| `pope_agapetus_i` | 1 | 0 | 0 |
| `pope_anastasius_ii` | 3 | 0 | 0 |
| `pope_felix_iii` | 3 | 3 | 0 |
| `pope_hilary` | 5 | 2 | 0 |
| `pope_john_ii` | 2 | 0 | 0 |
| `pope_john_iii` | 1 | 0 | 0 |
| `pope_symmachus` | 12 | 4 | 0 |
| `pope_vigilius` | 1 | 0 | 0 |
| `severus_antioch` | 102 | 0 | 0 |
| `sidonius_apollinaris` | 6 | 0 | 0 |
| `simplicius_pope` | 6 | 5 | 0 |
| `symmachus` | 31 | 42 | 0 |
| `synesius_cyrene` | 45 | 1 | 114 |
| **Total** | **906** | **122** | **1,035** |

## Build and readback

The unmigrated worktree and the release candidate were each built using Node 22 with the checked-in lockfile. Next generated 17,039 static pages. After historical redirects, the baseline and candidate each contain 17,934 directory index pages, with zero removed or added. Pagefind indexed 12,378 pages in both builds. The baseline had 432,287 indexed words and the final search index has 431,265. The existing multiple-lockfile warning appeared in both builds. [Baseline HTML inventory](data/source_maps/translation_quarantine/baseline_paths.txt.gz)

The Libanius verifier checked 839 historical paths, 1,546 canonical browse and sitemap entries, and full Greek and English on 26 pages. The Phase 1 verifier checked its 676 prior withdrawals, 1,423 Isidore pages, 59 historical redirects and 15 targeted pages. The new verifier checked all 2,061 affected canonical pages against their entire stored text blocks, the 906 queue IDs, the notices and badges, all 122 cuts and 232 exported preview images. The scholarly validator examined 10,621 translations and reported zero errors and 4,204 warnings. Step 5’s header query returned zero. SQLite integrity returned `ok` and foreign-key checking returned no rows.

The Phase 1 data migration accepts the second packet through `--quarantine`. It checks the logical fingerprint before a transaction and every old field value before changing it. The dry run and application each processed 2,061 rows. Reapplication processed zero. A database with a changed field was refused. Applying the inverse records to a copy recovered the complete starting logical fingerprint. [Before/after packet](data/source_maps/translation_quarantine/changes.jsonl) · [Fingerprints](data/source_maps/translation_quarantine/fingerprints.json)

### Reproduction

From the repository root, compare against the local baseline and rebuild the committed candidate.

```sh
set -e
git show b7a4abd:data/roman_letters.db > /tmp/roman-letters-b7a4abd-check.db
python3 scripts/screen_translation_quarantine.py --db /tmp/roman-letters-b7a4abd-check.db > /tmp/roman-letters-screen.csv
python3 scripts/fix_integrity_phase1.py --quarantine --dry-run --db /tmp/roman-letters-b7a4abd-check.db
python3 scripts/scholarly_validate.py
sqlite3 data/roman_letters.db "SELECT count(*) FROM letters WHERE modern_english IS NULL AND length(latin_text)>100"
sqlite3 data/roman_letters.db "SELECT count(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
(
  cd site
  export PATH=/opt/homebrew/opt/node@22/bin:$PATH
  npm ci
  node scripts/generate-letters-index.js
  node scripts/generate-map-data.js
  NODE_OPTIONS=--max-old-space-size=8192 npm run build
)
python3 scripts/verify_libanius_export.py
python3 scripts/verify_integrity_phase1_export.py --baseline data/source_maps/translation_quarantine/baseline_paths.txt.gz
python3 scripts/verify_translation_quarantine.py
```

### Deployment after orchestrator review

The static export is local. The orchestrator’s release commands run from the repository root.

```sh
rsync -avz --delete site/out/ cvg-primary:/var/www/lateromanletters.org/public_html/
rsync -avz --delete site/out/ cvg-primary:/var/www/scholarly.romanletters.org/public_html/
```

## Phase 2ABC release exception

After the audited source recovery and realignment, the Step 5 untranslated-with-source count is 998. The original quarantine accounts for 566 of those IDs and the ABC queue accounts for the other 432. The query outside their union returns zero. The original queue remains the ledger for the earlier quarantine. The ABC queue includes new translation assignments, surviving translations requiring comparison, and canonical or editorial dispositions. [Phase 2ABC import and verification](data/source_maps/phase2abc/APPLIED.md) · [ABC queue](data/source_maps/phase2abc/retranslation_queue.csv)
