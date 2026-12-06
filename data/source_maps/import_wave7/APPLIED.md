# Wave 7 translations and source corrections

Starting from wave 6 main `380bfb4220204579f3765c2600ce4a1156e5be87`, this release publishes 63 modern English translations. Sixty-two fill empty modern English fields. Isidore L17422 replaces a prior translation and now renders ὕδωρ as water. The full-row comparison against wave 6 found changes only on the 63 audited records. All 131 Jerome catalogue records and every earlier English field matched wave 6.

| Collection | Modern English translations | Original-language fields repaired | Facsimile-verified edits |
|---|---:|---:|---:|
| Symmachus | 30 | 5 | 5 |
| Synesius of Cyrene | 17 | 10 | 18 |
| Isidore of Pelusium | 16 | 5 | 12 |
| Total | 63 | 20 | 35 |

The Gemini translation audit read all 63 letters and found one gross error and zero gross regressions. Before preparing the import, the exact English sentence specified in `audit/corrections.jsonl` was corrected on Isidore L17951. Migne's brackets mark μὴ for deletion. The published question now ends “than that you might be shown to be righteous?” The submitted and published English SHA-256 values and the prescribed replacement are in the row journal. The translation audit assigns claim level `candidate`.

Of the 14 Synesius letters in the fixed translation file, ten have source changes and four retain their verified Greek. The other three translations come from the first file. All 18 edits in the ten Greek source patches match the independently verified old/new pairs, including ἀλῶνται at L6558, rendered “How many people wander because of him?” All 17 earlier English versions remain available under the Published English (Livius) tab. The Synesius source review records minor residual editorial uncertainty, including τούτοι[?ς] at L6490. The Isidore source review checked PG 78 for three letters whose modern Sources Chrétiennes pages were unavailable.

## Replay and checks

From the repository root run `python3 -B data/source_maps/import_wave7/apply_wave7.py`. The operation uses a SQLite transaction, validates catalogue and queue fingerprints, verifies the old-value SHA-256 guards and checks SQLite integrity and foreign keys. A second invocation changed zero rows. Using `--root PATH` in rehearsal, `--rollback` restored the wave 6 catalogue fingerprint and both queues byte for byte. A deliberate change at L17951 caused the replay to refuse the modified database.

The journal was regenerated twice from `retranslate/wave3` against wave 6 with the same digest. Its header records the input file hashes. Each entry records the audited route, submitted and published translation digests, matched source digest and any source patch. The importer matched every proposed source edit to the facsimile review, replayed its unique text anchor, and compared the final source with the text the translator used.

The scholarly validator reported zero errors and 4,339 warnings (wave 6 had 4,306). Of the 33 new warnings, 32 were sender/recipient name matches and one was a hedging-word flag. Step 5 found 751 documented untranslated originals over 100 characters and zero prohibited headers. The release cleared 62 completed entries from the quarantine queue and one from the Phase 2ABC queue.

After building with Node 22, run `python3 -B data/source_maps/import_wave7/verify_export.py` to check the rendered English and original, indexed texts, edition links, AI attribution and catalogue routes. Pass `--live` to compare the sampled HTTPS responses against the verified export. To roll back production, restore each site's independent wave 6 backup listed in the deployment receipt.

## Production readback

Both sites serve the Node 22 export of `bfefccc516766fdedcdd885e01c190eb57bcfc8c`. Before publication, independent backups matched the wave 6 file manifest, and both document roots matched their backups. After rsync, all 32,331 files in each root matched the wave 7 manifest. All 18,121 previous directory indexes remain present. Eight sampled HTTPS routes per domain returned the exact verified page, including the corrected readings at L17951 and L6558, Synesius L6490, L6544 and L6587, Symmachus L5147 and L5222, and the water reading at L17422. See `deployment.json` for URLs, response digests and backup paths.
