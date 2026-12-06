# Gregory the Great, batch 1 v2

This release starts at wave 3 main `0e8d6c77802a8067b1470e238a617a76870d2310`. It installs 64 of the 70 Gregory translations, with the corresponding MGH Latin used by the translators and the approved audit corrections. The independent audit found zero substantive errors in 36 sampled Gregory letters and zero regressions. Its two-sided 95% Wilson upper bound was 9.64%. The 44 Augustine translations failed their separate gate and were excluded.

L715 restores `ordinari. Si vero nullo tempore` (MGH Epp. 2, 13.7, p. 372). The English removes the uncertainty brackets around “If” and reads “at any time” in the passage about suppressing decrees. Batch ID 10269 is a catalogue reference to L9812. The patch, translation and project credits were applied to L9812, with the existing link preserved on L10269. The New Advent URL formerly in the original-source field on L519 was retained as the earlier translation URL. All earlier English bodies are preserved.

## Holds for the cleanup v2 re-check

The holds were calculated from the submitted translator inputs, including their in-memory punctuation edits, against `batch1/source-fix/cleanup/patches.jsonl`. Six of the eleven drift cases belong to Gregory. Each of the six retains its complete wave 3 database row and its queue entry.

| ID | Reason for hold | Verified edits prepared for the next packet |
|---:|---|---|
| 9674 | Cleanup changes the comma after `retineres` to a period. | `querantur?` → `querantur,` |
| 9753 | Cleanup changes `barbaricum`, `declinare`, and `transmigrare` to `barbarici`, `declinari`, and `transmigrari`. | |
| 9784 | The translation input removed the genuine question mark after `excitavi`. | Retain `excitavi?`. Change `paruerim?` to `paruerim,`. |
| 9796 | The later Latin reads `hac` in place of `hae`. | The held English reads “and there is no reasonable objection to Euplus’s claim.” |
| 9895 | Cleanup removes a colon after `me` and corrects `lesu` to `Iesu`. | Commas after `deliquisse`, `carissime`, and `scietur`. |
| 10295 | Cleanup supplies a period after `exorabit`. | `nudus?` → `nudus,` |

Ten of the sixteen verified stray-question-mark fixes appear in the published Latin, on L519 (two), L603, L9664, L9793 (two), L9794, L9832, L9836 and L10258. The other six are prepared on the held source texts in the journal header. The header's `held` map includes each corrected candidate English and its verified punctuation, plus separate hashes for the source submitted, the source used by the translator, and the later cleanup. The held text still needs the cleanup v2 decisions before release.

## Verification and rollback

Run `python3 -B data/source_maps/import_wave4/apply_wave4.py` from the repository root. It verifies the journal checksum, old field values and catalogue fingerprints, applies one SQLite transaction, checks database and FK integrity, and publishes the two queue files under the writer lock. Repeat apply changes zero rows. Pass `--rollback` to restore both queues and the wave 3 catalogue, then regenerate derived data and rebuild the static site. Use `--root PATH` for an isolated rehearsal using copies of the database and two queues. To regenerate the journal against a wave 3 base, pass the Discovery direction directory to `prepare.py`.

The import removed 64 completed worklist entries from the quarantine queue and 34 from the overlapping Phase 2ABC queue. The rehearsal restored both wave 3 queues byte for byte, replayed successfully with one queue already published, and refused a deliberately altered catalogue. SQL comparison found exactly 64 changed Latin bodies and 64 changed modern English bodies, zero changes to earlier English, and zero changes to Augustine rows.

The full scholarly validator reported zero errors. Warnings increased from 4,236 to 4,282. All 46 additional warnings are the sender/recipient name check. It searches for catalogue names in the modern English prose. For example, L715 addresses Brunichild in the Latin inscription and begins directly with the letter in English. L707 has a separate catalogue discrepancy: the metadata identifies John of Jerusalem, while the Latin inscription names John, subdeacon at Ravenna. Metadata corrections are outside this import. Step 5 returned 905 untranslated originals over 100 characters, all documented in existing queues, and zero prohibited headers.

Build using Node 22, regenerate the letters index, map data and regionalization data, and run the production build. Run `python3 -B data/source_maps/import_wave4/verify_export.py` to verify all 64 rendered Latin/English pairs, credits, six complete held rows, the canonical alias, and historical routes. Add `--live` to check the public and scholarly reader samples against the actual export.

## Production readback

The two domains serve the Node 22.23.5 export of `a4394c3dbc7d10dff78d0eba29c127642cc69df4`. The wave 3 manifest verified both live predecessors and their independent backups before rsync. Every one of the 32,326 deployed files matched the wave 4 SHA-256 manifest on both document roots. All 18,121 reader and catalogue indexes survived. Public HTTPS returned the exact export bytes for 12 routes on each domain, including corrected L715, all six drift holds (including L9796), canonical L9812 and alias L10269. The receipts in `deployment.json` identify each route, digest and rollback directory.
