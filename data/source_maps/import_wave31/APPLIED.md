# Wave 31 — Hormisdas

Nine concatenated records now each contain the first letter in its original reader. Nine new readers contain the corresponding second letters in Latin and English. The collection has 258 records. The six new Günther readers use Avellana edition slugs and the three Thiel readers use Thiel slugs. Numeric aliases 250–258 redirect to those readers. The collection listing and previous/next links follow the numbers within each edition.

The packet starts at wave 30 receipt `a2e948c5705f47de5bc777c065869b424231e5c7`. Preparation checked the original 18 field hashes against the reviewed plan, replayed the intervening wave 30 corrections, and checked the resulting offsets against the independent review. The split restores the clipped rubrics of Günther 155 and 165 and removes the trailing apparatus identified in the review. The Latin retains its underlying transcription, including any internal apparatus and OCR outside the reviewed changes.

The group address in Günther 170 lists Germanus, John, Felix, Dioscorus and Blandus. The existing four-person recipient omits John, so the reader uses the complete written address. Günther 155 preserves the catalogue link for the Catholic faithful and adds Theodosius to the displayed address. L6108 is held in full pending reconstruction of the opening of Günther 217 from printed p. 677.

## Replay and rollback

Run from the repository root in a checkout of the matching catalogue.

```sh
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet data/source_maps/import_wave31
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet data/source_maps/import_wave31 --rollback
```

Rehearsal changed 19 records forward, zero on repeat, 19 on rollback and zero on repeat rollback. Both a stale source and an injected failure at the final collection update left the catalogue at its expected fingerprint. The independent comparison checked every table, including sequences. The scholarly validator reported zero errors, 4,390 warnings and 14 reviewed false positives both before and after.

The deployment receipt records the full-export manifest, backups, new routes and HTTP byte checks. To restore the previous public site, restore both documented backup roots together under the release lock. Reversing the database journal alone affects only the local catalogue.

## Publication

Content `8ac39df5e77b2fe2d6f6b4f60b1c9385ff00c045` passed the Node 22.23.5 build. Both backups matched the prior 32,411-file export. All 32,440 files in each deployed root matched the new export. All 66 post-deployment HTTP comparisons matched the expected pages. [Publication receipt](deployment.json)
