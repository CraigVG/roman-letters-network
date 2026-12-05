# Libanius legacy retranslation import rehearsal

## Corrections applied to the audited JSONL

| Förster | Row ID | Field | Before | After |
|---|---:|---|---|---|
| F365 | 8115 | english | grant favors readily to someone asking and force them even on someone pushing them away | give readily, granting a favor to someone who asks and turning away someone who tries to force your hand |
| F369 | 8119 | english | and showed yourself more like a private citizen than a wealthy king. | and showed that you had been richer as a private citizen than you were as emperor. |
| F515 | 8263 | greek | ποίαν δὲ οὐκ ἦλθε πειθοῦς ὁδόν; | ποίαν δὲ οὐκ ἦλθε πειθοῦς ὁδόν;<br><br>τῷ δʼ ἄλληκτόν τε κακόν τε<br>θυμὸν ἐνὶ στήθεσσι θεοὶ θέσαν εἵνεκα κούρης. |
| F515 | 8263 | english | what avenue of persuasion did he not try? | what avenue of persuasion did he not try?<br><br>“But the gods set a relentless, cruel anger in his breast for the sake of a girl.” |
| F552 | 8299 | english | I will not tolerate being disregarded. | I will not let the breach pass unnoticed. |
| F750 | 8488 | english | invites anyone who can prove him guilty to impose the harshest penalty on him | asks for the severest penalty if anyone can prove him guilty |

## Corpus audit

Output of `python3 audit/check.py` from the retranslation directory.

```text
input hashes [('1-400-swk-gv.html', 'a01193c23e539ca1c8076589884548b0b911fdd337b16c452f33efbbb1309757'), ('401-839-swk-gw.html', 'be54d2951ce43d65305bfc893efae44618b961e6afb72353243c3a71cfd61cce'), ('840-1112-swk-gx.html', '535015c6cfc8cd8ddde0601bb4ea7c122a7d16ac97888fedb0ee1337d42f56c6'), ('1113-1544-swk-gy.html', '19cc19c36fe8af241caadaa281899f40f254d86fd939a0c4338604bcc11d0ffa'), ('translations.jsonl', '060851763800ab4103bff0baa9872c691b2a786e52f66a42e8b7a728e07ab866'), ('translations.jsonl', '02a054e6973db96e61d4ce8c699d2fbe7a61363a0a1d7623bb93c5ef9cef4209')]
sizes [166, 165] sample [19, 21, 22, 26, 54, 62, 66, 81, 107, 132, 151, 189, 194, 221, 224, 235, 241, 249, 251, 311, 329, 331, 337, 365, 369, 390, 428, 429, 437, 454, 518, 552, 570, 616, 631, 655, 695, 722, 750, 753, 761, 764, 766, 773, 801, 803, 822, 833, 834, 838] source count 1544 old English count 1358
duplicate numbers []
duplicate IDs []
duplicate English []
duplicate Greek bodies []
ratio extremes [(1.0416666666666667, 752), (1.0417457305502846, 148), (1.0520722635494155, 164), (1.05736137667304, 235), (1.058108108108108, 206), (1.0601604278074865, 203)] [(1.4368070953436807, 161), (1.4424778761061947, 800), (1.4635761589403973, 447), (1.4650602409638553, 807), (1.5359628770301623, 477), (1.6047619047619048, 616)]
flags {"closest other old English": [[29, 1226, 0.217, 0.049]]}
target pairs 331 missing [] extra []
bilingual cue ties or losses [(3, 4, 2.7, 2.7), (29, 30, 0.8, 0.8), (58, 60, 0, 0), (74, 75, 6.9, 6.9), (92, 95, 0.8, 0.8), (98, 97, 8.3, 8.3), (102, 101, 4.9, 4.9), (135, 136, 6.4, 7.1), (161, 163, 0, 2.2), (240, 239, 1.5, 2.9), (304, 310, 4.4, 6.1), (349, 350, 4.3, 4.3), (447, 441, 0.7, 2.4), (484, 483, 2.2, 2.4), (551, 552, 2.6, 2.6), (564, 563, 1.5, 1.5), (616, 618, 0, 0), (669, 673, 0.7, 0.7), (753, 752, 5.9, 5.9), (769, 768, 4.4, 4.8), (774, 773, 5.3, 5.3), (777, 776, 7.9, 10.6), (781, 782, 9.7, 10.2), (807, 808, 0.7, 0.7)]
weak opening [3, 29, 594, 616]
weak close [29, 674]
near-duplicate English []
Greek Unicode or metadata flags []
```

