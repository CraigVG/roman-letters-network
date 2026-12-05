# Roman Letters integrity repair, Phase 1

Baseline commit a0b1bc9, database SHA-256 8e5645d165e025377f4052d019feee0db2b9454c2d81534b731ae9d11191d9da. The supplied audit contains 10,690 candidate issues. The migration changed 5,808 letter rows, 87 person rows, 75 mention rows and two collection metadata rows. It checks the entire logical corpus before and after one transaction. Its backup records the previous and new value of every changed field, every removed mention or person, and every insertion. A second run makes zero changes. The baseline and final databases have exactly the same letter IDs. [Transaction and backup](data/source_maps/integrity_phase1/changes.jsonl)

## Corpus measures

| Measure | Before | After |
|---|---:|---:|
| Letter records | 12,317 | 12,317 |
| Collection metadata records | 70 | 71 |
| Person records | 3,749 | 3,778 |
| Person mentions | 2,108 | 2,033 |
| Modern English bodies | 12,203 | 11,527 |
| Earlier English fields | 3,944 | 3,540 |
| Latin or Greek fields | 10,599 | 10,599 |
| Missing reference IDs | 567 | 5 |
| Point date outside stored range | 47 | 0 |
| Cassiodorus VIII–XII assigned to 522 | 161 | 0 |
| Person labels in the destination field | 628 | 0 |
| Distances with missing coordinates | 408 | 0 |
| Letters with distance estimates | 6,976 | 5,679 |
| Self-links | 83 | 72 |
| Orphan person mentions | 75 | 0 |

## Evidence and decisions

Before editing, each audit class was sampled with seed 20261205 plus the sum of the character code points in its check name. The sample comprised 16 issues for classes with at least 100 candidates, seven for smaller classes, or the entire class when fewer existed. For applied classes, the table lists sampled row IDs and the comparison used to decide the change. Single collection-level issues received complete membership counts. For the supplemental classes, IDs are examples from the complete row comparison. Distinct changed rows overlap across classes.

Verification used the stored edition texts, complete short English fields, provenance, person identities, coordinates and date bounds. The actual static parameter and letter lookup queries decide which URL renders each body. VersionTabs filters on the surviving English fields. The page header reads translation_source, year_approx and location labels. Pagefind receives copies of the surviving texts in the HTML. The browse, person, correspondence and map generators were rerun against the final database.

