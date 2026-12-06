# Wave 27 — Innocent I, Augustine 181 and Libanius 969

The four audited Innocent/Augustine operations and the reconciled Libanius letter share one transaction. L6394 ends with the Ep. XXVII farewell. L6395 contains Ep. XXVIII in full. Ep. XXIX has database ID 18568, reference `innocent_i.ep.pl20.29`, and permanent route `/letters/innocent_i/35/`. L15156 retains its distinct Augustine Latin witness and receives the two approved English corrections. The Innocent collection count rises from 34 to 35.

The collection listing and both reader arrows use the Migne epistle numbers in the Innocent PL 20 references. The earlier Avellana block remains first. The sequence around the insertion is route 25 (XXVI–XXVII), 26 (XXVIII), 35 (XXIX), then 27 (XXXI).

Ep. 969 (L15503) uses its part 2 retranslation and Greek repair ὥσπερ ἄν → ἅπερ ἄν. Its English guard was updated from the audit snapshot to the wave 25 English digest recorded by wave 26. The reviewed translation keeps Diphilus as the subject of both the repeated visits and the inability to see the addressee. It also makes the addressee’s conduct benefit both Palestine and the people he governs, and preserves both names in their answer. The English and repaired Greek reproduce the original audit hashes.

## Replay and rollback

Start from wave 26 at `0cc416cf95a01c38b467add8a792c7578c9b4ad6`. The preparation checks the Discovery packet bytes, all update guards and full old values, all supplied output hashes, the new reference and route, both author identities, and the existing collection count. The new ID and creation time were obtained using SQLite defaults and captured for reproducible replay.

```sh
packet=data/source_maps/import_wave27
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5 --created-at '2026-12-06 11:22:56'
python3 -B "$packet/apply_wave27.py"
```

To roll back the catalogue copy, add `--root PATH --rollback` to the apply command. The rehearsal changed six records on apply and six on rollback, including the derived collection count. Repeats changed zero. Rollback restored the original catalogue fingerprint, queues and SQLite sequence. A stale L15156 prevented the entire transaction, including the insert. Full comparisons across every database table found only the journaled changes.

The scholarly validator reported zero errors, 4,393 warnings and 14 previously reviewed false positives before and after. SQLite integrity and foreign keys passed. The pre-deployment checklist found 673 queued exceptions, zero untracked, zero headers, zero very short translations and zero duplicate groups above two.

## Publication

Content commit `ef90b767fef547e04812c2b0c7ac44ba650dfe8f` passed the Node 22.23.5 production build. The export contains all 18,141 previous directory indexes plus the new Ep. XXIX reader and correspondence index. Each independent backup matched wave 26’s 32,391-file manifest. After rsync, all 32,398 files in each document root matched the verified export. All 16 HTTPS checks returned the expected reader bytes, including the new Ep. XXIX, its neighbors and the collection listing, Augustine 181 and Libanius 969 on each domain. See `deployment.json` for URLs, response digests and backup locations.
