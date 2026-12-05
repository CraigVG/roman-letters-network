# Libanius retranslation audit · 5 December 2026

**The specified accuracy gate passes. Hold import of the files as supplied.** I found zero wrong-letter alignments and substantive errors in 4 of the 50 sampled letters (8%, against a limit of 5 letters). A separate check against the full edition found two consecutive lines missing from both the Greek and English of **F515, DB 8263**. This is a wrong passage length within the correct letter. The full-source and completeness requirements therefore fail on the submitted files.

| Stratum | Letters | Close-read | None | Minor | Substantive | Substantive rate |
|---|---:|---:|---:|---:|---:|---:|
| Half 1, F3–377 | 166 | 25 | 17 | 6 | 2 | 8% |
| Half 2, F381–1236 | 165 | 25 | 15 | 8 | 2 | 8% |
| Both | 331 | 50 | 32 | 14 | 4 | 8% |

The four sampled corrections concern F365, F369, F552 and F750. F515 was discovered independently of the draw and contributes no observation to its rate. [corrections.jsonl](corrections.jsonl) contains four English replacements for sampled letters and two restorations for F515, one per field. Claim level **candidate**. This is a local editorial decision. The rates describe the sample.

## Source, identity and completeness

I used the four specified local Eulogikon HTML files, in Förster order, and the Roman Letters SQLite database in read-only mode. [check.py](check.py) uses Python’s standard library and no producer extraction code. Run `python3 check.py` in this directory to reproduce the mechanical checks, input hashes and draw. Run `python3 check.py sample 0 50` to display the independent Greek bodies beside the submitted English. The two translation SHA-256 hashes, in half order, are `e94cd00142c5110dd3f508951db715000bcb70f4bc319858a25a512484fb75f8` and `f0b8f4d3c9ffced66561b65f66e7c7c9d89e6732c57e01fef04f4c478dedd9d4`.

| Check over all 331 | Finding |
|---|---|
| Independent edition | The parser reads the Greek article, keys the heading to its numbered anchor, checks the paragraph reference against that number, and collects prose and individual verse lines in document order. It indexed F1–1544. After Unicode NFC and whitespace normalization, 330 submitted Greek fields match in full, including the heading. All 331 eight-word incipits match the body opening. |
| Target population and DB | The nonempty review entries in the original flag CSV give exactly the submitted 331 distinct (Förster number, current DB ID) pairs. Every ID exists in collection `libanius`, with the expected `letter_number` and canonical `libanius.foerster.ep.N` reference. |
| Duplication and formatting | Zero duplicate Förster numbers, IDs, normalized Greek bodies or normalized English bodies. No English pair shares more than 55% of the shorter text’s distinct five-word sequences. No metadata headers, Greek characters or “Byzantine” in the English. All endings have terminal punctuation, with balanced bracket and parenthesis counts. |
| Length and lacunae | English/source-body character ratios range from 1.042 (F752) to 1.605 (F616). All dotted body lacunae have corresponding English markers. F29 ends at a source break. The dotted headings in F31 and F426 stay out of the English openings. F515 ends normally in both languages despite its internal omission. |
| Opening and closing coverage | I compared the first and last quarter of each English with the corresponding end of its DB translation, using 10–45 words per window. A window without a shared word of at least three letters occurring in at most one sixth of the DB comparison texts prompted a Greek check. Weak openings were F3, F29, F594 and F616. Weak closings were F29 and F674. All six ends retain the source action, including the advice to the young man at the start of F594 and the request for prompt release at the end of F674. |

**F515.** Between the question about every avenue of persuasion and the paragraph beginning “For it seems to me,” Eulogikon has two lines in separate verse elements. They read *τῷ δʼ ἄλληκτόν τε κακόν τε / θυμὸν ἐνὶ στήθεσσι θεοὶ θέσαν εἵνεκα κούρης*. Restore “But the gods set a relentless, cruel anger in his breast for the sake of a girl.” The next sentence identifies the uncle’s little daughter. Both submitted fields jump straight from the question to that sentence. The source markup is visible at lines 621–625 of [the F401–839 file](../../../../../data/006/401-839-swk-gw.html). F35 and F195 do retain their separately marked verse. The sample readings and edge checks can detect other omissions, but only the 50 sampled translations received a full sentence-by-sentence review.

