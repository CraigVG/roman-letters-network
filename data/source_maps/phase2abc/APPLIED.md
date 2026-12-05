# Phase 2A, 2B and 2C text import

The baseline is `f909413`. Run these commands from the repository root.

```sh
python3 -B data/source_maps/phase2abc/apply_phase2abc.py
python3 -B data/source_maps/phase2abc/apply_phase2abc.py --rollback
```

For a rehearsal, pass `--db PATH` to use a private copy. The default journal is the checked-in packet. To reproduce it independently from the baseline, pass an empty existing directory to `--journal-dir`. The importer checks all seven input hashes against AUDIT.md, takes a write lock, fingerprints the baseline catalogues and sequences, and resolves all 119 moves in memory. It checks every affected field before writing and publishes the recovery journal before committing. A second import verifies the recorded after-state. A divergent catalogue requires review. The journal stores old and new fields, all 22 inserted records, and the original letter sequence.

## Editorial decisions

* **2A** supplies both source fields on the 13 shared Cyprian and Theodoret records, with the edition headings, extent, licence and links from the recovery packet. All modern-English decisions come from 2B. The six exclusions and four duplicate holds retain their previous state. L7736 describes the editorial introduction. The corpus also contains parallel Gregory witnesses for L9413 (L736), L9414 (L615) and L9249 (L649).
* **2B** supplies 178 field repairs and 75 retranslation requests. A further 26 field proposals use the 2A witness, and all 18 B/C field collisions use the 2C witness. The latter include the eight expressly superseded moves or replacements and ten shared Greek readings. The rights hold applies to the new earlier-English body on L8578. Ten older Pearse excerpts already present in the database received the audited boundary repairs. The 23 CC0 moderns were withheld. Sixty-eight modern-field preconditions refer to bodies already withdrawn before this branch. Each matches the original hash and null after-state in the earlier quarantine journal.
* **2C** supplies 286 field replacements and 34 canonical references, including two replacements converted to references. The catalogue retains 24 audited readings, labels 22 apparatus records and eight appendix records, and flags 28 empty Symmachus entries. Links from L10662 and L10269 lead to the originals under L9784 and L9812. L405 retains its earlier English witness and links to L9784. Twenty-two edition entries occupy L18526–L18547. The Paulinus appendix entry L18527 credits Pelagius (Pseudo-Paulinus). Three Innocent I proposals remain excluded.
* **Cleanup** is recorded per location in `cleanups.jsonl`. The 62 markers on 19 recoveries use per-letter allowlists. Seven documented split Greek words were rejoined. L7629 retains the Psalm verse number 126. All seven conditional 2C patches were cleaned, including both PL columns 1011 and 1012 in #79. In the decoded new Constitutum the 112 backslashes comprise 104 escaped apostrophes and four doubled backslashes at quotation endings. Those four endings use an apostrophe. The input files preserve the transcription.

## Retranslation and release verification

Use `retranslation_queue.csv` alongside the immutable original `RETRANSLATE_QUEUE.csv`. Each ID has an action, a reason, its modern-text availability, and its prior queue membership. Canonical aliases and editorial material have distinct dispositions. The 136 surviving modern bodies on the queue are available for comparison. Substantive mismatches use the existing null-body, null-provenance and null-teaser convention. An independently matched 2B modern repair supersedes a 2C translation assessment made against the old body.

The literal Step 5 untranslated-with-source query returns 998. Of these, 566 appear in the original quarantine and the other 432 appear in the ABC queue. There are zero outside both queues. The header query returns zero. The scholarly validator checked 10,522 translations, with zero errors and 4,198 warnings.

After regenerating derived data and running the Node 22 build, run the following reader and path checks.

```sh
python3 -B data/source_maps/phase2abc/verify_export.py
```

The baseline inventory records every directory index in the Phase 2D export. The comparison verifies all 18,097 baseline paths, the published text bodies and availability notices on affected pages, the browse index, and canonical links. The Augustine 30 social card uses the collection image after withdrawal of its old teaser.

The Node 22 export contains 18,120 directory indexes. It adds 22 letter pages and one correspondence page. All 936 affected reader pages checked against the database and browse index passed. The 13 Symmachus recoveries and 28 empty catalogue entries had stale translation teasers and provenance even before the import. Their reader and index entries now use the same unavailable state as the earlier quarantine.
