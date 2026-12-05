# Phase 2D metadata import

The packet updates 10,404 fields on 2,133 letters in 41 collections and adds 113 people. The base commit is `4803ab0`. The two JSONL inputs and FIXES.md are byte-for-byte copies of the audited v2 sidecars. Their line numbers remain stable for citation.

The importer combines the proposed first defensor and Constantinopolitan deacon into one person before resolving foreign keys. Gregory I's letter to Phocas (L727, MGH XIII.41) identifies the bearer as the former first defensor whom Gregory appointed deacon and sent to the emperor. Patches #567 (L579) and #586 (L735) both resolve to author 3985, later Pope Boniface III. Author 1696, the Corsican defensor, retains his separate record. The two contemporaneous bishops called Ambrosius in the Ruricius and Sidonius collections also retain separate records.

## Apply and reverse

Run from the repository root. Both commands accept `--db PATH` and `--log PATH` for rehearsals on private copies.

```sh
python3 -B data/source_maps/phase2d/apply_phase2d.py
python3 -B data/source_maps/phase2d/rollback_phase2d.py
```

The importer obtains a SQLite write lock, checks all old values, writes authors and letters in one transaction and verifies the new values before commit. The journal records both input hashes, the original author sequence, every inserted author and both sides of each letter update. A matching journal and complete after-state make a repeat import a no-op. Rollback checks the after-state and restores the original sequence. A rehearsal restored the full SQL dump and reproduced the applied dump on reapplication. Deliberate drift in the final field caused both import and rollback to refuse without changing other rows.

## Reader data and release checks

The people, letter, network, timeline, map, hub, road and regionalization datasets follow the regeneration commands in FIXES_PHASE1.md. The map and hub-city generators now respect a reviewed endpoint with missing coordinates. For example, L3 has a contextual origin at Cassiciacum without a vetted point. The generator previously substituted the sender's home. The generated map includes 3,643 letters.

Fifty-one historical correspondence URLs lost their three-letter publication threshold after reattribution. The export restores each as a list of links to its former letters, using the current reader titles. The 290 links come from the pre-import export at the v2 base. Existing Phase 1 redirects can still reach these pages.

The scholarly validator checked 10,621 translations and reported 0 errors and 4,257 warnings. The Step 5 header query returned 0. The untranslated-with-source query returned 579, all the same IDs as at the base and all recorded in the translation quarantine ledger. QUARANTINE.md documents this release exception.

The Node 22 production export contains 18,097 page paths. All 17,934 baseline paths survive. The additions are 113 author profiles and 50 correspondence threads. All 290 historical links resolve, and all ten SQL spot checks agree with the exported letter index and reader titles.
