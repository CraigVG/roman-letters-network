# Wave 22 — Theodore the Studite

This import applies 85 reviewed substring replacements to the modern English of 72 letters. The release is based on wave 21 at `3ec488ab65df8abccd44cce4eae86bc5721ca6ba`. The modernizations, review, individual verdicts and structural exclusions were pinned to Discovery commit `e3f26f400db0638fa49e1fd8444425f3cdb99686`.

Each replacement matched the approved wording, complete Greek source hash, initial English field hash, unique original span, and sequential before/after hashes. The review passed 82 findings, supplied five corrected wordings and rejected six. Two of the passed findings on L14552 were deferred. This leaves 80 verbatim passes and five reviewer wordings in the import. There were no drift holds.

- Ep. 284 (L14341) now says the brother set out without the addressee’s knowledge.
- Ep. 492 (L14549) is a retained-text check. The reviewer rejected the proposed negative quotation “not one in the subject” (slice 4, finding 34). The published question retains “that there is one in the subject?”.
- L14552 (Ep. 495 with 496) and L14576 (Ep. 520 with 521) await separation. Neither entire record changed.

A complete database comparison found exactly the 72 journaled modern English fields changed, including every one of the 85 replacements and no Greek changes. Both baseline and updated catalogue passed SQLite integrity and foreign-key checks in the rehearsal. The scholarly validator returned zero errors, 4,392 warnings and 14 previously reviewed false positives before and after. Step 5 found 673 queued missing-translation exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups above two.

## Replay and rollback

In a checkout containing the wave 21 catalogue and the wave 22 packet, run:

```sh
packet=data/source_maps/import_wave22
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5/verify_theo34
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
python3 -B data/source_maps/import_wave15/verify_export.py --packet "$packet" --live
```

For database rollback pass `--root PATH --rollback` to the apply command on a release copy. Two preparations produced identical journal hashes. Rehearsal apply and rollback each changed 72 rows. Repeated operations changed zero. Rollback restored the wave 21 catalogue fingerprint and queue hashes. A deliberate Ep. 284 mutation blocked replay. The publication receipt records the separate prior static backups.

## Publication

Content commit `62e7a6b69d206518efc6d3391886f0fdfefadf5c` passed the Node 22.23.5 production build. The export retained all 18,141 directory indexes. Each independent backup matched wave 21’s 32,393-file manifest. After rsync, all 32,394 files in each document root matched the verified export. All 150 HTTPS checks returned the expected reader bytes, including Ep. 284, Ep. 492 and both structural exclusions on each domain. See `deployment.json` for URLs, response digests and backup locations.