## English alignment

I used two checks. First, I matched English name stems, numbers and translated noun stems against the independent Greek of each target, its two immediate Förster neighbours and the adjacent submitted records. The fixed vocabulary, transliteration and inverse-frequency weighting are in the script. The target outscored every neighbour in 307 records. I inspected the 24 ties or losses against their Greek. Second, I compared each complete new English against all 1,358 available canonical Libanius `modern_english` texts using inverse-document-frequency-weighted word overlap. Its own DB text ranked first for 330. The old English serves as an identity witness and may itself mistranslate Greek.

| Direct-cue exceptions | Distinguishing evidence in target Greek and English |
|---|---|
| F3, 29, 58, 74, 92, 98 | Olympius seeking the same ally again; fragment on composing letters; athlete’s approaching crown; tortoise challenged to a race; equal wealth figured as streams of letters; thunder and calm for Miccalus. |
| F102, 135, 161, 240, 304, 349 | Zenobius at Elusa; Mocimus’s sale and the son’s appeal; women in labor compared with orators; Eustochius traveling without Libanius; father teaching government by example and Magnus’s hopes; ships as training for steering provinces. |
| F447, 484, 551, 564, 616, 669 | Men bringing their city to the recipient; reciprocating Malchus’s regard; an undelivered performance and the supporter who spent his money; servant mislaying the one letter to the addressee; servant who could have stayed one day; Julianus enjoying the friend’s company twice. |
| F753, 769, 774, 777, 781, 807 | Miccalus waiting to speak; papyrus and ink; Salutius and a second law; letter as a second-best voyage; Acacius worth more than twenty thousand mouths; contestants becoming presidents of the games. |

The English-only exception was F29. Its competitor F1226 asks the recipient to help Paeanius. F29 instead reproduces the fragment’s sequence of devotion to eloquence, disclosing oneself, composing letters and the break. F28 counters a correspondent’s excuses for silence. F30 discusses bereavement and a gift compared with Hymettian honey. Neither supplied the F29 English.

## Draw and close readings

I drew before evaluating the English. A single Python `random.Random(20261205)` sampled 25 rows without replacement from half 1 in file order, then 25 from half 2 using the same generator. The tables list all selected numbers, sorted within each half. I read each independent body against the English in sentence order. I used the three earlier audits’ highest-severity-per-letter rule and the Roman Letters translation guide, modern voice guide and Libanius prompt. A changed actor, action, relation, consequence or consequential unsupported resolution is substantive. Local shading, awkward diction and a recoverable ambiguity are minor. “None” means I found no material or local defect worth flagging. The notes identify the evidence that determined each verdict.

### Half 1