The dated Cassiodorus books and named cancellarius were compared with Hodgkin’s edition. The Boniface review used Talbot’s numbered texts, offices and reigns, including two inconsistent editorial headings. The published Leo 59 salutation names the institutional recipient. The Direction 014 cases were checked against their stored Latin or published English and the original Direction 014 results. [Hodgkin, The Letters of Cassiodorus](https://www.gutenberg.org/files/18590/18590-h/18590-h.htm) · [Talbot’s Boniface letters](https://sourcebooks.fordham.edu/basis/boniface-letters.asp) · [Leo, Letter 59](https://www.newadvent.org/fathers/3604059.htm)

Geographic corrections use representative points and titles from the official Pleiades CSV. Several audit IDs refer to other places. Comum is 383627, Altinum is 393374, and Vienna in Gaul is 167719. A letter located through a correspondent’s home receives approximate confidence. The coordinate extract credits Pleiades and links to every contributing record. [Pleiades downloads and licensing](https://pleiades.stoa.org/downloads) · [Coordinates and source records](data/source_maps/integrity_phase1/places.csv)

The Atticus importer increments a global number across books. The repaired references use exact Latin body matches within each edition book. Four remaining rows form two pairs with identical texts under different headings. The fifth is under a second Book X anchor numbered 9. The queue identifies all five. Austrasian and Braulio identifiers explicitly name the local project sequence. [Atticus importer](scripts/scrape_atticus.py) · [Latin Library, Atticus X](https://www.thelatinlibrary.com/cicero/att10.shtml)

| Audit check | Candidates | Changed rows | Verification and disposition | Sample IDs |
|---|---:|---|---|---|
| `anomalous_book_number` | 1 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `anomalous_staging_letter_number` | 31 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `carrier_name_placeholder` | 27 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `collection_count_mismatch` | 1 | 1 collections | Counted the surviving Gregory IDs. The collection page reads the stored letter count. | collection:gregory_great |
| `collection_date_range_error` | 3 | 0 | Deferred. The audit warning does not independently establish a replacement date, text or collection range. | — |
| `collection_missing_metadata` | 1 | 1 collections | All 999 Nilus PG79 records join to the same sender. The importer supplies the edition and date bounds. | collection:nilus_ancyra |
| `concatenated_english_text` | 5 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `concatenated_latin_text` | 57 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `correspondence_exposed_by_merge` | 0 | 2 authors, 50 letters | Compared exact self-link ID sets in a trial migration. Reviewed all 50 newly exposed rows against headings, then corrected the relevant end of each exchange. The test rejects any newly self-addressed letter. | 3959, 6316, 6236, 6283, 3960, 6320, 6296, 6233, 6239, 6280, 6188, 6066, 6267, 6272, 6053, 6204 |
| `cross_century_conflated_author` | 389 | 2 authors, 49 letters | Compared person, collection chronology, office and rubric. Corrected or detached verified links. A span across appearances alone cannot determine which occurrence is wrong. | 4228, 395, 747, 2555, 7810, 10246, 9882, 9899, 2985, 9503, 2736, 4287, 7417, 4251, 7342, 6698 |
| `date_approx_outside_bounds` | 47 | 47 letters | Re-read bounds and Relationes headings. Used the point for a singleton range and removed an unsupported point in wider ranges. Two Austrasian rows also had out-of-bounds sequence-derived dates. | 5493, 5447, 5470, 5454, 5490, 5475, 5457 |
| `date_flat_placeholder_anachronistic` | 161 | 161 letters | Books VIII–IX are in Athalaric’s name, X belongs to the successor reigns, and XI–XII to the prefecture. Replaced 522 with conservative editorial bounds and no point estimate. | 2872, 2909, 2958, 2905, 2907, 2950, 2851, 2893, 2995, 2936, 2876, 2940, 2993, 2916, 2984, 2861 |
| `date_outside_collection_span` | 16 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `dest_implausible_collection_default` | 1 | 0 | Deferred. The Athens default gives no individual evidence of where Atticus received these letters. | collection:cicero_atticus |
| `dest_place_is_person_name` | 628 | 628 letters | The destination label ends in (recipient). Removed the inferred point and label, and set confidence to unknown. Checked the independent recipient field. | 5350, 9899, 9026, 3390, 8598, 3310, 2936, 9891, 8709, 9860, 9072, 9515, 9758, 9338, 8999, 3219 |
| `dir014_erratum_1_date` | 1 | 1 letters | Peiper Ep. 41 names Hormisdas. The response is Ep. 42 / Avellana 137. Direction 014 dates the pair to 517. | 3503 |
| `dir014_erratum_2_carrier` | 1 | 1 letters | The Latin of Avellana 137 identifies a presbyter and a deacon. Restored both names and roles, and dated the reply with its letter. | 6047 |
| `dir014_erratum_3_ref_id` | 1 | 1 letters | Avellana 240 is identified in the apparatus. Corrected the reference ID. Local number 108 is the site sequence and local 240 already serves Thiel 140. | 6124 |
| `dir014_erratum_4_date` | 1 | 1 letters | Eugenes and Montanarius identify the Ennodius letter. Recorded the documented 506–508 range. | 3134 |
| `dir014_erratum_5_date_recipient` | 2 | 2 letters | Papal salutation and the diaconal title of Hormisdas bound both letters to 510–514. Linked the contemporary pope and deacon. | 3271, 3272 |
| `dir014_erratum_6_proper_name` | 2 | 2 letters | Compared Beatum sublimem adulescentem and BEATO ... CANCELLARIO with the English and the explicit recipient of Variae XI.10 in Hodgkin. Restored Beatus. | 2947, 3271 |
| `dir014_erratum_7_proper_name` | 1 | 1 letters | Benenatum hominem names Benenatus. Removed the unsupported social rank from the English. | 3085 |
| `dir014_erratum_8_recipient_date` | 1 | 1 letters | NPNF Letter 59 identifies the clergy and people of Constantinople and its date. Used a textual institutional addressee, corrected the endpoint and year. | 777 |
| `dir014_erratum_9_avellana_concat` | 2 | 0 | Verified composite originals in Vigilius Avellana 93 and Gelasius Avellana 81. Both require edition-based separation under the Phase 2 original-text boundary. | 9726, 6010 |
| `distance_after_endpoint_change` | 0 | 1,256 letters | Recomputed distances after endpoint changes or cleared them when an endpoint lacked coordinates. | 461, 8834, 652, 565, 8747, 9085, 9912, 6187, 3539, 9800, 9883, 3154, 6707, 5157, 9874, 733 |
| `distance_km_inconsistent` | 26 | 26 letters | Compared stored values with an independent haversine calculation from the final endpoints. | 9165, 9454, 9206, 9466, 9250, 758, 9249 |
| `distance_km_missing` | 11 | 11 letters | Compared all four endpoint coordinates. Recomputed great-circle distance to 0.1 km when feasible. | 13749, 13751, 13745, 13741, 13743, 13742, 13747 |
| `distance_km_without_coords` | 408 | 408 letters | Verified incomplete coordinates. Removed unsupported distances. | 1020, 6133, 855, 6086, 6010, 6093, 8745, 7092, 7126, 6139, 8579, 2559, 9109, 4597, 5066, 6202 |
| `dup_english_diff_orig` | 4 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `dup_latin_cross_collection` | 6 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `dup_latin_exact` | 43 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `dup_latin_near` | 60 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `dup_modern_english` | 6 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `duplicate_author_entity` | 6 | 8 authors, 444 letters | Consolidated five duplicate pontiffs, including the Rome alias of Hormisdas. Saved complete aliases and updated references. Three Isidore rubrics explicitly name Alexandria. A bare Cyril, bishop, and mixed witnesses cannot justify merging both Isidore entities wholesale. | author:525, author:1489, author:495, author:1488, author:3687, author:3788 |
| `english_text_ocr_junk` | 1 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `english_text_scrape_junk` | 98 | 91 letters | Removed 91 identical Ambrose homepage copies. Seven other candidates include actual English between editorial material, partial passages or neighboring texts. Their recovery requires edition alignment. | 7601, 7634, 7610, 7647, 7657, 7608, 7652 |
| `english_text_title_only_stub` | 313 | 313 letters | Read the complete short strings, including six Chrysostom titles. They have neither an English body nor an original. Removed English prose, badge and teaser. Preserved subject snippets for source matching. | 4094, 4280, 4261, 4582, 4215, 4242, 4368, 4236, 7172, 7166, 4192, 4248, 7198, 4327, 4246, 4089 |
| `fk_violation_people_mentioned` | 75 | 75 people_mentioned | Checked both foreign keys and the parent anti-join. The 75 mentions refer to 51 absent letters. Saved the complete mention rows. | mention 15337, mention 15330, mention 15297, mention 15313, mention 15282, mention 15270, mention 15292 |
| `geocode_inherited_from_bad_author` | 502 | 324 letters | Required a verified city, the same linked person, matching old author coordinates and no conflicting letter place. Superseded inferred points also disappear when an identity is detached. Unresolved geographic inferences are queued. | 268, 7383, 3538, 6579, 3022, 6559, 8195, 7421, 7538, 461, 2915, 7560, 7468, 6199, 8453, 4595 |
| `geocode_mismatch_author` | 53 | 45 authors | Matched named cities to official Pleiades titles and representative points. Deferred regional and mixed labels. Consolidated the Rome alias of Hormisdas. | author:1514, author:321, author:634, author:1218, author:1313, author:287, author:745 |
| `geocode_mismatch_letter` | 2 | 2 letters | Both destination labels say Rome and the coordinates were near Pavia. Replaced with the Pleiades point for Roma. | 5213, 5214 |
| `impossible_book_number` | 8 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `incoming_letter_wrong_sender` | 118 | 20 authors, 86 letters | Compared Avellana, Thiel, PL, CSEL and published English salutations. Corrected verified incoming senders and recipients. Some Hormisdas hits are outgoing. Unidentified people have empty links and source-recovery entries. | 6234, 405, 6209, 6276, 6303, 6134, 6262, 6310, 6080, 6297, 6091, 6277, 9342, 6251, 6320, 3338 |
| `interesting_note_pipeline_debug` | 124 | 121 letters | Removed workflow clauses from 121 Severus notes while preserving the substantive note and Brooks citation. Retained three Libanius textual-provenance notes. | 15231, 15197, 15243, 15245, 15265, 15216, 15173, 15254, 15271, 15248, 15228, 15206, 15274, 15226, 15178, 15244 |
| `interesting_note_topic_dump` | 1058 | 1,058 letters | Verified the complete note consisted of short taxonomy labels. Removed the redundant note and kept its exact contents in the backup. | 1208, 829, 1034, 242, 73, 335, 349, 178, 599, 951, 649, 521, 515, 540, 84, 108 |
| `latin_text_stub_only` | 5 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `letter_all_texts_empty` | 41 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `malformed_author_name` | 7 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `malformed_url` | 154 | 154 letters | Checked the two literal suffixes against the scraper and edition links. Removed the appended PG-volume and Shuckburgh annotations. | 8780, 8778, 8795, 8617, 8748, 8713, 13513, 8652, 8729, 8697, 8599, 8753, 8772, 8784, 13515, 8707 |
| `misaligned_english_shifted` | 82 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `misaligned_english_text` | 1 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `misaligned_latin_subletter` | 7 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `misaligned_latin_vs_english` | 48 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `misaligned_modern_english` | 35 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `modern_english_boilerplate` | 12 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `modern_english_header` | 74 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `modern_english_missing` | 73 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `modern_english_ocr_junk` | 1 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `modern_english_paraphrase_stub` | 162 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `modern_english_third_person_summary` | 65 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `modern_english_unsourced` | 363 | 363 letters | Checked both source columns and their provenance. Withheld modern English and its teaser on 272 empty-source and 91 homepage rows. Queued every record. | 9159, 9463, 9193, 7706, 7683, 7643, 9261, 7613, 7726, 9286, 7711, 7700, 9429, 9438, 7679, 9418 |
| `non_int_letter_number` | 5 | 0 | Rejected. Capo and Zambicari use intentional edition identifiers that resolve to their texts. | 18021, 6738, 18019, 18020, 6737 |
| `non_int_letter_number_unroutable` | 1423 | 1,423 letters | Every exported new-* file contained the Next.js not-found fallback. The static parameter query emitted the local number but the nonnumeric lookup required a route slug or reference ID. Used the already-published local slug. | 17384, 17511, 16849, 17949, 17565, 17771, 16729, 16966, 17380, 17721, 17672, 17370, 16957, 17591, 17476, 17964 |
| `numbering_collision_book_letter` | 9 | 0 | Deferred bibliographic differentiation of subletters. Existing reference-ID routing already supports distinct pages. | 13193, 13171, 14809, 14810, 13406, 13108, 14811 |
| `numbering_gaps` | 10 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `ocr_junk_original` | 5 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `origin_implausible_collection_default` | 1 | 0 | Deferred individual Theodore dates and exile itineraries pending a Fatouros concordance. | collection:theodore_studite |
| `origin_implausible_for_sender_date` | 325 | 44 letters | Corrected 44 Cicero Familiares origins using the Latin Scr. dateline. A provincial origin gets a place label without an invented city point. Inferences from career or flat dates await individual source review. | 14, 15265, 189, 7698, 7536, 177, 15250, 19, 15235, 7472, 12017, 11730, 7459, 13440, 6722, 13459 |
| `quick_summary_contradicts_text` | 201 | 46 letters | Removed individually verified mismatches and repeated canned teasers. Vocabulary overlap alone cannot establish a contradiction. | 8810, 8761, 9340, 8630, 5463, 9736, 8997, 10300, 9090, 5211, 9642, 9148, 5055, 5473, 8784, 7109 |
| `quick_summary_duplicate_boilerplate` | 190 | 190 letters | Removed the repeated Acacian Schism teaser. The page falls back to the letter number. | 6121, 6087, 6286, 6104, 6188, 6094, 6081, 6184, 6270, 6089, 6276, 6190, 6214, 6217, 6264, 6112 |
| `quick_summary_header_boilerplate` | 65 | 65 letters | Removed standalone metadata or source credits from teasers displayed as page titles. | 10681, 10698, 345, 3187, 3202, 3078, 10680 |
| `quick_summary_stale_ocr_or_disclaimer` | 5 | 0 | Deferred. The audit warning does not independently establish a replacement date, text or collection range. | — |
| `recipient_lifetime_violation` | 152 | 61 letters | Required a contradiction with the corpus period or explicit rubric. Reassigned attested people and detached impossible links. Marginal conflicts with approximate dates need edition review. | 9558, 4894, 5027, 1144, 5041, 5029, 15763, 1147, 3028, 13164, 15676, 781, 13162, 3124, 3020, 1145 |
| `ref_id_missing` | 567 | 562 letters | Matched 426 Atticus bodies to book-specific Latin Library anchors and headings. Five conflicting witnesses remain. The other 136 use neighboring collection conventions or explicitly labelled local sequence IDs. | 11783, 12100, 11675, 9276, 11680, 11932, 9225, 12065, 11962, 12144, 11924, 12225, 9183, 12181, 11918, 9258 |
| `ref_id_typo` | 1 | 0 | Same row as Direction 014 erratum 3, corrected under that class. | 6124 |
| `route_collision_numeric` | 494 | 0 | Rejected blanket slug changes. Duplicate numbers have separate reference-ID paths plus a historical numeric choice. The final export comparison includes both. | 13173, 13199, 13825, 13253, 13374, 13905, 13788, 13317, 13469, 13336, 13948, 13326, 13518, 13304, 13247, 13147 |
| `self_addressed_letter` | 83 | 1 authors, 37 letters | Compared both person links with the heading. Corrected outgoing papal addressees, Sedatus and the explicit royal signatories. Court placeholders without surviving source text await recovery. | 9224, 9258, 3339, 9430, 9436, 9228, 9220 |
| `sender_lifetime_violation` | 11 | 1 authors, 3 letters | Restored the proquaestor Lentulus in two letters of 43 BC. Celer is named correctly in Fam. V.1, where AUC 692 gives 62 BC. Ignatius’s chronology and the Libanius edition date require review. | 13747, 13161, 15564, 13744, 13742, 13741, 13745 |
| `sender_missing` | 5 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `sender_wrong_person` | 17 | 8 authors, 17 letters | Read Fordham salutations and dates. Restored Boniface correspondents, including Gregory II, Gregory III and Zacharias. Corrected contradictory 719 and 732 editorial headings. | 6682, 6698, 6703, 6687, 6705, 6677, 6711 |
| `subject_summary_contradicts_modern_english` | 12 | 0 | Preserved opening snippets for collation. The heading-only English fields were withheld under source recovery. Replacement translations await numbered witnesses. | 4246, 4242, 4240, 4248, 4199, 4247, 4245 |
| `subject_summary_ocr_apparatus` | 344 | 59 letters | Removed diagnostic apparatus and OCR debris. Preserved Greek Isidore addressee rubrics and marginal cases where punctuation alone did not establish corruption. | 6201, 8909, 6273, 9085, 8683, 8703, 8993, 8701, 8757, 8801, 8787, 5113, 9686, 8814, 8694, 9074 |
| `subject_summary_scrape_junk` | 1114 | 1,114 letters | Removed New Advent navigation, download promotions and NPNF translation credits from the summary field after reading the literal boilerplate. | 1107, 1031, 249, 8, 735, 727, 215, 742, 117, 209, 1012, 1056, 761, 728, 188, 822 |
| `truncated_english_text` | 13 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `truncated_english_text_cap` | 2 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `truncated_latin_text` | 47 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `truncated_latin_text_cap` | 17 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `truncated_modern_english` | 104 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `truncated_modern_english_cap` | 1 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `url_collision` | 2 | 0 | Outside the verified Phase 1 changes. Retain as an audit lead for individual source or catalog review. | — |
| `wrong_language_or_apparatus_in_original` | 31 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |
| `wrong_text_in_original` | 2 | 0 | Phase 2 candidate. See the individual witness, evidence and edition lead in the queue. Source recovery, collation or translation is required. | — |

## Source recovery

The queue contains 2,797 tasks for 2,397 distinct letter IDs, including all 676 records whose modern English was withheld. A letter can have several problems. Paired witnesses have separate entries where the audit identifies the peer. A source URL is an edition lead. Recovered texts require an independent check of the heading, number, body boundaries and translation alignment. [Phase 2 queue](PHASE2_QUEUE.csv)

The seven additional scrape candidates contain mixed material, including a genuine Boniface letter between editorial notes. Their texts remain available for collation. The withdrawn English on the 676 source-recovery pages remains in the repository backup. Readers see the existing unavailable-translation message.

## Build and validation

Node 22 built all 17,039 static pages, and the production build exited 0. Pagefind indexed 12,378 pages and 432,278 words, compared with 10,955 pages and 417,775 words in the clean baseline build. Next.js emitted the existing multiple-lockfile warning. The road generator reported nine letters without a graph route.

The baseline contained 17,848 index.html paths and the final export contains 17,934. All baseline paths survive. The letter subtree has 13,288 before and 13,289 after, with zero removals. The sorted letter-path list has SHA-256 873d6a504298d05bf2544e0ee037a1831723207e5e27a24523dc718e87b1c8b6 before and 289847e5bfd954f7a8bd008affb949d4dff13e4e8eff5bccb8f814b3764350d1 after. A separate comparison of 12,378 dynamic collection/number pairs found zero changes to the ID reached by previously working routes and 1,423 previously unresolved routes with a body. The bundled baseline list allows future export readback without rebuilding the old branch. [Baseline URL inventory](data/source_maps/integrity_phase1/baseline_paths.txt.gz)

The export verified all 1,423 Isidore new-* pages against their stored Greek and English, and all 676 withheld pages against their empty translation fields and the unavailable-translation message. The Libanius verifier confirmed 839 historical paths, 1,546 canonical browse and sitemap entries, and the complete Greek and English of 26 exported letters. The 59 new historical redirects cover five merged profiles and 54 changed correspondence threads. An old thread with no surviving equivalent leads to a surviving participant or the correspondence index. [Historical redirects](data/source_maps/integrity_phase1/redirects.json)

The integration test starts at the Git baseline, checks the dry run, all 12,317 IDs, every packet value, no newly self-addressed records, SQLite integrity, zero foreign-key violations, idempotence, and refusal on drift. The scholarly validator checked 11,527 translations with 0 errors and 4,657 warnings. The baseline had 12,203 translations, 0 errors and 5,145 warnings. Both Step 5 SQL checks returned 0. Additional checks found zero modern English texts under 50 characters, zero texts longer than 200 characters repeated more than twice and zero unsourced modern English bodies with both source fields empty.

Seven control rows from each affected collection were checked against the baseline metadata and their sender or source reference. Nilus sample IDs were 15581, 16310, 15984, 16205, 15590, 15586, 16218. Gregory sample IDs were 309, 10291, 737, 9844, 318, 314, 9857.

### Fifteen changed pages

Each check read the exported HTML and compared all indexed text blocks with the corresponding database row. The last column gives the particular reader-visible detail that was checked.

| ID | Exported path | Checked detail |
|---:|---|---|
| 7621 | /letters/ambrose_milan/43/ | No translation available |
| 4247 | /letters/theodoret_cyrrhus/39/ | No translation available |
| 9169 | /letters/braulio_zaragoza/14/ | No translation available |
| 16612 | /letters/isidore_pelusium/new-47/ | Isidore of Pelusium |
| 17937 | /letters/isidore_pelusium/new-1372/ | Isidore of Pelusium |
| 777 | /letters/leo_great/59/ | Clergy and people of Constantinople |
| 6018 | /letters/hormisdas/2/ | Anastasius I, Constantinople |
| 6030 | /letters/hormisdas/14/ | Synod of Old Epirus |
| 6091 | /letters/hormisdas/75/ | Empress Euphemia |
| 652 | /letters/gregory_great/9127/ | Columbanus |
| 6718 | /letters/boniface/44/ | Ethelbert II, king of Kent |
| 3271 | /letters/ennodius_pavia/8038/ | Beatus, the exalted young man |
| 3085 | /letters/ennodius_pavia/3017/ | Benenatus, a man |
| 2947 | /letters/cassiodorus/11010/ | Beatus the cancellarius |
| 13135 | /letters/cicero_familiares/cic.fam.3.iii/ | Brundisium |

## Reproduce the local migration and build

Run from the repository root. The integration test obtains the starting database from Git. The dry run writes to an in-memory copy. The final export verifier compares against the compressed list of actual baseline HTML paths bundled with the migration.

```sh
set -e
python3 scripts/test_fix_integrity_phase1.py
python3 scripts/fix_integrity_phase1.py --dry-run
python3 scripts/fix_integrity_phase1.py
python3 scripts/scholarly_validate.py
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english IS NULL AND latin_text IS NOT NULL AND length(latin_text) > 100"
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
(
  cd site
  export PATH=/opt/homebrew/opt/node@22/bin:$PATH
  npm ci
  for data in letters-index viz-data people-data map-data regionalization-data hub-cities; do
    node "scripts/generate-${data}.js"
  done
  node scripts/generate-hero-data.js --arcs-only
  node scripts/generate-road-heatmap.js
  NODE_OPTIONS='--max-old-space-size=8192' npm run build
)
python3 scripts/verify_libanius_export.py
python3 scripts/verify_integrity_phase1_export.py
```

## Orchestrator release commands

The changes and the verified static export are local to the integrity worktree. After release review, the project's deploy commands run from the repository root.

```sh
rsync -avz --delete site/out/ cvg-primary:/var/www/lateromanletters.org/public_html/
rsync -avz --delete site/out/ cvg-primary:/var/www/scholarly.romanletters.org/public_html/
```
