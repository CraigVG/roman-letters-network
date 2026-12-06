# Original-text import wave 3

Base commit `f48a7e83f5bd9a080b378ebdf434f4168408c73c`. The failed 168-row recovery packet was divided according to the independent Neon review. The unmodified packet had 8 errors in the 60-row sample. The retained sample had 0 in 51. Those sample results do not cover the six replacement transcriptions made in this wave.

| Collection | Originals supplied or repaired | Additional catalogue changes |
|---|---:|---|
| Jerome | 79 | L292 links to Procopius of Gaza L14713 |
| Symmachus | 30 | |
| Isidore of Pelusium | 16 | 30 Collatio duplicates link to their canonical records. L16969 is flagged for split repair |
| Synesius of Cyrene | 17 | |
| Total | 142 | 31 references and one split flag |

The 142 include 104 previously empty originals and 38 replacements. All are queued in `retranslation.csv`, which is identical to Discovery's `directions/017-roman-letters-quality-audit/retranslate/import-wave3.csv`. Each work item carries its route, witness, and exact original-text SHA-256. English fields were preserved. The 31 duplicate rows have no translation task. Their former sources are retained in the reversible journal, including the apparatus removed from 21 original-text fields. All historical reader routes survive.

## Editorial decisions

- Jerome L196 adopts `super mel ori meo` at Hilberg CSEL 54 p. 266 line 1.
- Isidore includes 14 distinct Collatio recoveries, L8835 (II.131), and the single-word canonical correction in L17422. PG 78 col. 1193A, PDF leaf 593, has Greek ὕδωρ and Latin aquam. The reader note flags the inherited English “gift.” The corrupt L17969 patch was held in full. L16969 contains II.131 and II.132 and is flagged for editorial repair. Its text was preserved.
- Gemini's individual verdicts explicitly record line-by-line Hercher checks for L6504, 6505, 6515, 6533, 6564 and 6566. These six were admitted from the reviewed packet. L6505 follows PG 66 at ὑμῶν, with Hercher's ἡμῶν disclosed on the reader.
- Gemini's five facsimile transcriptions were imported with both uncertainty markers intact. The letters are Ep. 4, 44, 57, 67 and 79 (L6490, 6530, 6543, 6553 and 6565). The journal records their individual witnesses and uncertainties.
- Six rejected OCR bodies were replaced with readings checked line by line against the Hercher Greek column. Fresh polytonic OCR of those page images assisted collation. The secondary comparison used the printed Migne PG 66 Greek, with letter boundaries checked against the openings and endings in that edition. The database joins words divided across page ends and omits marginal numbers. The six records in `synesius_recheck.jsonl` preserve the new text by printed page, exact scan hashes, witness differences, and the IDs for the independent Gemini re-check.

| L | Hercher letter | Hercher pages | Migne letter | Archive.org Migne leaves |
|---:|---:|---|---:|---|
| 6536 | 50 | 661 | 50 | n692–693 |
| 6544 | 58 | 670–671 | 58 | n703–705 |
| 6558 | 72 | 683–684 | 72 | n720–721 |
| 6559 | 73 | 684–685 | 73 | n722–723 |
| 6581 | 95 | 694–696 | 94 | n733–735 |
| 6587 | 101 | 698–699 | 100 | n738–739 |

## Reproduction and rollback

From the Roman Letters repository root, run `python3 -B data/source_maps/import_wave3/apply_wave3.py`. The command verifies the journal and worklist checksums, old field values, catalogue fingerprints and both translation queues. It writes in one SQLite transaction, checks integrity and foreign keys, and replaces individual queue files atomically while the writer holds the lock. The importer can resume if interrupted during queue publication. Repeat apply verifies the result. Use `--rollback` to restore the wave 2 catalogue and queues, then rebuild the derived data and export. For a rehearsal, pass `--root PATH` with copies of the database and both queue files. An operator reverting the release should retire the Discovery worklist for this wave.

`prepare.py PATH_TO_ORIGINAL_RECOVERY_2` reconstructs the journal against a pristine wave 2 catalogue. The journal header pins the Discovery input hashes. Individual entries record the evidence, source edition, canonical targets where applicable, old-value SHA guards and both sides of every edit.

## Release checks

The full scholarly validator reported 0 errors and 4,236 warnings. Its output matched the pre-import run byte for byte. Step 5 counted 968 untranslated originals over 100 characters, all represented in the documented queues, with 0 untracked exceptions and 0 prohibited headers. The worklist contains 142 distinct source hashes keyed by letter ID. Rollback and reapply were rehearsed on a separate database. A repeat operation changed zero rows and a divergence rehearsal rejected an altered catalogue.

Build with Node 22 and regenerate the letters index, map data and regionalization data before the static export. Run `python3 -B data/source_maps/import_wave3/verify_export.py` to compare every changed reader to SQLite, validate all canonical links and check the 18,121 prior directory indexes. Add `--live` to compare sampled public and scholarly HTML bytes to the verified export. Deployment receipts accompany this packet after publication.

## Production readback

The two live sites serve the export of commit `09e9473d80bd5b650c4d86a166a9be2e37c35087`. Node 22.23.5 generated 18,121 directory indexes. Pagefind indexed 12,400 pages. Both document roots were backed up independently and each backup was checksum-compared to its live predecessor before deployment. The earlier backups were retained. Rsync published the staged export to each root. All 32,328 file digests and the total file count matched on each site. HTTPS readback returned exactly the exported bytes at 19 routes per domain, including every new Synesius replacement, two canonical targets, the held L17969 and wave 2 Cyprian 38. See `deployment.json` for the backup paths, commit, release manifest digest, URLs and individual response digests.
