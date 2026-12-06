# Wave 17 — Cassiodorus and Basil

The review at Discovery commit `10a6cf88a28ff25b6f251c103f66f29b63b6a289` approved 77 textual corrections and one separate formatting cleanup in 64 letters. The catalogue assigns 46 to Cassiodorus and 18 to Basil. No Julian collection row had an accepted edit. Cassiodorus received 58 textual corrections plus the formatting cleanup. Basil received 19 textual corrections.

The supplied verifier ran against the read-only database of the deployed wave 16 receipt `bbfd5a320390311798b0dc9b9a824d95e32546b5`. Its single hard-coded database selector was redirected in a scratch copy, with all four census files pinned. The 194 findings reproduced exactly, including 68 passes (one formatting artifact), ten revised wordings and 116 rejections. All 192 field guards matched, there were zero drift holds, and every output matched the reviewed packet. The journal also verified the initial and intermediate field hashes before each individual edit.

- Cassiodorus XI.26 (L2963) names Iustus as the appointee. The approved English uses “Justus”.
- Basil 120 and 121 (L932 and L933) name Papas. The previous English inferred identities and titles that the source does not establish.
- Cassiodorus IX.13 (L2890) lost only the two stray characters after the final period.
- Cassiodorus XI.5 (L2938) remains excluded. Its Book XI preface requires a separate source-mapping repair. The complete row matched wave 16.

## Replay

Reproduce the original checks using a worktree containing the wave 16 database and wave 17 scripts. The separate database checkout passed to the review runner must be at the deployed wave 16 commit.

```sh
packet=data/source_maps/import_wave17
python3 -B "$packet/rerun_review.py" ~/discovery ../roman-letters-wave16 /tmp/roman-wave17-review
python3 -B "$packet/prepare.py" ~/discovery /tmp/roman-wave17-review/verify_s3_s5
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
python3 -B data/source_maps/import_wave15/verify_export.py --packet "$packet" --live
```

Use the apply command with `--root PATH --rollback` on a release copy for database rollback. Apply and rollback each changed 64 rows, both repeat operations changed zero, and rollback restored the wave 16 fingerprint and the two queue hashes. A deliberate mutation of L2963 blocked replay. The two journal preparations produced the same digest. The production receipt records independent backups for restoring the document roots.

## Validation

A whole-database comparison found exactly 64 changed modern English fields. Both live readers for all 64 letters and excluded XI.5 matched the wave 16 export before import. SQLite integrity and foreign keys passed. The scholarly validator returned zero errors and 14 reviewed false positives on both runs. Warnings rose from 4,390 to 4,391. The sole new warning is L2973 (XI.36): the approved text names Anatolicus, chancellor of Samnium, while the catalogue recipient is “Anatolius, Constantinopolitan”. The recipient identity needs separate review. Step 5 found 673 tracked exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups above two copies.

## Publication

Content commit `4b11038993bd730fc5765cbe4365c7606ee77ab0` passed the Node 22.23.5 production build. The export retained all 18,140 directory indexes. Each independent backup matched wave 16’s 32,390-file manifest. After rsync, all 32,392 files in each document root matched the verified export. All 130 HTTPS checks returned the expected reader bytes, including the Papas and Justus passages, the IX.13 ending and the excluded XI.5 reader on each domain. See `deployment.json` for URLs, response digests and backup locations.
