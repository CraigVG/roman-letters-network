# Wave 18 — Cassiodorus and Cicero, Ad familiares

The post-wave-17 catalogue passed all 240 field guards for the 80 letters at Discovery commit `c6243b4bb296f948af4a88b577dde137ab19b660`. The supplied verifier reproduced all 176 finding verdicts: 87 passes, 12 edits with revised wording and 77 rejected proposals. All 99 approved edits matched the original reviewed output. Cassiodorus accounts for 65 edits in 51 letters, and Cicero for 34 in 29 letters. No rows were held.

- Cicero *Fam.* XV.7 (L13488) now has the modern English letter to Marcellus, including the reference to his father and the request for his friendship and defence during Cicero’s absence. The older English witness still carries the splice from XV.12. The packet repaired the modern English only.
- All 15 approved Cicero datelines were restored. Their catalogue IDs and reviewed wording appear in the journal and receipt.
- Cassiodorus V.7 (L2735) now conditions John’s acquisition of the estate on Thomas’s default and John’s payment by the deadline.

## Reproduction and rollback

The verifier ran read-only against the wave 17 database at `28252c02bc1c6230930216ee928572b5668fff7a`. Its scratch copy redirected the original database path. The source files were pinned separately for round 4B slice 2 and round 4A slice 7. The Cicero census historically guarded modern English only. The reviewed payload provides all three field hashes, and the import checked them against wave 17, including older English and Latin. Each accepted edit was applied to a unique anchor and the complete result reproduced the reviewed output hash.

From a checkout containing the wave 17 catalogue and the wave 18 scripts, regenerate and apply with:

```sh
packet=data/source_maps/import_wave18
python3 -B "$packet/rerun_review.py" ~/discovery ../roman-letters-wave17 /tmp/roman-wave18-review
python3 -B "$packet/prepare.py" ~/discovery /tmp/roman-wave18-review/round4B/verify_s2_s7
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
python3 -B data/source_maps/import_wave15/verify_export.py --packet "$packet" --live
```

For database rollback pass `--root PATH --rollback` to the apply command on a release copy. Two independent journal generations matched. Rehearsal apply and rollback each changed 80 rows, both repeat operations changed zero, and the rollback restored the wave 17 fingerprint and queue hashes. A deliberate L13488 mutation blocked the guarded replay. The production receipt lists the wave 17 static backups separately for each domain.

## Validation

A complete database comparison found exactly 80 changed modern English fields. All 160 pre-import HTTPS checks matched wave 17. SQLite integrity and foreign keys passed. The scholarly validator returned zero errors and 14 previously reviewed false positives. Warnings declined from 4,391 to 4,390; the restored heading of Cassiodorus V.43 names Thrasamund and resolves its missing-name warning. Step 5 recorded 673 queued exceptions, zero untracked, zero headers, zero very short translations and zero duplicate groups above two copies.

## Publication

Content commit `d9ffe6a1eb30e04bcf8f8bb464f50ba64e0c99fa` passed the Node 22.23.5 production build. The export retained all 18,140 directory indexes. Each independent backup matched wave 17’s 32,392-file manifest. After rsync, all 32,391 files in each document root matched the verified export. All 160 HTTPS checks returned the expected reader bytes, including the Marcellus letter, the estate condition and all 15 dateline restorations on each domain. See `deployment.json` for URLs, response digests and backup locations.
