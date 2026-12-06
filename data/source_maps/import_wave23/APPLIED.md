# Wave 23 — Theodore the Studite

The English packet supplied 85 reviewed replacements in 70 letters. We imported 84 replacements in 69 modern English fields. Of the 104 findings, the reviewers passed 73, supplied 12 revised readings and rejected 19. The journal matches accepted verdicts by letter, old span, Greek quotation and approved wording. Each accepted span occurs once in the original and in sequential replay. Each published field matches its reviewed output hash.

- Ep. 135 (L14192) identifies Chi as Gregory.
- Ep. 394 (L14451) was the only guard hold. Wave 22 already published “giving the Master pledges that you will no longer fall”. This packet proposed “giving pledges to the Master that you will no longer fall”. The journal records both the expected and observed hashes.
- Ep. 41 (L14101) received its reviewed English text with the editorial supplies marked. Its Greek field retains SHA-256 `382bb6f8b8e09e86909016bc7b18a021fb8f91313011e2b80820dc66bc76b8ad`. The separate source repair awaits comparison with the printed Fatouros edition.

## Replay and rollback

Starting from the wave 22 catalogue (`254a4083ad93b317a9bc684d1d8d6429602de24e`), prepare the journal against Discovery commit `f5f1c533fe4a405d53697344e64f82adfb663ce0`.

```sh
packet=data/source_maps/import_wave23
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5/verify_theo12
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
```

Pass `--root PATH --rollback` to the apply command to restore a catalogue copy. Two preparations reproduced the journal SHA. Rehearsal apply and rollback each changed 69 rows, with zero on each repeat. An altered L14192 blocked replay. SQLite integrity and foreign keys passed. A comparison of all tables with wave 22 found differences only in the 69 approved English fields.

The scholarly validator reported zero errors. Warnings rose from 4,392 to 4,393. On L14164 the old gloss contained the literal word “recipient”, which matched the first word of the catalogue’s generic recipient label. The approved reading identifies delta as Athanasios and lambda as the steward. Step 5 found 673 queued exceptions, zero untracked, zero translation headers, zero very short translations and zero duplicate groups above two.

## Publication

Content commit `dc3b48e592175b763008f2b5e8fd89f1fcab8b8f` passed the Node 22.23.5 production build. The export retained all 18,141 directory indexes. Each independent backup matched wave 22’s 32,394-file manifest. After rsync, all 32,395 files in each document root matched the verified export. All 140 HTTPS checks returned the expected reader bytes, including L14192, the retained L14451, and the original Greek on L14101 on each domain. See `deployment.json` for URLs, response digests and backup locations.
