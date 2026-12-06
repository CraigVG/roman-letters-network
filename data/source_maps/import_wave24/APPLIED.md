# Wave 24 — Paired English and Latin corrections

Wave 24 applies 128 reviewed English edits in 71 letters, including 24 Latin OCR repairs in 18 of those letters. Every field guard matched the wave 23 catalogue. Each Latin repair and its English translation occupy the same journal entry and SQL update. No letters were held. The five rejected findings were excluded.

The modernizations, source repairs, review and individual verdicts were pinned to Discovery commit `18143e1c67740f1c0c3bf75d9fa7c24231d847a3`. Each repair matched its accepted finding number and Latin hash. Each English and Latin span was unique and disjoint within its field. All recorded initial and sequential field hashes matched. Replayed English also matched the complete reviewed output. The journal preserves full old and new fields, edition links, input hashes and the derived output hashes.

## Replay and rollback

Prepare on the wave 23 catalogue (`00219bae394e8138fbe926685acf2d2a0bf2c24d`) and replay from the repository root.

```sh
packet=data/source_maps/import_wave24
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5/verify_small1
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
```

To roll back a release copy, add `--root PATH --rollback` to the apply command. Two preparations reproduced the same journal SHA. Rehearsal apply and rollback each changed 71 rows and zero queues, with zero changes on repeat. A changed Latin field on L3429 blocked replay. SQLite integrity and foreign keys passed. A comparison across all database tables found differences in exactly 71 modern English fields and 18 Latin fields. All changed values matched the journal in both directions.

The scholarly validator returned zero errors. The warning count fell from 4,393 to 4,392, with the sender/recipient-name warning clearing on Ruricius L3396. Step 5 found 673 queued exceptions, zero untracked, zero headers, zero very short translations and zero duplicate groups above two.

## Publication

Content commit `cdbfd74ef2db00440757f8bd41f77adc7b434222` passed the Node 22.23.5 production build. The export retained all 18,141 directory indexes. Each independent backup matched wave 23’s 32,395-file manifest. After rsync, all 32,395 files in each document root matched the verified export. All 142 HTTPS checks returned the expected reader bytes, including Gelasius L6011, Paulinus L3429 and Simplicius L6138 on each domain. See `deployment.json` for URLs, response digests and backup locations.
