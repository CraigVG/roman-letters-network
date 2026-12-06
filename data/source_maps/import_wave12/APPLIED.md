# Wave 12 final round-two repairs

This release starts from wave 11 receipt `6a189cf9d6a1f8fa3fe84ccdde19b27d1798f596`. All 28 records passed their pinned and current field guards. The independent Gemini review cleared 27 submitted texts. Leo 31 received the requested correction before publication. The 28 fields comprise 26 modernizations and two translations, with 27 writes to `modern_english` and one to `english_text` (Gregory L739). All original-language fields and every other catalogue row match wave 11.

| Collection | Translations | Modernizations |
|---|---:|---:|
| Gregory the Great | 2 | 13 |
| Leo the Great | 0 | 7 |
| Synesius of Cyrene | 0 | 4 |
| Gregory of Nazianzus | 0 | 2 |

## Two passage checks

**L762, Leo 31, Cap. IV.** The reviewer identified the Latin condition *ut charitas non negligatur, si error aboletur*. The submitted clause read “that loving‑kindness must not be forgotten, even if the error is dispelled.” The published clause reads “that loving‑kindness must not be forgotten if the error is dispelled.” The exact replacement removes “even” and the preceding comma, preserving the nonbreaking hyphen and every byte outside that sentence. Only `modern_english` changed on L762.

- Submitted SHA-256: `bfc119e24999f14661b1a8f527049e30515d5194242e258267e1e3024adbf0f1`.
- Published SHA-256: `2a96a9d35a29bef6ed2186be05527287c014e02b90d26177bf04cf3271ab2ce5`.

**L442, Gregory IV.47 (MGH V.6).** The restored paragraph concerns the letter to the Master on Felix’s behalf, Romanus’s instructions and the money Catellus is withholding from Virigantinus’s mother’s estate. The submitted English was published byte for byte. The export verifier checks the complete paragraph in the visible reader and records its hash on both live domains.

## Validation and rollback

The importer validates pinned Discovery inputs, all three field guards for each catalogue letter, the source dependencies and submitted English digests. The journal preserves the old and new fields, the verdict for each row, both L762 digests and its exact correction. For L559 the complete parallel source and its digest were checked. L739 retains a SQL NULL modern field and the full project English is identified on its alternate tab. The two queue entries for L739 were updated accordingly.

Run `python3 -B data/source_maps/import_wave12/apply_wave12.py` from the repository root. Repeat application changed zero rows. The isolated `--root PATH --rollback` rehearsal restored the previous catalogue fingerprint and both queue files. A deliberate L762 change caused replay to refuse the database. Repeat journal generation produced the same digest.

The scholarly validator returned zero errors and 4,390 warnings. The one additional warning was a sender/recipient name-match flag on L806. Fourteen previously adjudicated findings were reported separately. After a Node 22 build, run `python3 -B data/source_maps/import_wave12/verify_export.py` to compare all entries, their rendered translations, indexed texts and prior routes. Add `--live` to check the 28 readers on both domains. The deployment receipt lists both wave 11 backups for production rollback.

## Production readback

The deployed content commit is `3ac5b1617ea2dbd11c9b1cefcc05ab225bc0e52a`. Both independent backups matched wave 11. All 32,355 files per deployed root matched the wave 12 export manifest. All 56 live pages matched the export. On both domains, the L762 sentence and the complete L442 paragraph were verified in rendered text. L739's alternate English passed live browser checks in general and scholarly modes. The receipt contains the URLs, file digests, passages and backup locations.
