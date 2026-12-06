# Wave 16 — Cassiodorus, Augustine, Gregory and Basil

Wave 16 imports 71 reviewed edits in 56 modern English fields from slices 1 and 4. The post-wave-15 release was `5425ed338b0f0f11ef6d80a80a044115012ac249`; the Discovery review and its inputs are pinned at `43afb0d1e68a77db8d5a3cb5f73ba6ca8e9102b6`.

| Collection | Readers | Edits |
|---|---:|---:|
| Cassiodorus, *Variae* | 23 | 30 |
| Augustine | 13 | 16 |
| Gregory the Great | 3 | 4 |
| Basil of Caesarea | 17 | 21 |

## Verifier rerun and scope

The supplied verifier ran against the wave 15 database in read-only mode. Its hard-coded database path was redirected to the deployed worktree. Its source CSVs came from the pinned Discovery commit and its outputs went to a temporary directory. The rerun returned the same 206 individual decisions and the same 56 complete proposed texts, including every ordered edit. Across the two regenerated JSONL files only the snapshot commit changed. All 168 field guards matched. There were zero drift holds. The 135 rejected findings were excluded. The wave 15 and wave 16 IDs have an empty intersection, including L2598, L2715 and L885.

Basil 14 (L826) has three corrections. Its river supports local people with abundant fish. The passage about breezes, flowers and birds now states Basil’s lack of leisure to attend to them. The ending names Tiberina and Alcmaeon at the Echinades. The invented watermills and snail comparison are gone from the modern English.

Only the 56 modern English fields differed in a complete SQLite comparison with wave 15. The journal records exact prior and next values, old witness hashes, output hashes, unique edit anchors, finding numbers and reader routes.

## Replay and rollback

From a worktree at the wave 15 baseline with the wave 16 scripts available, use these commands to regenerate the journal. The database worktree passed to the review rerun must identify the deployed wave 15 commit.

```sh
packet=data/source_maps/import_wave16
python3 -B "$packet/rerun_review.py" ~/discovery ../roman-letters-wave15 /tmp/roman-wave16-review
python3 -B "$packet/prepare.py" ~/discovery /tmp/roman-wave16-review/verify_s1_s4
```

The wave 15 transaction and export checker accept the wave 16 packet directory. Run the following from the release checkout. The optional `--root PATH` selects a separate catalogue or export checkout.

```sh
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet data/source_maps/import_wave16
python3 -B data/source_maps/import_wave15/verify_export.py --packet data/source_maps/import_wave16 --live
```

For database rollback, pass `--rollback` to the apply command on a release copy. Two journal generations matched. In rehearsal apply and rollback changed 56 rows each, both repeat operations changed zero, the wave 15 fingerprint and queue hashes were restored, and an altered L826 blocked the transaction. The production receipt records the independent wave 15 backups of both document roots.

## Validation

Before applying the database changes, all 56 reader URLs on both domains matched wave 15. The scholarly validator returned zero errors, 4,390 warnings and 14 previously reviewed false positives before and after. SQLite integrity and foreign keys passed. Step 5 found 673 known queue exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups of more than two.

## Publication

Content commit `00057e14f1ad90bcfd0b92ebfb1a1f03af90e914` passed the Node 22.23.5 production build. The export retained all 18,140 directory indexes. Each independent backup matched wave 15’s 32,390-file manifest. After rsync, all 32,390 files in each document root matched the verified export. All 112 HTTPS checks returned the expected reader bytes, including the complete Basil 14 text on each domain. See `deployment.json` for URLs, response digests and backup locations.
