# Roman Letters

## Project Overview

**Live site: https://romanletters.org**
**Scholarly subdomain: https://scholarly.romanletters.org**
**GitHub: https://github.com/CraigVG/roman-letters-network**

8,112 letters from the late ancient world (100-800 AD) with modern English translations, original Latin/Greek texts, source provenance, correction workflows, and interactive network and geographic visualizations. Inspired by Patrick Wyman's USC dissertation "Letters, Mobility, and the Fall of the Roman Empire" (2016).

## Tech Stack

- **Site**: Next.js 15 + TypeScript + Tailwind CSS v4 (static export, 9,000+ routes)
- **Database**: SQLite at `data/roman_letters.db` (62MB, read at build time via better-sqlite3)
- **Visualizations**: D3.js (force-directed network graph, geographic map timelapse, regionalization chart)
- **Map tiles**: DARE (Digital Atlas of the Roman Empire) historical tiles
- **Search**: Pagefind (WASM, client-side, 500K+ words indexed)

## Project Structure

```
roman-letters-network/
├── site/                          # Next.js application
│   ├── app/                       # App Router pages
│   │   ├── page.tsx               # Home (scrollytelling + collections)
│   │   ├── letters/               # Letter browse + individual pages
│   │   │   └── [collection]/[number]/
│   │   │       ├── page.tsx       # Individual letter page
│   │   │       └── VersionTabs.tsx # Translation tabs + source badges
│   │   ├── authors/               # Author profiles
│   │   ├── correspondence/        # Thread views
│   │   ├── thesis/                # "The Shrinking World" analysis
│   │   ├── map/                   # Geographic timelapse
│   │   ├── network/               # Force-directed graph
│   │   └── about/                 # Project info, sources, corrections workflow
│   ├── components/                # React components
│   │   ├── home/                  # Scrollytelling (FallOfRomeStory)
│   │   ├── letters/               # LetterText, VersionTabs, TopicPills
│   │   ├── viz/                   # D3 visualizations
│   │   ├── layout/                # Header, Footer, ThemeToggle, ScholarlyModeContext
│   │   ├── search/                # Pagefind SearchDialog
│   │   └── ui/                    # Badge, Pagination
│   ├── lib/                       # Data access (db.ts, letters.ts, authors.ts, seo.ts)
│   ├── public/data/               # Pre-generated JSON for visualizations
│   └── scripts/                   # Build scripts (sitemap, viz data, hub cities)
├── data/
│   ├── roman_letters.db           # SQLite database (all letter data)
│   ├── author_prompts.json        # Author-specific voice/style profiles (60 collections)
│   ├── translation_guide.md       # 44KB guide on late antique epistolary conventions
│   ├── modern_voice_guide.md      # Translation quality guidelines (updated: no headers)
│   ├── benchmark_results/         # Translation quality benchmark scores
│   └── NEXT_PHASE_OCR.md          # Future: OCR Greek letter collections
├── scripts/                       # Python data scripts (scrapers, importers, translators, validation)
│   ├── scholarly_translate.py     # ★ Current translation pipeline (scholarly quality)
│   ├── scholarly_validate.py      # ★ Post-translation quality checks
│   ├── benchmark_translations.py  # ★ Blind comparison scoring system
│   ├── audit_translation_quality.py # Quality audit (Latin contamination, OCR artifacts)
│   ├── strip_ai_headers.py        # Strip From:/To:/Date:/Context: headers
│   ├── clean_english_text.py      # Strip New Advent ads from english_text
│   ├── translate_modern.py        # OLD translation pipeline (DO NOT USE — produces paraphrases)
│   └── [other scripts]            # Scrapers, batch translators, data enrichment
├── schema.sql                     # Database schema
├── Dockerfile                     # Docker build (outdated — use rsync deploy)
└── deploy.sh                      # Cloud Run deploy (outdated — use rsync deploy)
```

## Database

