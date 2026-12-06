# Wave 8 source repairs

Wave 8 starts at wave 7 main `d66b3287b7e646848bef56f9fedbf4b2c1c8d1ee`. It repairs all 14 records deferred in wave 6. The independent Gemini audit checked all originals against printed facsimiles and reviewed all 28 English field decisions. It found zero gross errors and assigned the packet `vetted` for this gate.

| Collection | Originals | New English | Kept English | Modern fields left empty |
|---|---:|---:|---:|---:|
| Gregory the Great | 12 | 9 modern | 12 historical, 2 modern | 1 |
| Julian | 1 | 0 | 1 historical | 1 |
| Fronto | 1 | 1 in the catalogue English field | 0 | 1 |

Gregory L389, L437, L520, L557, L602, L722, L723, L734 and L736 received new translations from MGH. L417 and L611 retain both English versions. L732 retains the historical English and has the corrected Latin “De xenodochiis itaque Hortulani atque Thomae” (MGH XIV.2, p. 421, line 20). Its published UTF-8 SHA-256 is `264fee9c24ffca68b4a958c60dbc46e58af59e04df20168d97b003dae47ab233`. Each Gregory record links to the MGH scan and retains the New Advent location for the earlier English.

Julian 55 (L6458) now presents the surviving Latin quotations and Facundus's framing in six paragraphs. Wright's published English is retained. Fronto II.3 (L13900) now presents Haines's Latin with the lacuna and conjectural letters marked. Its source links include the parallel Naber edition. The new project translation replaces the truncated scrape in the English field. The reader identifies it as AI-assisted, and the modern field remains SQL NULL as audited.

## Guards and checks

All 14 original-field guards and 28 English-field guards matched the audit database at `d9dda526` and the current wave 7 values, including the SQL NULL precondition for Fronto. The additional catalogue citation and provenance fields also matched the pinned baseline before writing. Zero rows were held. The importer verified all ten English revisions against their source and translation digests, including the documented post-revision change to “granddaughters” at L722.

The scholarly validator reported zero errors and 4,340 warnings (wave 7 had 4,339). One new sender/recipient name-match warning occurred at L734. Step 5 found 752 documented exceptions and zero prohibited headers. The queues now record the audited reasons for the empty modern fields at L732, L6458 and L13900. A full-row SQLite comparison found exactly the 14 intended catalogue records changed.

Run `python3 -B data/source_maps/import_wave8/apply_wave8.py` from the repository root to replay the guarded transaction. A repeat changed zero rows. The journal includes the before and after values, original hashes, English decisions, source edition references, input digests and queue changes. The journal regenerated with the same digest. In an isolated rehearsal, `--root PATH --rollback` restored the wave 7 catalogue fingerprint and both original queue files. A deliberately changed letter was rejected. To roll back the deployed reader, restore the two wave 7 document-root backups listed in the deployment receipt.

After building with Node 22, `python3 -B data/source_maps/import_wave8/verify_export.py` checks every affected route and full rendered text, all 28 English field decisions, search content, facsimile links, translation credits and baseline directory indexes. Add `--live` to compare all 14 HTTPS pages on both domains with the verified export.

## Production readback

Both sites serve the Node 22 export of `482882fcee6f3210534a93bd51de2f39f091c8b6`. Before publication, independent backups matched the wave 7 file manifest, and both document roots matched their backups. After rsync, all 32,332 files in each root matched the wave 8 manifest. All 18,121 previous directory indexes remain present. All 14 affected HTTPS routes returned the exact verified page on both domains, including the MGH reading at L732, the six Latin paragraphs at Julian 55 and the source lacuna and new English at Fronto II.3. The live Fronto reader displayed the full AI-labeled translation in general mode and hid it in scholarly mode. See `deployment.json` for URLs, response digests and backup paths.
