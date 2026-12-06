# Wave 20 — Jerome modern English

Forty letters in Jerome’s collection received modern English retranslations. The first audit passed 30 and requested a sentence correction for Ep. 137. The second passed all nine part 3 letters. All 120 original, older English and modern English guards matched wave 19 at `8e7158d91c607e91f2e003c52ac08c804694975c`. No rows were held. The 39 passing texts match their audited output hashes exactly.

## Ep. 137 (L282)

The audit identified Hilberg’s obelus before *amice* in CSEL 56, p. 264, line 23. The JSONL contained exactly one occurrence of the old sentence at the start of the paragraph. The journal records this replacement and the final SHA-256.

**Old:** My friend, we hear that the Lord’s flock and these lambs of his are barely alive, stripped bare by fire, weapons, and persecution, left weak after the slaughter and death of their own people.

**New:** [Text corrupt: “amice”] We hear that the Lord’s flock and these lambs of his are barely alive, stripped bare by fire, weapons, and persecution, left weak after the slaughter and death of their own people.

## Source and catalogue verification

The five input files, both audit reports and both verdict CSVs are pinned to Discovery commit `8e1e1773e16b995532784f7f73c4a0eaca7fa6e5`. Six target letters have Latin in the catalogue. The other 34 use external Hilberg extracts for the translation. The importer verified their source hashes using the supplied line ranges or extracts. All 34 database Latin fields remain SQL NULL. A complete database comparison found changes only in the 40 selected modern English fields.

The previous versions of all 40 readers on both domains matched the wave 19 export byte for byte. The scholarly validator returned zero errors and 14 reviewed false positives. Warnings increased from 4,389 to 4,393. The four new name-presence warnings concern Epp. 5, 9, 17 and 68. Their translated headings differ from the catalogue recipient names. The receipt records the IDs and the validator messages. Step 5 found 673 tracked exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups above two. SQLite integrity and foreign keys passed.

## Replay and rollback

Run these commands from a checkout containing the wave 19 catalogue and the wave 20 scripts. The export verifier runs after the Node 22 build.

```sh
packet=data/source_maps/import_wave20
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/round4A/retranslate_jerome
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
python3 -B data/source_maps/import_wave15/verify_export.py --packet "$packet" --live
```

For database rollback pass `--root PATH --rollback` to the apply command on a release copy. Two preparations gave the same journal hash. Rehearsal apply and rollback each changed 40 rows. Repeated operations changed zero. Rollback restored the wave 19 fingerprint and both queue hashes. An altered English field on L282 blocked replay. The production receipt records the independent backups of the two wave 19 document roots.

## Publication

Content commit `f0e7dd3c0719c2cff29f9aaa19328453d81c03a8` passed the Node 22.23.5 production build. The export retained all 18,140 directory indexes. Each independent backup matched wave 19’s 32,394-file manifest. After rsync, all 32,392 files in each document root matched the verified export. All 80 HTTPS checks returned the expected reader bytes, including Jerome 113, 114, 137 and 146 on each domain. See `deployment.json` for URLs, response digests and backup locations.