**File**: `data/roman_letters.db` (SQLite, 62MB)

### Stats

| Metric | Value |
|--------|-------|
| Total letters | 8,112 |
| Collections | 60 |
| With modern English translation | 7,060 (87.0%) |
| With 19th-century English | 3,558 |
| First-ever English translations | 3,123 |
| With Latin/Greek original | 6,155 |
| Source links available | 7,839 |
| People (authors table) | 1,888 |
| Letters with distance data | 5,751 |
| Letters with carrier mentions | 460 |

### Key Tables

**letters** — main table (8,112 rows):
- `id`, `collection`, `letter_number`, `ref_id`
- `sender_id`, `recipient_id` (FK to `authors`)
- `year_approx`, `year_min`, `year_max`
- `origin_place`, `origin_lat`, `origin_lon`, `dest_place`, `dest_lat`, `dest_lon`
- `latin_text` — original Latin or Greek text
- `english_text` — 19th-century scholarly English translation (when available)
- `modern_english` — modern English translation (AI-assisted unless translation_source says otherwise)
- `translation_source` — provenance of the translation (see below)
- `quick_summary`, `interesting_note`, `topics`
- `distance_km`, `origin_confidence`, `dest_confidence`
- `carrier_name`, `carrier_role`, `carrier_mentioned`

**authors** — people (1,888 rows):
- `id`, `name`, `name_latin`, `birth_year`, `death_year`
- `role`, `location`, `lat`, `lon`, `notes`

**collections** — collection metadata

### Translation Sources

| Source | Count | Type |
|--------|-------|------|
| `existing_newadvent` | 1,645 | Human (NPNF/ANF via New Advent) |
| `ai_translated` | 1,176 | AI (Claude) |
| `none` / NULL | 2,250 | Mixed (older pipeline, source not tracked) |
| `seeck_ocr_ia` | 677 | AI from OCR Latin (Seeck/Internet Archive) |
| `pg78_ocr` | 576 | AI from OCR Greek (Patrologia Graeca 78) |
| `existing_attalus` | 365 | Human (Attalus.org) |
| `gutenberg_winstedt` | 304 | Human (Project Gutenberg / Winstedt) |
| `existing_haines` | 207 | Human (Haines public-domain edition) |
| `existing` | 197 | Human public-domain source |
| `existing_livius` | 159 | Human (Livius.org) |
| `latin_only` | 146 | Has Latin, no English translation |
| `Gummere (Loeb Classical Library, 1917-25)` | 124 | Human (Loeb Classical Library) |
| `existing_tertullian` | 99 | Human (Tertullian Project) |
| `existing_rogerpearse` | 54 | Human (Roger Pearse) |
| `existing_fordham` | 48 | Human (Fordham Sourcebook) |
| `pending` / `needs_translation` | 80 | Awaiting translation |
| `existing_celt` | 5 | Human (CELT) |

## Translation Quality System

### Current Pipeline

**ALWAYS use `scripts/scholarly_translate.py`** for new translations. NEVER use the old `scripts/translate_modern.py` — it produces paraphrases, not translations.

The scholarly pipeline emphasizes FIDELITY over readability:
- Preserves exact person/number from source (no "we"→"I" shifts)
- Preserves specific vocabulary (no softening "danger of betrayal"→"feels like a betrayal")
- Preserves sentence order (no rearranging for "flow")
- No metadata headers (no "From:/To:/Date:/Context:" blocks)
- Author-specific voice profiles in `data/author_prompts.json`

### Quality Benchmark

50-letter blind comparison system in `scripts/benchmark_translations.py`:
- Scores on 5 dimensions (semantic fidelity, vocabulary precision, structural fidelity, register/voice, naturalness)
- Baseline (old prompts): 3.54/5.0
- Current (scholarly prompts): 4.38/5.0
- Human reference: 4.14/5.0
- Pass threshold: 4.0

