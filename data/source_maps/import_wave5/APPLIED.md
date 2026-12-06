# Batch 1 v3 translations

Wave 5 starts at wave 4 main `d9dda52651c1ec3f07cf308de4ac6e1b653613aa`. All 156 submitted translations entered the catalogue. The independent Gemini audit found zero gross errors and zero gross regressions in each 36-letter sample. The two-sided Wilson 95% upper bound was 9.64% for each collection. Six previously reported translation or source failures also passed targeted rechecks. The audit evaluated gross errors and assigned claim level `candidate`.

| Collection | Modern translations published | New Latin replacements | Latin already matched wave 4 |
|---|---:|---:|---:|
| Gregory the Great | 82 | 18 | 64 |
| Augustine of Hippo | 74 | 74 | 0 |

All six Gregory records held from wave 4 were released: L9674, L9753, L9784, L9796, L9895 and L10295. Batch ID 10269 publishes at its existing canonical L9812. L10269 retains its reference to L9812. No earlier English text changed. The catalogue retains 12,339 records.

## Audit corrections

The importer resolves the Latin separately for each worklist entry. It checks the source file, physical row, line, submitted text and source SHA-256 against the translation record. For the 64 previously published Latin texts it requires exactly the wave 4 IDs and matching new-value hashes. All other source fields must match their prior hashes. It then applies each prescribed anchor exactly once. Journal entries retain the submitted and final hashes for both languages.

| Letter | Adopted reading | Final Latin SHA-256 |
|---|---|---|
| Augustine Ep. 40, L37 | Restored παλινῳδίαν after *et* and the gloss “a palinode (παλινῳδίαν)” in the English, CSEL 34.2 p. 78. | `9a8a07c4f09b643e91650889aabd0a4afa123a6ec915ece73811e7ff22fb7d5b` |
| Augustine Ep. 72, L63 | Restored παλινῳδίαν after *ad* and the same Greek with its English gloss, CSEL 34.2 p. 261. | `f66d3b6d51db8a4c2789c20f35a378bd2161996a1454512ed85b6459f4f362ab` |
| Gregory L715 | Adopted “might suppress our decrees at any time” for *quoque tempore*, MGH Epp. 2, p. 373. | `63a6cba96db65b5fce6a21b95968b31d76837e3aca9a8bad3aaa5fc1bca15040` |

The submitted packet's verifier replayed both translation passes, the 25 editorial changes on L77, and the six guarded source repairs. It reported 156 complete, zero skipped. The release importer preserves the remaining six edition lacunae in the audited bodies.

## Validation and rollback

The scholarly validator returned zero errors and 4,308 warnings, up from 4,282. Across the 156 records, sender/recipient string-match warnings rose from 46 to 62 and the hedging-word detector flagged ten translations. Step 5 counted 813 untranslated originals over 100 characters, all in documented queues, and zero prohibited headers. The import removed 92 completed rows from the quarantine queue and 22 from the overlapping Phase 2ABC queue.

From the Roman Letters root, run `python3 -B data/source_maps/import_wave5/apply_wave5.py` to apply or verify the journal in a SQLite transaction. The importer compares the journal checksum, both catalogue fingerprints, per-field guards, queue hashes, SQLite integrity and foreign keys. Repeat apply changes zero rows. Pass `--rollback` to restore wave 4, then rebuild the derived data and export. With `--root PATH`, a rehearsal can use a separate database and its queue files. The rehearsal restored both wave 4 queues byte for byte, recovered after one queue had already been published, and refused a deliberately altered catalogue.

To reproduce the journal against the wave 4 database, pass the Discovery direction directory to `prepare.py`. The release journal and checksum were reproduced byte for byte. After the Node 22 production build, run `python3 -B data/source_maps/import_wave5/verify_export.py` to compare all 156 Latin and English bodies against the rendered pages, search text and recorded SHA-256 digests. Add `--live` to compare the sampled public and scholarly HTTPS responses against the export.

## Production readback

Both sites serve the Node 22 export of `4fa95e73fb6d1c6ee1c5882bb9a4731ba1ad0ffd`. Before rsync, both live document roots and their independent backups matched the wave 4 manifest. After publication, all 32,331 files in each root matched the wave 5 SHA-256 manifest. All 18,121 reader and catalogue directory indexes survived. HTTPS returned exact export bytes at 18 routes per domain, including Augustine L92, L44, L37 and L63, corrected Gregory L715, and all six former Gregory holds. See `deployment.json` for every response digest, URL and backup location.
