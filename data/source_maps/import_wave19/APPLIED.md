# Wave 19 — Libanius retranslations

This packet imports the 42 audited Libanius letters from Ep. 850–899. All 126 field guards matched the deployed wave 18 catalogue at `cd5f7ececb983ce60426021fd4276cbf54a78ca5`. The audit at Discovery commit `d29155fa53f2b359fd7234ac4273fa72da489274` passed 41 letters and requested one correction. The 41 passing translations match the reviewed UTF-8 text exactly. No letters were held.

## Ep. 889 (L15430)

The approved English replaces exactly one occurrence of the two sentences in the audit. Section 2 now reads “I could name plenty of people who have given that kind of help, and I should like good Brasidas to be among them.”

The original source field contained exactly one `U+03BF U+1F17` sequence, in the same section. Foerster’s reading `οἳ` is `U+03BF U+1F33`. The correction changes one code point. A whole-database comparison found exactly 42 changed modern English fields and this single change to Greek. The journal records the pre-import field guards, the reviewed hashes and the recomputed final source and English hashes.

Ep. 870 (L15411) retains `[the Greek is supplied here]`. Ep. 888 (L15429) retains `[the connecting “and” is supplied]`.

## Validation and rollback

The verifier checked field and output hashes, the three audit files at the pinned commit, the verdict for each ID, and its canonical route. All 42 pre-import readers matched wave 18 on both domains. The scholarly validator reported zero errors and 14 reviewed false positives. Warnings declined from 4,390 to 4,389. Its name-presence warning newly applies to L15419 and cleared on L15413 and L15427. Step 5 found 673 tracked missing-translation exceptions, zero untracked, zero headers, zero very short translations and zero duplicate English groups above two. SQLite integrity and foreign keys passed.

Reproduce the journal in a checkout containing the wave 18 catalogue and the wave 19 scripts:

```sh
packet=data/source_maps/import_wave19
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/round4A/retranslate_libanius
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
python3 -B data/source_maps/import_wave15/verify_export.py --packet "$packet" --live
```

For database rollback use the apply command with `--root PATH --rollback` on a release copy. Two journal preparations gave the same digest. The isolated apply and rollback each changed 42 rows and both repeat operations changed zero. Rollback restored the prior catalogue fingerprint and queue hashes. An intentionally altered Greek source on L15430 blocked replay. The receipt records both independent wave 18 static backups.

## Publication

Content commit `b329b6b0742c52f96610c54775177c0ef48cfbd8` passed the Node 22.23.5 production build. The export retained all 18,140 directory indexes. Each independent backup matched wave 18’s 32,391-file manifest. After rsync, all 32,394 files in each document root matched the verified export. All 84 HTTPS checks returned the expected reader bytes, including the two editorial markers and the corrected English and Greek of Ep. 889 on each domain. See `deployment.json` for URLs, response digests and backup locations.
