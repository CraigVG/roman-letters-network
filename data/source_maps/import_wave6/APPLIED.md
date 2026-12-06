# Wave 6 English repairs

The release starts from wave 5 main `d56e4bc20080887ec011c6835a8a005ec6eedcce`. The independent Gemini full-text audit passed all 60 translations, all 17 relink decisions and all 14 source skips. It found zero gross translation errors. Its baseline was `d9dda526`. The original and target-field SHA-256 values still matched at import. No row was held for drift.

## Catalogue changes

Sixty letters received complete translations across 35 modern English fields and 26 alternate English fields. Pliny L7470 received the translation of Trajan's reply in both fields. A further field received the historical Shuckburgh translation, bringing the total to 62 English fields on 61 records. The catalogue contains 12,339 records, with every Latin or Greek source identical to wave 5.

| Collection | Letters receiving a new translation |
|---|---:|
| Cicero to Atticus | 16 |
| Sidonius Apollinaris | 13 |
| Augustine | 6 |
| Julian | 6 |
| Cicero, Ad familiares | 5 |
| Basil of Caesarea | 4 |
| John Chrysostom | 4 |
| Isidore of Pelusium | 2 |
| Alcuin, Fronto, Libanius and Pliny | 1 each |

L13183 now presents the translation of Fam. VI.1. Its former Shuckburgh text went into the empty English field at L13317, Fam. XI.1. Only the heading changed in the transferred text. L4657 adopts the audit's “very icy fibres” wording. The reader attributes the 26 new alternate texts to the project and the transferred witness to Shuckburgh. Scholarly mode suppresses these project translations and shows the published witness. Alcuin L7687 retains a separate link to G. F. Browne's 1908 abridgment alongside the new full translation.

## Other relink decisions and deferred source repairs

The journal header retains the complete 17-row relink table. Six Gregory routes (L417, L520, L611, L722, L732 and L736) and Julian 55 (L6458) retain their English. Five Gregory cross-references record alternate work numbers or the identification of damaged fragments. The imported clauses at Julian L6423 trace to L6425. The appended text at Cicero L13305 is identified separately. Neither identification justifies moving the whole English field. Cicero Fam. 10.21a and Pliny 10.17a–b are recorded for future cataloguing.

All 14 deferred records match wave 5 in every field. The seven routes with a wrong original are the six retained Gregory letters and Julian 55. Gregory L389, L437, L557, L602, L723 and L734 have damaged originals. Fronto L13900 lacks an original.

## Verification and rollback

The importer checks the journal digest, old-value hashes, both catalogue fingerprints, queue hashes, SQLite integrity and foreign keys. From the repository root, run `python3 -B data/source_maps/import_wave6/apply_wave6.py` to replay the transaction. Repeating it changes zero rows. Pass `--root PATH` for an isolated rehearsal or `--rollback` to restore the wave 5 database and queue. Rebuild the derived data and site after a database rollback. For an immediate site rollback, restore both verified wave 5 document-root backups recorded in the deployment receipt.

The scholarly validator reported zero errors and 4,306 warnings, down from 4,308. Step 5 identified 813 documented exceptions, zero unqueued exceptions and zero prohibited headers. L4763 left the queue upon completion. Alcuin L7687's entry now identifies the full English tab. L12144 still has an open review on its separate modern tab.

The Node 22.23.5 build produced all 18,121 baseline directory indexes. The static verifier checks every repaired body, the public reader's initial text, Pagefind's indexed texts, both Pliny fields and the archived Alcuin witness. Run `python3 -B data/source_maps/import_wave6/verify_export.py` against the completed export or add `--live` for sampled HTTPS comparisons. Local browser checks opened all 27 affected alternate translations and Sidonius L4657, and exercised scholarly mode on six sampled routes.

## Production readback

Both domains serve the Node 22 export of `fe4df5eaca8c070d2c25827bbab5d2da76ba06fc`. The two wave 5 backups matched their document roots before publication. All 32,331 deployed files in each document root matched the wave 6 export manifest. On each domain, 12 sampled HTTPS responses matched the export byte for byte. Six live browser checks opened the repaired or transferred English and verified scholarly-mode visibility, including Shuckburgh's heading at L13317. The receipt in `deployment.json` records the URLs, hashes and backup locations.
