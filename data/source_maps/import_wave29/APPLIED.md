# Wave 29 — Census 6 and prevalence 3

The five pinned packets contributed changes to 177 existing letters. Fortunatus IX.8 and IX.9 received two new letter records and two named recipients. The Fortunatus collection count rose to 102. Isidore L17065 now links to A3680, the established Nilus correspondent in 21 earlier Isidore records. All baseline read and write guards matched wave 28.

Four cross-packet English outputs matched byte for byte and were applied once (L4627, L4697, L11948, L12207). Six other fields had competing approved replacements for the same source passage (L9496, L9504, L11999, L12115, L14641, L14670). Each of these modern English fields retains its complete baseline value. The journal records the contributing packets and both proposed hashes for each. The Latin in Cicero Att. 13.40 retains *fultum*.

Book IX split and renumbering follows Leo’s printed order. The old 9008 and 9009 records moved to 9010 and 9011 before the two new records claimed the freed routes. The other audited moves preserve the letter IDs. The former 9014 reader links to its new location at 9016. No IX.14 database row was added.

## Replay and rollback

The base is wave 28 at `99750c0bd254c3a74a92ea771611c004b36764af`. Preparation verifies the pinned report, verdicts and complete payload bytes for each packet. It checks baseline values, field SHA-256s, unique edit spans and supplied intermediate hashes. Each guarded insertion is checked in operation order. The apply command verifies the entire catalogue fingerprint under a write lock and restores the original sequences on rollback.

```sh
packet=data/source_maps/import_wave29
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep /path/to/wave28/data/roman_letters.db
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet "$packet" --root /path/to/checkout
```

Use the same apply command with `--rollback` on a release copy to reverse the journal. Rehearsal changed 182 rows on apply and 182 on rollback, with zero on repeat. A stale L17065 failed its guard. A separate trigger forced a late failure on L17065 and verified the transaction restored the complete preceding catalogue. SQLite integrity and foreign keys passed. Full-table comparisons verified all changed fields and both sequences. The scholarly validator returned zero errors, 4,391 warnings (down one), and 14 previously reviewed false positives. The pre-deploy checks found 673 queued exceptions, zero untracked, no translation headers, no very short translations and no duplicate English groups above two.

## Publication

Content commit `28b0b0e880ee6ddc4505e47a9b2ec5c1e06ecd0a` passed the Node 22.23.5 build. All 18,148 previous route indexes remain and the export contains 18,153. Both wave 28 backups matched their 32,403-file manifest. After rsync every one of the 32,410 files in each root matched the new export. All 48 post-deployment HTTPS checks passed, including both new Fortunatus readers, Nilus’s profile and letters from every packet. [Deployment evidence](deployment.json)
