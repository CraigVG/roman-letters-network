# Import wave 1

Base commit `46528d3`. The journal contains the seven original-text recoveries, three duplicate references, Jovian’s author record, two canonical date corrections and 45 audited project translations. The new translations comprise 16 Symmachus letters and 29 Isidore letters. Six ordered audit replacements are recorded beside the affected entries. The six composite originals were trimmed to the edition passages used for translation. Both sides of every edit are retained.

Run these commands from the repository root.

```sh
python3 -B data/source_maps/import_wave1/apply_wave1.py
python3 -B scripts/scholarly_validate.py
# After rebuilding derived data and the production export
python3 -B data/source_maps/import_wave1/verify_export.py
```

For rollback, pass `--rollback` to the importer. For a rehearsal, `--root PATH` selects a checkout or directory with its own database at `data/roman_letters.db` and copies of both queue CSVs at their repository-relative paths. A repeat apply or rollback verifies the current state. The importer refuses divergent catalogues and queues.

The first JSON line of `changes.jsonl.gz` pins the Discovery input hashes, catalogue and sequence fingerprints, and reversible queue deltas. The remaining lines record one author and 57 letters with before/after values, old-value hashes and editorial evidence. Publication of each queue file is atomic. If the process stops between file publication and database commit, rerun the same command to finish. The seven recovered originals have open retranslation entries. The 45 completed translations have none.

The static verifier compares all 18,120 baseline directory indexes and checks affected readers against SQLite and the browse index. It also checks canonical links, project translation credits, the new person's profile and the Step 5 exceptions against both queues.
