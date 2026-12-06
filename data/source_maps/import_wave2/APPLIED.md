# Cyprian import wave 2

The journal applies 82 modern translations to the catalogue at `844e695`. It records 276 Latin corrections from the collation and eight further audit hunks on five IDs, including three Latin corrections. L4057 keeps Hartel’s main-text reading with brackets in both texts and the apparatus alternative in the reader note. Each entry preserves its digital edition, licence, print locations for targeted edits, translation model credits and audit corrections. The source for L4041, *Ad Donatum*, is Hartel CSEL 3.1. The other 81 use CSEL 3.2.

Run from the repository root.

```sh
python3 -B data/source_maps/import_wave2/apply_wave2.py
python3 -B scripts/scholarly_validate.py
# After the derived-data rebuild and production export
python3 -B data/source_maps/import_wave2/verify_export.py
```

The importer verifies the journal checksum, before/after catalogue fingerprints, old field values and exact queue contents. It changes 82 letters in one SQLite transaction and removes their 82 Phase 2ABC queue rows. A repeat run verifies the applied state. Use `--rollback` to restore the database and queues, then rebuild derived data and the export. Use `--root PATH` for a rehearsal with a separate copy of the database and both queue CSVs. An interrupted run can be retried after any atomic queue replacement.

The first line of `changes.jsonl.gz` records the hashes of the Discovery inputs, catalogue states and reversible queue deltas. Each subsequent line records one letter. The verifier compares the rendered Latin and modern English, search text for all three witnesses, project credits and browse identities for all 82 letters. It checks the former 18,121 reader and catalogue paths against the captured wave-1 export and reconciles Step 5 exceptions against both queues.
