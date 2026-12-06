# Wave 25 — Small2 reviewed English and source corrections

The packet contained 67 modern English fields and 28 source repairs. L6395’s full English and Latin replacements await a separate Gemini audit. The release imports 106 English edits in 66 letters and 27 repairs to the original text in 20 of those letters. All initial field guards matched wave 24. Each letter’s changes are in a single guarded SQL update.

L6153 retains “[preferred]” in English. The source packet printed “praeferendum” while its evidence explicitly called the prefix conjectural because both copies clip the line end. The release marks only the supplied prefix, “ei ullatenus [prae]ferendum,” and records the packet spelling alongside it. L16669, L16678, L16780 and L17034 each begin “To the same person.” Each recipient ID matches that of the preceding letter.

Input files match Discovery commit `22745dbcbee64713b4c75ad20922ece975344ff7`. The source packet’s snapshot SHA was `254a4083ad93b317a9bc684d1d8d6429602de24e`. We checked the actual field hashes against wave 24. The journal records unique, disjoint spans, sequential before/after hashes, reviewed English output hashes and the evidence for each source repair. Three Cicero ad familiares records use their canonical reference-ID routes in the browse index. Both the supplied and canonical routes are retained in the journal.

## Replay and rollback

Starting from wave 24 (`434db809117ca026eccd3a52e886e70562b26092`), run the following from the repository root.

```sh
packet=data/source_maps/import_wave25
python3 -B "$packet/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/census5/verify_small2
python3 -B data/source_maps/import_wave15/apply_wave15.py --packet "$packet"
```

Add `--root PATH --rollback` to the apply command to restore a catalogue copy. Two preparations produced the same journal checksum. Rehearsal apply and rollback each changed 66 rows and zero queue files. Repeating either changed zero rows. An altered L6153 Latin field blocked replay. A comparison of all database tables verified exactly 66 changed English fields and 20 changed original-language fields. All old and new values matched the journal, and the entire L6395 row matched wave 24.

SQLite integrity and foreign keys passed. The scholarly validator returned zero errors, 4,392 warnings and 14 previously reviewed false positives before and after. Step 5 found 673 queued exceptions, zero untracked, zero headers, zero very short translations and zero duplicate groups above two.

## Publication

Content commit `53f288311a768bc0c5a45cb84908e3fc73974317` passed the Node 22.23.5 production build. The export retained all 18,141 directory indexes. Each independent backup matched wave 24’s 32,395-file manifest. After rsync, all 32,395 files in each document root matched the verified export. All 134 HTTPS checks returned the expected reader bytes, including all four Isidore headings, Gelasius L6153 and the deferred Innocent L6395 on each domain. See `deployment.json` for URLs, response digests and backup locations.