### Validation

`scripts/scholarly_validate.py` checks for:
- AI metadata headers (From:/To: blocks)
- Length ratio anomalies (translation < 20% of source = likely paraphrase)
- Template/duplicate detection
- Vocabulary softening patterns
- Placeholder text
- Untranslated Greek/Latin

### Translation Source Labels (UI)

Every letter page shows a colored badge:
- **Green** (checkmark): "Human translation" + source name — for known public-domain translation sources
- **Amber** (warning): "AI-assisted translation" + disclaimer — for all other sources

Defined in `VersionTabs.tsx` (`SCHOLARLY_SOURCES` set) and `page.tsx` (header metadata).

### Scholarly Mode

Toggle in header hides all AI translations, shows only pre-existing scholarly sources + Latin/Greek originals.
- URL param: `?scholarly=true`
- Context: `ScholarlyModeContext.tsx`
- `SCHOLARLY_SOURCES` set defines which `translation_source` values are considered scholarly

## Key Features

- **Individual letter pages** with modern English (primary), 19th-century English, Latin/Greek original where available, provenance, correction links, and revision history
- **Translation source badges** (green=human, amber=AI) on every letter
- **"The Shrinking World" thesis page** with D3 regionalization chart
- **"Fall of Rome in Letters"** scrollytelling on home page (8 chapters)
- **Wyman Mode** toggle on map/network (filters to Latin West, 380-630 AD)
- **Scholarly Mode** toggle (hides AI translations)
- **Hub city profiles** (15 cities with per-decade connectivity)
- **Pagefind search** (Cmd+K, 500K+ words)
- **Light/dark theme** toggle

## Build & Deploy

```bash
# Development
cd site && npm run dev

# Node 22 is required: node_modules/better-sqlite3 is compiled for Node 22 (NODE_MODULE_VERSION 127);
# Homebrew's default node 26 fails with ERR_DLOPEN_FAILED. Use: export PATH=/opt/homebrew/opt/node@22/bin:$PATH
# Production build (generates 9,000+ routes)
cd site
NODE_OPTIONS='--max-old-space-size=8192' npm run build

```

**Server**: `cvg-primary` (SSH alias, production server)
**Web server**: Apache with Let's Encrypt SSL
**Primary domain**: `romanletters.org` → DocumentRoot `/var/www/lateromanletters.org/public_html/`
**Scholarly subdomain**: `scholarly.romanletters.org` → DocumentRoot `/var/www/scholarly.romanletters.org/public_html/`
**Note**: Directory name `lateromanletters.org` is a legacy artifact — the domain is `romanletters.org`.

The SQLite DB is read-only at build time. No runtime database needed. The `deploy.sh` and `Dockerfile` are outdated — use rsync.

### Production publication and backup retention

1. Before publishing, take and verify one full backup of each live root against the previous export manifest. Use the release lock on `cvg-primary` at `/tmp/romanletters-static-release.lock` and the sibling name `public_html.bak-wave<N>[-<addendum>]-<base-sha>`.
2. Publish the staged export to both roots with rsync under the same lock. Verify both file manifests and compare sample HTTPS reader bytes with the export on both domains. Save the successful checks, backup paths and prior manifest in the wave’s `deployment.json` as in wave 32.
3. Finish **every successful deployment** from the repository root with the following command. Set `receipt` to that release’s actual receipt path. The helper keeps the newest two verified backups per site in receipt order, including the just-created copy. It rechecks both live sites, lists every candidate and its allocated size, prunes older receipt-backed directories under the release lock, and reports the remaining free space.

```bash
python3 scripts/prune_deploy_backups.py "$receipt" --apply
```

Omit `--apply` for a read-only inventory. To execute exactly a previously printed plan, pass its token with `--expect-plan`. An unfamiliar backup, a changed live reader, or a superseded receipt stops cleanup for inspection. A failed deployment keeps its backups.

