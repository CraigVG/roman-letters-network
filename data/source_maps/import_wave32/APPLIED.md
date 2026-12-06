# Wave 32 — Ennodius and Chrysostom

The release replaces the modern English of 216 Ennodius letters and Chrysostom's Letter 10 to Olympias. It applies all 309 submitted Ennodius repair records to 188 Latin fields with the reviewed amendments. The transaction updates 405 fields on 217 rows. The Greek witness to Chrysostom and all historical English fields retain their original contents.

## Sources and decisions

Preparation pins Discovery commit `954dae6f67a0e568825a23feb1dfb70ed9d6b3e7`, checks the three verdict files against all six slices, replays the ordered source repairs and verifies the before, intermediate and final hashes. The base is wave 31 receipt `16ee9d5dea95e17d147ef17bf63afb3f6692b3f8`.

- L3024 retains *retinenda* and both apparatus deletions. L3048 reads “for what I owed you.”
- L3147 removes the backslash before *studia*. L3278 reads *uobis* and “God has given you.” The edition review supplied two acceptable Latin hashes. This packet uses the requested pronoun-only variant.
- Five Ennodius English guards, the Latin guard of L3148 and the English guard of L15081 were refreshed against the catalogue. Wave 29's journal accounts for each changed field. L3148's A3 repair uses the deployed Latin as its before-value and retains the reviewed repaired output.
- L3277 preserves wave 29’s imperative as “Shun what has fallen into disrepute.” The permitted refresh includes its paired Latin repair. L3081's historical English SHA in the audit report differs from the submitted packet. The packet, the wave 28 database and wave 29's before-value agree. The deployed guard matches the review.

## Replay and rollback

From a matching checkout, run the command below. Append `--rollback` to restore the wave 31 catalogue.

```sh
python3 -B data/source_maps/import_wave28/apply_wave28.py --packet data/source_maps/import_wave32
```

The rehearsal changed 217 records forward, zero on repeat, 217 in reverse and zero on repeat rollback. A stale source was rejected, and an injected failure updating the final row reversed all earlier writes. An independent comparison covered all tables and sequences. The scholarly validator reported zero errors and 14 reviewed false positives. Warnings rose from 4,390 to 4,468. All 83 new warnings and five cleared warnings came from checking whether the sender or recipient name appears in the English body. The audited wording was preserved.

The export verifier checks every affected reader's rendered and search-index text, the entire prior route inventory and the tracked translation queues. Publication checks compare the full manifests on both servers and the bytes of seven public readers per domain.

## Publication

Content `0ada73b6696e5dba007eb78d6fcb56b63203cfe4` passed the Node 22.23.5 build. Both backups matched the prior 32,440-file export. All 32,441 files in each deployed root matched the new export. All 14 post-deployment HTTP comparisons matched the expected pages. [Publication receipt](deployment.json)
