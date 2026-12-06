# Wave 11 round-two rework

Wave 11 starts at the wave 10 deployment receipt `47f5747e764b7f9fa95e106b3f2d4f1bcfff3cce`. Gemini failed the full rework packet and cleared 107 individual records. Of those, 106 passed the catalogue guards and were published: 41 translations and 65 modernizations. They replace 102 modern English fields and four alternate English fields. All eleven earlier round-two defect repairs and all twelve Chrysostom direct-Greek translations are among the published records.

## Holds

The journal records Gemini's per-letter verdict, all 28 audit holds, and the separate conflict at Augustine 68 (L60). All 135 old-value guard sets were verified against audit database blob `5a71094bd8f89ab26d9eed216e2a0dbeea3876e0`. The deployed wave 10 database still contained the wave 9 Latin and English for L60; both differ from the audited inputs. Neither field was overwritten. Each current value was compared to its exact replacement in the wave 9 journal.

- Nine defective rows: L559, L599, L739, L792, L802, L6491, L6511, L6615 and L6616.
- Nineteen unaudited rows: L762, L772, L781, L793, L806, L1194, L1207, L409, L421, L442, L569, L624, L635, L640, L666, L672, L687, L731 and L737.
- L60 requires a new comparison with the published source and English before the round-two proposal can be applied.

The catalogue contains 12,339 records. Full-row comparison found exactly 106 changes. Every original-language field, every held record and all other catalogue rows match wave 10. The four new alternate English texts are marked as project translations using their individual SHA-256 values. Chrysostom L7206 also links to Stephens’s earlier published English at CCEL.

## Deferred relinks

| Prior CSV row | Disposition |
|---:|---|
| 16 | Gregory L675 passed the audit and field guards. L674 now identifies the incomplete Latin fragment and links readers to XI.33 (L675). The reference is tied to the source field's SHA-256. The mixed Latin stays at L674, and L675's Latin remains SQL NULL. |
| 27 | Isidore L17541 Greek separation still requires the V.71/V.72 split. |
| 28 | Isidore L17541 English separation has the same outstanding prerequisite. |
| 30 | Sidonius L454 still requires the missing opening or a verified duplicate reconciliation with L4757. |

## Verification and rollback

`python3 -B data/source_maps/import_wave11/apply_wave11.py` replays the guarded SQLite transaction. A second replay changed zero database rows and zero queue files. Rebuilding the packet against wave 10 gave the same journal digest. In an isolated rehearsal, `--root PATH --rollback` restored the previous catalogue fingerprint and both queue files byte for byte. An altered L675 English field failed the replay guard. The scholarly validator reported zero errors and 4,389 warnings, down from 4,397. It listed the fourteen previously reviewed findings separately.

After the Node 22 build, `python3 -B data/source_maps/import_wave11/verify_export.py` verifies the 106 changed readers, indexed text, supplementary English attributions, held decisions, route inventory and Gregory cross-reference. Pass `--live` to check 19 HTTPS pages on each domain. Production rollback uses the independent pre-wave-11 document-root backups in the receipt.

## Production verification

The deployed content commit is `e9cbcd3bad0208753fef292490e0725fddc4d609`. Independent backups matched wave 10. Each deployed document root matched the full 32,354-file export manifest. All 38 live HTTPS responses matched the verified export. The four alternate English fields also passed live browser checks in general and scholarly modes. See `deployment.json` for route digests and backup locations.
