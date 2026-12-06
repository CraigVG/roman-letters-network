# Wave 26 — Libanius, Foerster XI

Published 114 modern English retranslations and 74 Greek repairs in 59 of those letters. One of the 115 packet letters had a changed guard. L15503 (Ep. 969) retains its wave 25 English and Greek pending reconciliation of the two later English corrections. Its Greek change from ὥσπερ ἄν to ἅπερ ἄν was held with the translation.

The two reviews approved 106 letters outright and specified corrections on nine. Seven sentence replacements reproduce the reviewers’ English output hashes exactly. All six pairs of revised Greek and English hashes in the parts 1–2 report and the three corrected English hashes in the part 3 report matched. Part 1 repair #2 was withdrawn, retaining δεδήλωται in L15383. Three Greek repairs from the audit were added verbatim on L15384, L15388 and L15492. Of 75 approved Greek repairs, one was held with Ep. 969. All published English and Greek changes to a letter share one SQL update.

## Replay and rollback

Start from the wave 25 catalogue at `76c284040023454b87bd29dc22340e95a49c2e12`. Inputs are pinned to Discovery commit `d62b1512890c2e26152e48c906b3c9ce034eac81`.

```sh
packet=data/source_maps/import_wave26
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5/retranslate_libanius
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
```

Add `--root PATH --rollback` to the apply command to restore a catalogue copy. Two preparations produced identical journal hashes. Rehearsal apply and rollback each changed 114 rows and no queues. Repeating either operation changed zero rows. A stale Ep. 960 Greek field blocked replay. SQLite integrity and foreign keys passed. Full-table comparisons found exactly 114 changed English and 59 changed Greek fields. All values matched the journal before and after. The entire Ep. 969 row matched wave 25.

The scholarly validator returned zero errors and 14 previously reviewed false positives. Warnings rose from 4,392 to 4,393. The sender/recipient-name warning appeared on L15384, L15451 and L15502 and cleared on L15470 and L15471. Step 5 found 673 queued exceptions, zero untracked, zero translation headers, zero very short translations and zero duplicate groups above two.

## Publication

Content commit `0be5497da2ffb9401a6f4b875d4ea670e4d05751` passed the Node 22.23.5 production build. The export retained all 18,141 directory indexes. Each independent backup matched wave 25’s 32,395-file manifest. After rsync, all 32,391 files in each document root matched the verified export. All 230 HTTPS checks returned the expected reader bytes, including Epp. 929, 960, 987 and 989 and the retained Ep. 969 on each domain. See `deployment.json` for URLs, response digests and backup locations.