## Important Rules

- **Never use the word "Byzantine"** — the Eastern Roman Empire was the Roman Empire
- **Never use `translate_modern.py`** for new translations — use `scholarly_translate.py`
- **Never use Gemini 2 Flash** — always use `gemini-3-flash-preview` or newer for any Gemini API calls
- Modern translations are AI-assisted (Claude) and labeled as such on the site
- Location confidence: `strong` (historically established), `approximate` (inferred), `unknown` (default assigned)
- Translation quality benchmark target: average ≥ 4.0 on the 5-dimension rubric

## Adding New Letters: Required Pipeline

When adding new letters or re-translating existing ones, follow this pipeline EXACTLY. These rules exist because every error type listed below has actually happened and been published to the live site.

### Step 1: Source Text Validation

Before translating, verify the source text is correct:

- [ ] **Source exists**: `latin_text IS NOT NULL AND length(latin_text) > 50` — never translate from nothing
- [ ] **Source is for THIS letter**: check the EPISTOLA number in the Latin header matches `letter_number` in the DB
- [ ] **Source is not concatenated**: if `length(latin_text) > 15000`, check for multiple EPISTOLA headers — the field may contain several letters. Only translate the first one.
- [ ] **Source is the right language**: Greek text should contain Greek characters (U+0370-03FF), not garbled Latin
- [ ] **No duplicate records**: check `SELECT COUNT(*) FROM letters WHERE latin_text = '<this text>'` — should be 1
- [ ] **No staging entries**: letter_number should be reasonable (< 50000)

**Why**: We found 90 Symmachus letters translated from no source, 1 Gregory IX record from the wrong century, 34 Gregory duplicates, 99 Augustine staging entries, and garbled Isidore OCR.

### Step 2: Translation Rules

Use `scripts/scholarly_translate.py` or Claude Code subagents with these rules:

- [ ] **Output ONLY the translated text** — no "From:", "To:", "Date:", "Context:" headers
- [ ] **Preserve person/number** — Latin "rogamus" (we ask) → "we ask", never "I ask"
- [ ] **Preserve specific vocabulary** — no softening ("danger of betrayal" not "feels like a betrayal")
- [ ] **Preserve sentence order** — do not rearrange for "flow"
- [ ] **Mention the same names as the source** — if Latin says "Paulino", English must mention Paulinus
- [ ] **Discuss the same topic as the source** — if Latin discusses baptism, English must discuss baptism
- [ ] **Proportional length** — translation should be at least 25% of source length (excluding editorial apparatus)
- [ ] **Unique content** — every translation must be different. Never reuse templates.
- [ ] **Author voice** — use the profile from `data/author_prompts.json` for the collection

**Why**: We found 3,026 letters with AI headers, 191 Isidore template duplicates, 344 paraphrases at <10% length ratio, and ~217 fabricated translations where the English discussed completely different topics than the source.

### Step 3: Post-Translation Verification (MANDATORY)

After translating, run these checks BEFORE committing to the database:

```bash
# 1. No headers
python3 -c "import sqlite3; c=sqlite3.connect('data/roman_letters.db'); print(c.execute(\"SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%'\").fetchone()[0], 'headers')"

# 2. No duplicates (>2 copies of same text)
python3 -c "import sqlite3; c=sqlite3.connect('data/roman_letters.db'); print(c.execute('SELECT COUNT(*) FROM (SELECT modern_english, COUNT(*) as cnt FROM letters WHERE modern_english IS NOT NULL AND length(modern_english)>200 GROUP BY modern_english HAVING cnt>2)').fetchone()[0], 'duplicates')"

# 3. No very short translations
python3 -c "import sqlite3; c=sqlite3.connect('data/roman_letters.db'); print(c.execute('SELECT COUNT(*) FROM letters WHERE modern_english IS NOT NULL AND length(modern_english)<50').fetchone()[0], 'very short')"

# 4. Run full validation
python3 scripts/scholarly_validate.py

# 5. Spot-check: verify names match between source and translation
python3 -c "
import sqlite3, re
conn = sqlite3.connect('data/roman_letters.db')
cur = conn.cursor()
cur.execute('SELECT id, collection, letter_number, substr(latin_text,1,300), substr(modern_english,1,300) FROM letters WHERE modern_english IS NOT NULL AND latin_text IS NOT NULL ORDER BY RANDOM() LIMIT 10')
for row in cur.fetchall():
    print(f'{row[1]}/{row[2]}: Latin={row[3][:60]}... | Eng={row[4][:60]}...')
"
```

