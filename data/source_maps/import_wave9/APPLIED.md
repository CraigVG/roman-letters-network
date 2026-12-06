# Wave 9 Jerome correspondence

This import starts from wave 8 main `b994b32dab52e5485520c02f6198bb1812cee2bf`. All 82 English letters and all 69 Latin patches applicable to current main entered the catalogue. No row was held for unexplained drift. The current database already contained the wave 3 Jerome originals. Every earlier English field and all records outside the 93 changed rows matched wave 8.

| Catalogue collection | Changed rows | Latin replacements | Modern English replacements |
|---|---:|---:|---:|
| Jerome | 82 | 58 | 79 |
| Augustine | 8 | 8 | 1 |
| Innocent I | 3 | 3 | 2 |
| Total | 93 | 69 | 82 |

## Reconciling editions

The packet covers 98 distinct records across its English and Latin files. Its 109 Latin records have guards for different states of 74 letters. All 109 were replayed against their designated snapshots or earlier source-fix results. Current main matched 69 applicable Latin records. The remaining five Latin-only records (Augustine L26, L37, L63, L64 and L66) contain Goldbacher editions introduced by wave 5. Their patch records apply exclusively to the earlier wave 3 text. The importer checked each Goldbacher text against the wave 5 journal and recorded its digest and source URL. The other 24 English letters used the verified originals already on main.

The upstream packet reproduced its 82 English bodies, 19 revised passages in 16 letters, and both edition inventories. The full-row comparison between the packet's pinned main database at `d66b328` and wave 8 found zero differences among its 98 records. All 82 old English guards matched and each English replacement matched its full-field digest and approved Latin dependency. No additional original needed to be backfilled.

## Readings and audit coverage

The 69 applicable source records contained 216 ordered edits. The independent facsimile review verified 113 of 229 distinct loci across its target databases, with zero wrong proposed corrections. It identified one additional error, L191 locus 191-11. After replaying the submitted Latin, the importer replaced “extremum eludit alfabetum” with Hilberg's “extremum cludit alfabetum” (CSEL 54, p. 245, line 13). The journal records the submitted Latin digest and the separate final digest. The English already describes the alphabet at the end of Proverbs. Optional cosmetic readings were left as submitted.

Jerome 22 restores the instruction to Jeremiah, “And you shall not take a wife.” Jerome 18 distinguishes prophets sent as apostles from prophets for whom no sender is named. Jerome 147 has “arcam domini” and the English describes overturning the ark of the Lord. Augustine 68 restores the omitted closing material and greeting. Innocent I routes 3 and 4 preserve their Guenther text and include the revised English passages. The earlier wave 3 gross-error audit found zero gross errors among 36 sampled Jerome translations. That sample preceded this round of passage revisions.

## Validation and replay

The raw scholarly validator flagged Greek in 13 letters and the words “to be translated” in Jerome 106. Inspection identified cited Greek variants, grammatical examples, or Greek wording discussed in the surrounding English. In Jerome 106 the flagged words introduce the literal rendering “and they embittered him.” The journal directory records the 14 individual findings, their reasons and the exact Latin and English SHA-256 values. The validator still runs the original checks. It reports a reviewed false positive only when the letter ID, both complete texts and the finding match. Changing the English on L181 and the Latin on L260 in a separate test database restored all three raw errors on those two letters.

The final run reported zero outstanding errors, 14 reviewed false positives and 4,402 warnings (wave 8 had 4,340). Step 5 counted 673 documented exceptions, zero untracked originals and zero prohibited headers. Completing the 79 Jerome translations removed their quarantine queue entries. The source-only Augustine letters awaiting translation retain their existing queue entries.

From the repository root, run `python3 -B data/source_maps/import_wave9/apply_wave9.py` for transactional replay. Applying twice changed zero rows on the second run. An isolated `--root PATH --rollback` rehearsal restored the previous catalogue fingerprint and both queue files. A deliberate source change caused replay to refuse the modified database. Repeated packet generation produced the same digest. The verifier checks original and English bodies in the reader and search export across all 98 records, the 18,121 prior directory indexes and the selected readings. After a Node 22 build, run `python3 -B data/source_maps/import_wave9/verify_export.py`, optionally with `--live` to compare public responses with the export. Production rollback uses the independent wave 8 backups listed in the deployment receipt.

## Production readback

Both sites serve the Node 22 export of `d5349eb37bfdb0d3fc05862f0ea1fd5e94fe83e8`. Before publication, independent backups matched the wave 8 file manifest, and both document roots matched their backups. After rsync, all 32,348 files in each root matched the wave 9 manifest. All 18,121 previous directory indexes remain present. Ten HTTPS routes per domain matched the verified export byte for byte, including Jerome 18, 22, 30 and 147, Augustine 68 and both Innocent I translations. See `deployment.json` for URLs, response digests and backup paths.
