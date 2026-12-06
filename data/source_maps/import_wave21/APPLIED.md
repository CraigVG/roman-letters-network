# Wave 21 — five repairs and the Book XI preface

This release applies all five groups in one database transaction. The base is the wave 20 receipt `64ec89e8ac20149e50e600c68d9d8a4ef252d8a2`. Eight source edits, their old/new hashes and all 17 distinct field guards matched the independent review at Discovery commit `ab84e743338201ed9661f019c8fc6e038fc3ef21`.

| Record | Published change |
|---|---|
| New L18567 | **Variae XI, Preface**, `cassiodorus.11.praef`, route `/letters/cassiodorus/11000/`. Inserted first. The Latin and English match the former L2938 witnesses byte for byte. The general preface, L2539, supplies the non-letter metadata convention, including an empty recipient and no destination. Source, date range, text-specific topics and translation credit follow the displaced Book XI text. |
| Cassiodorus XI.5, L2938 | The audited six-section letter begins *Gaudere vos quidem*. The record links to Ambrosius (691) as in XI.4. The summaries now describe the correct heading and the instructions on grain supply and bread weights. The preface topics moved with its text. |
| Cassiodorus XI.36, L2973 | Removed the incorrect identity link and its Constantinople coordinates and 1,419.1 km distance. The reader names Anatolicus, chancellor of the province of Samnium. |
| Cicero XV.7, L13488 | Published Shuckburgh’s CCXIII text to Gaius Claudius Marcellus as earlier English and registered its exact hash for the Shuckburgh tab. The previously repaired modern English remains intact. |
| Isidore III.54, L17123 | The repaired PG 78 Greek and its English are paired. The closing restores the imperative to change one’s ways and the promise of consolation. |
| Jerome 92, L251 | The modern English is now the full Hilberg-based letter. The §2.3 correction assigns impatience to Origen while the people cry out. Its verified output SHA-256 is `12b93ebfcfb25fa0a0c1b2637767f4a6119c8a448e4bd8fb3ce63c2bb110953c`. |

L18567 occupies the approved numeric slot at the start of Book XI. The prior page is X.35, the next is XI.1, and XI.1 links back to the preface. The Cassiodorus listing places the preface before XI.1. The reader uses the supplied title for its heading and page title. Both listing and previous/next navigation use their existing sort logic.

## Reproduction and safeguards

Prepare from a checkout containing the wave 20 database and wave 21 scripts. The originals and both English witnesses are compared to the journal and to the rendered or indexed text. The exporter checks the navigation links and the new title. To reproduce:

```sh
p=data/source_maps/import_wave21
python3 -B "$p/prepare.py" ~/discovery/directions/017-roman-letters-quality-audit/gross-sweep/leftovers
python3 -B "$p/apply_wave21.py"
python3 -B "$p/verify_export.py" --live
```

For database rollback on a release copy run the apply command with `--root PATH --rollback`. Two preparations yielded the same journal hash. Apply and rollback each changed seven records (five existing letters, one new preface and the collection count). Repeats changed zero. Rollback removed only the inserted row and restored the wave 20 fingerprint, sequence and queues. A deliberately altered L2938 blocked replay. A complete database comparison found exactly the journaled changes.

The scholarly validator returned zero errors and 14 reviewed false positives. Total warnings moved from 4,393 to 4,392. The previous XI.5 and XI.36 name warnings cleared. Jerome 92 adds a length warning because its complete 15,280-character modern English is compared with the 3,204-character earlier synopsis; the catalogue has no Latin for that letter. Step 5 found 673 tracked exceptions and zero untracked, headers, very short translations or duplicate groups above two copies.

## Production

Deployed content `0058c457b7b7c45f996c5e8e44fdab160cb6c3ce` with Node 22.23.5. All 18,140 previous directory indexes survived and the preface added one. Both backups matched all 32,392 wave 20 files. Every one of the 32,393 files in each deployed root matched the new manifest. The 18 live reader and collection responses matched the verified export. The URLs, SHA-256 digests and backup paths are in `deployment.json`.
