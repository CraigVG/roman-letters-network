# Wave 14 sentence corrections

The base is the wave 12 receipt `b56b15024883e7a4338eee9a35626cafdd665bf8`. Wave 13's proposed Symmachus split is outside this import. At Discovery commit `c4cec167b371200eb68c05de3b49c29889d1d9b3`, the independent review passed all ten round-three substitutions. The importer reproduced each proposed full English text by applying only the approved old/new phrases, in order, at unique anchors.

| Letter | Substitutions |
|---|---:|
| Basil 34, L846 | 2 |
| Basil 71, L883 | 1 |
| Basil 73, L885 | 3 |
| Gregory VIII.50, L9826 | 2 |
| Cicero Fam. XV.6, L13487 | 1 |
| Isidore L17123 | 1 |

Wave 11 Latin, earlier English and modern English guards (18 total) matched. All six complete catalogue rows still matched on wave 12. Before release, the six reader URLs on each domain returned the exact wave 12 HTML. The importer used the catalogue's canonical Cicero URL, `/letters/cicero_familiares/cic.fam.15.vi/`, to disambiguate the supplied numeric route. No rows were held. Only the six modern English fields changed. The originals, earlier translations, credits, other catalogue fields and queue files matched wave 12.

Gregory VIII.50 now says Felix was handed over by a Christian to a Samaritan and restores the condition concerning the slaves' return. At Basil 73 the review also identified a thank-you addressed to the wrong party and an omitted sentence about saving the boys from punishment. At L17123 it identified a later mistranslation about changing one's mind. These findings remain open and are outside the ten approved substitutions.

## Verification and rollback

Run `python3 -B data/source_maps/import_wave14/apply_wave14.py` from the repository root. The transaction checks catalogue fingerprints, field SHA-256 guards and queue hashes. The second apply changed zero rows. The isolated `--root PATH --rollback` rehearsal restored the wave 12 catalogue fingerprint and queue bytes. A deliberate alteration to Gregory L9826 prevented replay. Repeated generation produced the same journal digest.

The scholarly validator returned zero errors and 4,390 warnings, matching wave 12. It reported fourteen previously reviewed false positives separately. After a Node 22 build, `python3 -B data/source_maps/import_wave14/verify_export.py` compares every changed text with the reader and search export. With `--live`, it checks the six pages on both domains and verifies every approved passage in the visible English. Use the wave 12 document-root backups listed in the receipt for production rollback.

## Production readback

The deployed content commit is `0960ebb198a28cbeb97d65d7f51970f6e1731752`. Independent backups matched wave 12. All 32,351 files in each deployed root matched the export manifest. All 12 HTTPS pages matched the verified export. Each of the ten substitutions was also verified in visible text on each domain. See `deployment.json` for the URLs, passages, individual response digests and backups.