All 331 staged Greek texts match the independent edition after NFC and whitespace normalization. The source and incipit checks flagged zero letters. The 331 target pairs match the review CSV exactly. The lexical checks still flag F29 against F1226, 24 bilingual cue ties or losses, four weak openings and two weak closings. These are the same letters reviewed and resolved against the Greek in [AUDIT.md](AUDIT.md). The sample result of 2/25 per half (8%) was measured before the corrections.

## Database rehearsal

Copied the main checkout’s database with SQLite’s backup API from a read-only connection to `/private/tmp/libanius331_dryrun.db`. Ran the following command twice from the retranslation directory.

```sh
python3 import_legacy331.py /private/tmp/libanius331_dryrun.db
```

Both runs printed one status per letter followed by the aggregate count.

```text
Run 1: Matched 331; changed 331; unchanged 0.
Run 2: Matched 331; changed 0; unchanged 331.
```

The SHA-256 of the database file after each run was `49cd5ecdbde3893b6eaa2216051323ea5356e795a2df1371ef2bcae11e8b7026`.

## Persisted readback

| Förster | Row ID | Start of stored modern English (first 20 words) |
|---|---:|---|
| F365 | 8115 | This letter ought to have been praise for what you had done for Honoratus, yet it arrives still carrying an … |
| F369 | 8119 | You have won a double victory—one in arms, the other in eloquence—and a trophy stands for you, one over the … |
| F515 | 8263 | You seem either to be joking in your letter or to be completely in the dark—first, if you think your … |
| F552 | 8299 | A letter has reached us from Italy reporting the drivel of some hollow sophist, your laughter at him, and your … |
| F750 | 8488 | Agroecius and Eusebius are two of my former pupils; having become two noble orators, they are honored by me and … |

An independent column-by-column comparison with the source database found exact modern English for all 331 targets, the staged Greek and Eulogikon source link for F515, and identical values in every other letter outside the intended fields. All 11,986 non-target letters and the other five tables compared equal. SQLite integrity check returned `ok`.

| Column | Rows changed |
|---|---:|
| `interesting_note` | 331 |
| `latin_text` | 1 |
| `modern_english` | 331 |
| `source_url` | 1 |
| `translation_source` | 330 |

The importer follows the `modern_english` and `translation_source=roman_letters_project` convention in Roman Letters commits `a0b1bc9` and `c29481c`. The schema carries model and review provenance in `interesting_note`. The importer appends one paragraph, keeping existing notes and all separately stored English witnesses. Gemini 4 Neon produced both retranslation halves, and OpenAI Codex performed the gate audit. Only F515 received a Greek correction in `corrections.jsonl`. Its `source_url` now credits the Eulogikon transcription actually stored there.

## Refusal and rollback

Four in-memory copies of the original Libanius rows exercised late identity failures at F1236, the final input record. Each raised an error and left the complete fixture identical to its pre-import state.

```text
missing: F1236: expected one Libanius row, found 0
ambiguous: F1236: expected one Libanius row, found 2
wrong ID: F1236: expected ID 6734 and its canonical Förster reference
wrong canonical reference: F1236: expected ID 6734 and its canonical Förster reference
```

Claim level **candidate**. This rehearsal passed on the tested snapshot. The orchestrator owns the branch import after the pending merge.
