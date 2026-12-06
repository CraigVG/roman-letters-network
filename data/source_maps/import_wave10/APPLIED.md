# Wave 10 partial import

The round-two packet at Discovery commit `5530e4f5` failed the overall Gemini audit. This release accepts only the 104 items marked `pass` and `import_ready` in the reviewed verdict table. The 65 modernizations and 39 paired or additional Sidonius translations change 98 modern English fields and nine alternate English fields across 104 catalogue letters. Every original-language field matches wave 9.

The upstream verifier replayed the full packet against database blob `5a71094bd8f89ab26d9eed216e2a0dbeea3876e0`. The importer separately checked the selected materials and the 30 source and destination relationships against the pinned database and the post-wave-9 catalogue. Source readings, output hashes, guarded offsets and archived passage hashes were checked before writing. The only drift among the 249 text proposals was in Augustine L60, already outside the cleared set. Its Latin and modern English from wave 9 remain intact.

## Holds and relinks

All 146 excluded records match wave 9 in every catalogue field. The journal header lists them by ID with their dispositions: ten confirmed defects, eleven source or structural prerequisites (including the Symmachus L5438 split and Sidonius L454), the L14866 relay defect, 36 unaudited paired translations and 88 unaudited modernizations.

Of the 30 verified relink decisions, 26 were carried out independently of held repairs. Eight retain the existing Gregory English where it belongs. Nine identify Gregory fragments or parallel witnesses without moving a text. Eight preserve Pliny's appendices in their exact earlier and modern English forms, separately from the repaired letter bodies. One places Wright's notes alongside Julian Letter 8, L6411, while preserving its letter body. Readers can open the three supplements directly from the respective letter pages.

| CSV row | Deferred operation | Dependency |
|---|---|---|
| 16 | Gregory L674 → L675, PL XI.33 | L675's proposed modernization was outside the audit sample. L674's original is also held. |
| 27 | Isidore L17541, separate Greek V.72 | Requires the held V.71/V.72 split. |
| 28 | Isidore L17541, separate English V.72 | Requires the same split. |
| 30 | Sidonius L454 → L4757 | Recovering the opening or reconciling the duplicate is the explicitly held structural repair. |

The eight retain decisions and the nine identification-only records concern the existing catalogue evidence. They require neither a proposed translation nor a source-field write. Their source and target IDs, edition identifications, exact guards and decisions are retained in the journal. New project English in alternate tabs is labeled using a checksum of the actual text. The original catalogue attribution and URLs are retained in the journal. L14619 keeps its existing Latin and identifies the fuller DDbDP transcription used for the translation.

## Verification and rollback

From the repository root run `python3 -B data/source_maps/import_wave10/apply_wave10.py` for guarded transactional replay. Repeating the application changed zero rows. An isolated `--root PATH --rollback` rehearsal restored the previous catalogue fingerprint and both queue files. A deliberate change to Julian L6412's historical English prevented replay. The journal regenerated with the same digest.

The scholarly validator reported zero errors and 4,397 warnings (wave 9 had 4,402), with its 14 previously reviewed findings reported separately. After the Node 22 build, run `python3 -B data/source_maps/import_wave10/verify_export.py` to verify the changed readers, Pagefind texts, archive hashes and route coverage. Add `--live` to check 15 reader pages and the three supplementary files on each domain. The receipt records the independent wave 9 backups for immediate production rollback.

## Production readback

The verified content commit is `7d5810e7012e91ff2c45015f8c2ba9ffb9a5e869`. All 32,352 files in each deployed root matched the export manifest. All 36 sampled HTTPS responses, including the three supplementary texts per domain, matched the verified export. The deployment receipt records the individual URLs, SHA-256 digests and backup locations.
