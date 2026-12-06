# Wave 28 — Theodore the Studite and Jerome

Theodore 495 and 520 now end at their printed boundaries. The separated letters 496 and 521 have their own readers. Letter 41 restores stigma and numeric koppa in both the list and its key. Jerome 4 and 5 now share Florentinus of Jerusalem (A4077). Jerome 9 names Chrysocomas of Aquileia and Jerome 17 names Mark of Chalcis. Jerome 68 retains Castrutius.

## Replay and rollback

The base is wave 27 at `f2b6fdb3665b1484b575ec9d95c71039e11cf423`. The amended Discovery payload has SHA-256 `3c64d46ba26cf0c84847ea38b63927314d6e0cc9fd128e7aa0a6a0c6a7d4f3c3`. It appends the audited Jerome 4 amendment to the original 12 operations. The transaction checks the complete catalogue fingerprint, read guards, old values, insert keys and all supplied field digests.

Run the following against a checkout containing the wave 27 or wave 28 catalogue. The command reports the number of changed records.

```sh
python3 -B data/source_maps/import_wave28/apply_wave28.py --root /path/to/checkout
```

Add `--rollback` to reverse the journal. The scratch replay changed 13 rows, a repeat changed zero, rollback restored the original catalogue fingerprint and ID sequences, and repeating rollback changed zero. The independent scratch rehearsal rejected a stale recipient and rolled back all preceding writes. Full-table comparisons found nine changed letter records, three new authors and one updated collection. SQLite integrity and foreign keys passed.

The scholarly validator examined 10,965 translations before and 10,967 after. Errors remained at zero, warnings fell from 4,393 to 4,392 and reviewed false positives remained at 14.

## Publication

Content commit `e8bb659b24dcd20aa2ff2325e5926b51bed52c5e` passed the Node 22.23.5 production build. All 18,143 prior routes remain. The two new readers and three new author profiles bring the total to 18,148. All 673 untranslated exceptions were tracked. Both backups matched wave 27’s 32,398 files. Both published roots matched all 32,403 files in the new export. All 22 baseline and 32 post-deployment HTTPS checks matched their exports byte for byte. [Deployment evidence](deployment.json)
