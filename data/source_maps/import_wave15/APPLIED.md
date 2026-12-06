# Wave 15 — round 4A and 4B English corrections

Base release `6a2fd6436385b6ce7ae4f8b577e299f20dff4b69`. Discovery audit `e7e9d6920331d6a978fd82d8c06cdbbb2d423b3d`.

The import changed 28 modern English fields across eight collections. The first 25 are the canonical, import-ready rows in the audit. All 33 candidate payloads were reconstructed from the deployed English by applying the 45 audited edits at unique anchors, including the overlapping Cassiodorus proposals. The 28 selected rows contain 39 packet edits. The journal records the packet output hash and the final output hash independently. A full database comparison against wave 13 found changes only in the 28 selected fields.

| Collection | Changed catalogue IDs |
|---|---|
| Augustine | 15094, 15099, 15100, 15101, 15105, 15106, 15109, 15111 |
| Basil | 885, 1130 |
| Cassiodorus | 2598 (4B), 2715 (4A) |
| Cicero, *Ad familiares* | 13241, 13513 |
| Isidore of Pelusium | 16684 |
| Jerome | 162, 242, 245, 251, 280, 281, 287 |
| Libanius | 15397, 15399, 15416, 15434, 15440 |
| Theodore the Studite | 14476 |

## Exceptions in the review

- Augustine L15100 received exactly one post-packet edit. The comma after “I now recognize clearly” was removed.
- Jerome L251 received exactly two post-packet edits, “Aelia, Theophilus” and “Macedonius, Aristo,”. The modern English is still an NPNF synopsis pending a full Hilberg translation.
- Basil L885 was re-guarded against wave 13’s modern English SHA-256 `2ef83bb42a9014d31e3e555208769989f7707d17e8a985138934ce344944a3d4`. The three complete sentences containing the round-three substitutions match verbatim in the approved payload and are recorded in the journal. Applying just the two audited residual edits to that live text reproduced the packet hash. The repaired passage thanks God and restores the question about saving the boys from punishment.
- The three rejected bracketed-gloss deletions on Basil L915, L1108 and L1128 were excluded. Isidore L17123 remains held pending PG 78 collation. The alternatives for Cassiodorus L2598 (4A) and L2715 (4B) were excluded.

## Verification and rollback

Run `python3 -B data/source_maps/import_wave15/prepare.py /path/to/gross-sweep` on the wave 13 database to reproduce the journal. The transaction uses the journal SHA-256, original field hashes, catalogue fingerprints and both queue hashes. Apply with `python3 -B data/source_maps/import_wave15/apply_wave15.py`. Use `--root PATH --rollback` on a release copy to reverse it. Two journal generations gave the same checksum. In rehearsal both repeat operations changed zero rows, rollback restored the wave 13 fingerprint, and an altered Basil L885 blocked replay.

Before publication the 28 selected readers and four excluded readers matched wave 13 on both domains. SQLite integrity and foreign keys passed. The scholarly validator returned zero errors, 4,390 warnings and 14 reviewed false positives before and after. Step 5 found 673 documented exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups of more than two. The reader check compares the entire visible modern English and original, plus each indexed witness. Run `python3 -B data/source_maps/import_wave15/verify_export.py --live` for the local and published checks. The receipt lists the two independent wave 13 backups for production rollback.

## Publication

Content commit `a46494861e7b70d497425e6f6c224d113eb54be5` passed the Node 22.23.5 build. The export preserved all 18,140 directory indexes. Both wave 13 backups matched their 32,393-file manifest. All 32,390 files in each published root matched the new manifest. All 64 HTTPS checks matched the verified export. Individual URLs, body digests and backup paths are in `deployment.json`.