| Förster | Verdict | Greek-to-English reading |
|---:|---|---|
| 19 | None | The hearer accuses Libanius of acting like an enemy. Cythera, the two heroes and Anatolius’s looks illustrate selective praise. The material available to the speechwriter, the test of friendship and Januarius’s intervention all survive. |
| 21 | None | Nicentius supplied his leg of the route to Callinicum. Another official owed the onward transport. The proposal keeps the fine while releasing the wrong man, then invokes the Cretan king’s revisions. |
| 22 | None | The garden’s “gold” is beauty, the letter outblooms the fruit, and grapes hung on statues please more than gold vessels. |
| 26 | None | The deaths cause public silence while the pupils still get the same teaching. Both boys spur on their teacher and both are addressed by the verse. |
| 54 | Minor | Marcianus injured his leg just outside his city. “Brings a favor to you” is wooden for doing something to please the recipient. The doctors’ uncertainty and poor outlook survive. |
| 62 | Minor | The three slander reports, transfer of Priscianus and two possible meetings with the emperor are in order. “So-and-so’s prize” supplies a specific object for the deliberately vague τὰ τοῦ δεῖνος. |
| 66 | Minor | Evagrius sends the bearer. “I was in the marketplace” settles an ambiguous ἦν. The contrast between the messenger and αὐτός also allows Evagrius himself to have reached the market first. The promises, bronze statue and lion’s claw are in place. |
| 81 | None | The two poets temper his frankness. Sparta answers the charge of brevity. Julianus sees the consul defer to soldiers and Optatus might follow the same example. |
| 107 | None | Eutherius goes to Armenia. Philagrius is its finest sight, and the new governor is called the finest sight of the Great City in return. |
| 132 | Minor | The two cities supply poetry and rhetoric respectively. εὖ ποιῶν means the addressee sustains his city by benefiting it. “Rightly uphold it” loses that connection. The grant in kind and its conversion into cash follow. |
| 151 | Minor | The bearers ask for acquittal and invite Libanius to help. “Would certainly have escaped” makes the hypothetical outcome sound past while the verdict still lies ahead. Read “would still get off.” |
| 189 | None | Mares progressed from fellow student to teacher. Zeno serves the prefect, and the writer leaves the adverse outcome unspoken. |
| 194 | None | Procopius is alive though dispossessed. The daughter’s house is plundered, and his wronged son can tell the rest. Both proverbial comparisons survive. |
| 221 | Minor | “Earlier governor” is possible, but τὸν πρότερον most directly picks up χρόνον, the earlier period. The calm and strait, exaction for Ursus, old rulings and final warning remain intelligible. |
| 224 | None | Gaudentius reports first the son’s success, then the two dangers and recovery. Romanus corroborates him. The blush follows the question about a husband for the daughter. |
| 235 | None | The father has been seen, the son has not. Marcellinus and Cartius are close to the writer and friends of Spectatus. Their request stays within the law. |
| 241 | None | The wish for heirs moves from Phrygia to the returned couple. Clearchus handles the business. Eustochius can enjoy new speeches even if his host speaks without a written text. |
| 249 | None | The late Spartans explain why the letter is superfluous. The sons can procure favors for others. The father earns praise and the younger boy resembles his uncle. |
| 251 | None | The harassers target Olympius. The mistaken namesake, recent transfer, proportionate assessment and dying mother supply distinct grounds for relief. |
| 311 | None | Hyperechius can visit Seleucia while the writer’s profession keeps him away. Swift delivery for Maximus’s son will shorten the separation. |
| 329 | None | Alexander and Pasion still await assistance. The recipient’s nod committed him. The closing appeal rests on his own advancement through oratory. |
| 331 | None | Spectatus answers the Persian demand for ancestral borders by distinguishing Constantius from his predecessors. The laughter, lion’s skin and king’s repeated head-shake remain. |
| 337 | None | Tiberinus teaches poetry. Archelaus needs protection. The Muses, two cities and author are the three grounds for helping. |
| 365 | Substantive | “Force [favors] even on someone pushing them away” makes the recipient the one exerting pressure. The balanced χαριζόμενον δεομένῳ καὶ διωθούμενον ἀναγκάζοντα describes him granting a request and rebuffing someone who tries to compel him. The printed participles can be regrouped, and the apparatus records a variant infinitive. The parallel syntax favors the latter reading strongly enough to correct the reversal. |
| 369 | Substantive | “More like a private citizen than a wealthy king” changes the axis of comparison. Julian gave away his patrimony when he came to power. εὔπορος applies across both states of life. He was richer before accession. |

### Half 2