- [ ] All 5 checks pass with 0 issues
- [ ] Spot-check shows names and topics match between source and translation
- [ ] For batch translations (>10 letters): run a verification agent to check ALL new translations

**Why**: Every round of verification found more fabrications — sampling alone is insufficient. In our audit, the fabrication rate was ~4% even after multiple fix rounds, only reaching near-zero after full collection scans of all 5,162 letters with source text.

### Step 4: Batch Translation Safety

When translating in batches (subagents processing multiple letters):

- [ ] **Partition by collection** — never mix collections in one batch (prevents cross-contamination)
- [ ] **Verify alignment after batch save** — check that letter N's translation matches letter N's source, not letter N+1's source (off-by-one errors caused contiguous fabrication blocks in Libanius and Augustine)
- [ ] **Check for contiguous failures** — if 3+ consecutive letters have wrong content, the batch save was misaligned
- [ ] **Save incrementally** — commit every 10-25 translations, not all at once
- [ ] **Never save a translation without reading the source first** — the most common fabrication pattern was AI generating plausible content from the letter number alone without reading the actual Latin/Greek

**Why**: Libanius had 55 fabrications in two contiguous blocks (letters 195-225 and 266-324) caused by batch alignment errors. Augustine had 15 misaligned translations from the same issue.

### Step 5: Pre-Deploy Checklist

Before rebuilding and deploying the site:

```bash
# Full validation
python3 scripts/scholarly_validate.py
# Must show: ERRORS: 0

# Check no NULLs with available source
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english IS NULL AND latin_text IS NOT NULL AND length(latin_text) > 100"
# Must be 0 (except 90 Symmachus with no source)

# Check no headers
sqlite3 data/roman_letters.db "SELECT COUNT(*) FROM letters WHERE modern_english LIKE 'From:%' OR modern_english LIKE '**From:**%'"
# Must be 0

# Build
cd site && NODE_OPTIONS='--max-old-space-size=8192' npm run build

```

After the build, follow [Production publication and backup retention](#production-publication-and-backup-retention) through the final retention check.

## Known Data Issues

- **90 Symmachus letters** have no Latin source text and no translation (Book 10 + scattered fragments — source doesn't exist)
- **Gregory the Great**: 14 records have multi-letter concatenation in `latin_text` (documented in `data/benchmark_results/gregory_data_issues.txt`); 1 record (id=1155) contains Decretals of Gregory IX (wrong text)
- **Gregory the Great**: 34 duplicate `latin_text` pairs from overlapping PL77 book numbering
- **Isidore of Pelusium**: Greek OCR from Patrologia Graeca vol. 78 is often garbled; planned Gemini vision OCR pipeline to re-OCR from page images
- Translation source labeling is incomplete — 2,285 letters have `none`/NULL source (older pipeline didn't track this)

## Next Steps

- **Gemini OCR pipeline**: Use Gemini vision to properly OCR Patrologia Graeca page images for cleaner Greek source text (Isidore, and potentially Nilus/Chrysostom for 3,000+ new letters)
- **ORBIS-style route visualization**: Roman roads instead of straight-line arcs on the map
- **Political borders overlay**: Animated borders on the map timelapse
- See `data/NEXT_PHASE_OCR.md` for details
