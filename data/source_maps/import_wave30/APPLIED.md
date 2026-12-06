# Wave 30 — Hormisdas

Wave 30 imports 90 modern English edits and 24 Latin repairs in 56 letters. Seventeen letters have paired Latin and English changes. The 260 read guards and full before-field checks matched the post-wave-29 catalogue. L6235 was excluded in full pending independent Gemini review. Its proposed Latin restoration and English retranslation account for two of the 116 supplied edits.

The review identified nine findings already corrected on L6188, L6192 and L6208. L6192 has no packet operation. Its five historical findings, including the Philippians quotation and the reading “your legates”, remain resolved. L6208 received only the remaining clause correction. A direct comparison confirmed that every English replacement previously published in wave 29 on those three rows survives.

The ten structural decisions remain deferred. L6067, L6108, L6204 and L6317 received only their independently approved local edits. Future separation work must recheck boundary offsets against the published text.

## Replay and rollback

The base is wave 29 at `70234cadd49d382db2b6456d7ef17d1187223d93`. The reviewed files are pinned to Discovery commit `29a0a9d833780261b7c21926eb7e46d7ad941be7`. Each approved edit was checked against the verdict register and replayed in packet order. Every resulting field matched its supplied full text and SHA-256.

```sh
packet=data/source_maps/import_wave30
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census6/verify_hormisdas /path/to/wave29/data/roman_letters.db
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet "$packet" --root /path/to/checkout
```

Add `--rollback` to the apply command on a release copy. Rehearsal changed 56 rows on apply and 56 on rollback, with zero changes on repeat. A stale L6208 was refused. A simulated error on the final update rolled the complete transaction back to wave 29. Full-table comparisons verified exactly the journaled fields changed, both ID sequences matched the baseline, and L6235 and L6192 were byte-identical in every column. SQLite integrity and foreign keys passed. The scholarly validator reported zero errors, 4,390 warnings (one fewer than wave 29) and 14 previously reviewed false positives. The sender/recipient-name warning cleared on L6023.

## Publication

Content commit `236c6dd04b86394841c2609542f0b858cc8d69f6` passed the Node 22.23.5 build. All 18,153 previous route indexes remain and the export contains 18,153. Both wave 29 backups matched their 32,410-file manifest. After rsync every one of the 32,410 files in each root matched the new export. All 130 post-deployment HTTPS checks passed, including every reviewed Hormisdas letter on both domains. [Deployment evidence](deployment.json)

## Wave 29 conflict resolutions

A second wave 30 transaction publishes the six English fields previously held in wave 29. The combined wave has 120 edits in 62 letters. The separately reproducible [resolution journal and publication receipt](resolutions/APPLIED.md) start from the initial wave 30 receipt, leaving the Hormisdas journal replayable against its original baseline. For a full wave 30 rollback, reverse the resolution journal first, then the Hormisdas journal.

## Thiel 54 clearance

The final wave 30 transaction publishes both fields of L6235. Its [journal and receipt](6235/APPLIED.md) follow the conflict resolutions in replay order. Wave 30 totals 122 edits in 63 letters.