| Förster | Verdict | Greek-to-English reading |
|---:|---|---|
| 390 | Minor | The common table in Athens, death on the Cilician journey and appeal for reconciliation are intact. “Surpass in applause” leaves unclear that Chromatius applauded Libanius and supported his standing. |
| 428 | None | The father can afford books. Had he been poor he could have collected from friends. The bowless archer makes the point about study. |
| 429 | None | The malicious report prompts a welcome letter. The fading bloom, goads and Sicilian monsters lead to the final reassurance. |
| 437 | None | Praising his teacher also honors the pupil. Silence allegedly forestalls requests. Writing back would vindicate Clematius’s report. |
| 454 | Minor | The withdrawn stipend, Strategius’s reaction and the interventions for teachers are distinct. “Gone off out of grief” takes οἴχεται as departure, though it can also mean that Julius is dead. The text here gives no destination. |
| 518 | None | Themistius almost converts the council. Remembering earlier days provokes tears. The closing question asks why his visit could not have accompanied a letter. |
| 552 | Substantive | “I will not tolerate being disregarded” shifts the declared object of enforcement to Anatolius’s personal standing. The condition concerns judges or commanders breaking the laws, and the general’s punishment illustrates a breach that did not go unchecked. |
| 570 | None | The fathers’ friendship recurs in their sons. The bearer’s generosity and the other son’s reluctance to accept it receive separate praise. |
| 616 | None | The desire for a reputation contrasts with the desire for speeches. One day’s delay would have sufficed. Libanius sends the speeches anyway to forestall reproach. |
| 631 | None | The arrival before the speech is auspicious. The aged Aristides is partly illegible, Hadrian remains with the recipient, and the writer promises a fair judgment. |
| 655 | Minor | The doves arrive and the gazelle dies. “Our namesake” risks implying both correspondents share the victor’s name. Greek τῷ ὁμωνύμῳ leaves the possessive unstated. Cleon and the prisoners survive. |
| 695 | Minor | “Arrived right at the proper moment” weakens the defense of the speech’s length as appropriate to its occasion. The temple, inscriptions, Pelops, the classroom delivery and prayer remain. |
| 722 | None | Diogenes feigns desertion to Acacius and goes back to his waiting audience. The joke replaces the capture of Babylon, and aid recovering a debt is the requested reward. |
| 750 | Substantive | “Invites anyone who can prove him guilty to impose the harshest penalty” gives the person proving guilt the power to impose sentence. εἴ τις ἐξελέγξειεν is the condition upon which Alexander accepts the maximum penalty. |
| 753 | None | A long letter would silence Miccalus. The short one fulfills the greeting, and the bearer can give the advice orally. |
| 761 | None | Both physicians deserve goodwill. Only one also needs an ally. Athena awaits him at home. |
| 764 | Minor | Julianus’s continuing help and the letters for Theudianus are clear. “Recount his deeds to them” obscures τὰ τοῦδε πρὸς αὐτούς, his dealings with the Phrygians, which a visiting Phrygian would describe to the assembled city. |
| 766 | None | Diophantus inherited the recipient’s qualities through his mother. Practicing oratory will repay the teacher. |
| 773 | None | Visiting the mother goes beyond merely helping her. The two governorships produce two monuments, and the Athenian ban on praising outsiders gives point to the closing wish. |
| 801 | None | The family asks him to attend the mysteries and return. Marriage and children at Athens are the fallback. The close explicitly ranks the options. |
| 803 | None | The addressee foresaw the danger posed by the enemy of cloaked scholars, told Libanius to leave and entrusted him with a secret. Even the emperor hears of this kindness. |
| 822 | None | The movement from the Abydenes to Corinth, Proclus’s success and the joke about how little more a man on the spot could do all agree. |
| 833 | Minor | The twenty days, one month and three months, the separate delivery of money and letter, and the concealed repayment agree. “Take from my property for free” narrows τῶν ἐμῶν, which can include the teacher’s services. The following account of debts is elliptical and admits the supplied verb “owe.” |
| 834 | Minor | The land *in addition to* Tantalus’s wealth and the one-swallow proverb are clear. “Stripping away the ammunition with which those flies … bite” adds a competing image where the Greek simply removes the means of attack. |
| 838 | Minor | Midas, the judge calling on a young advocate, and the pupils gathering around Orpheus agree. “Would take a long speech, an Arabian flute-player” leaves the proverbial comparison unfinished in English. |

## Disposition

Restore both fields of F515 and resolve the four sampled English passages in the staging files before import. A rerun should return 331 full Greek matches and no wrong-letter alignment. On the submitted snapshot, `python3 check.py verify-review` verified the 50 sample IDs, reproduced both severity tallies, located every replacement uniquely, and obtained 331 exact normalized Greek matches after applying the restorations in memory. The existing 50-letter result remains the pre-correction result. The previous surgical audit’s 27.5% concerned a different draw and population, so subtracting its rate from 8% would not measure a paired improvement.
