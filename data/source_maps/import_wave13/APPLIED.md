# Symmachus IX.68–86 and the two adjoining letters

The base is the deployed wave 14 receipt `5c60cae09979d3f1130970343c79c289c04bfc27`. The independent reading at Discovery commit `64aff6a2f581658dd1e4d572dc4737e1d25a22ac` passed all 21 bilingual items against Seeck, MGH AA 6.1, pp. 255–260. All twelve guards for L5425, L5437, L5438 and L5439 matched wave 14. Before the import, all four URLs matched the wave 14 export on both domains.

| Catalogue change | Result |
|---|---|
| L18548–L18566 | Nineteen new, separately citable bilingual letters IX.68–86 at numeric routes 9068–9086. The recipient label follows the audited packet, “Unknown (unnamed in Seeck)”. The facsimile and editorial notes accompany each letter, including the lacuna in IX.79 and the tentative dates for IX.74 and IX.81. |
| L5437, route 9026 | Replaced the IX.67 suffix in both languages. The restored final clause ends in *inlumines*. |
| L5439, route 9028 | Replaced the IX.87 Latin opening and inserted the full English letter before IX.88. The optional Latin heading “LXXXVII (LXXXII).” follows the composite’s numbered headings and matches the audited English heading. |
| L5438, route 9027 | Retained the catalogue ID and repointed the old URL as a choice of destinations, following the site's convention for former composites. It links directly to IX.27 to Alexander on L5425 and to each of the 21 formerly joined passages or letters. A note identifies the gap printed after *qui ob rem*. The journal preserves the retired composite. |
| L5425, route 9014 | The reader anchors the paragraph beginning *Silentium circa te meum nullo iure culpabis*. The source and translation remain as previously catalogued. |
| Symmachus collection | 696 records, up from 677. The corpus gained 19 catalogue rows and 18 net bilingual witnesses after retiring the composite. |

The packet has no holds. Unknown dates and recipients have no assigned year or person ID on the nineteen new rows. A four-word incipit check also found *et sancti animi tui* in L5041. That passage continues *fretu nubem*, while IX.80 continues *adfectione et sermonis adsiduitate*. The six-word check found no matching passage outside the retired composite. All nineteen new translations and originals are distinct.

## Replay and rollback

Run `python3 -B data/source_maps/import_wave13/apply_wave13.py` from the release checkout. Add `--root PATH --rollback` to reverse the journal on a copy of the deployed database with both queue files. The journal covers the 19 inserts, three catalogue updates and collection count. The transaction guards the catalogue, both queues and original fields. Rollback restores the sequence. On rehearsal the first apply changed 23 records, repeat apply changed zero, rollback restored the wave 14 fingerprint, repeat rollback changed zero, and an altered L5438 blocked replay. Two journal generations independently returned the digest in `journal.sha256`. Production rollback uses each domain’s own wave 14 document-root backup and the previous release's complete static export.

## Checks

SQLite integrity and foreign keys passed. The scholarly validator returned zero errors, 4,390 warnings and 14 previously reviewed false positives, matching wave 14. Step 5 found 673 tracked exceptions, zero untracked exceptions, zero translation headers, zero very short translations and zero duplicate English groups of more than two. The corpus contains 12,358 records. The independent full read covered all newly supplied translations. Run `python3 -B data/source_maps/import_wave13/verify_export.py --live` after the Node 22 build to verify the rendered witnesses, Pagefind text, browse routes, composite destinations, target anchor and both published copies.

## Publication

Content commit `64ad037d833512ba72cf1ef17e8ca76c5a282aa2` passed the Node 22.23.5 build. All 18,121 prior directory indexes survived, with 19 additional routes. Independent backups for both roots matched all 32,351 wave 14 files. After rsync, each of the 32,393 deployed files in each root matched the export manifest. The 46 HTTPS checks in `deployment.json` returned HTTP 200 and matched the verified HTML byte for byte.
