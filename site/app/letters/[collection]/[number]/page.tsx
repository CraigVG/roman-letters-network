import Link from 'next/link';
import type { Metadata } from 'next';
import { notFound } from 'next/navigation';
import { existsSync } from 'fs';
import path from 'path';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Badge } from '@/components/ui/Badge';
import { isScholarlySource } from '@/lib/scholarlySources';
import {
  getAllLetterParams,
  getLetterByCollectionAndNumber,
  getCollectionBySlug,
  getAdjacentLetters,
  getRelatedLetters,
  getLetterDisplayNumber,
  getLetterHref,
} from '@/lib/letters';
import { letterJsonLd } from '@/lib/seo';
import { getLetterRevisions } from '@/lib/letter-revisions';
import { formatApproxYear } from '@/lib/date-format';
import { TextProvenance } from '@/components/letters/TextProvenance';
import { RevisionHistory } from '@/components/letters/RevisionHistory';
import { englishWitnessKind, gregoryFragmentReference } from '@/lib/englishWitness';
import { VersionTabs } from './VersionTabs';

interface Props {
  params: Promise<{ collection: string; number: string }>;
}

function prefaceTitle(letter: { ref_id: string | null; quick_summary: string | null }) {
  return letter.ref_id === 'cassiodorus.11.praef' ? letter.quick_summary : null;
}

export function generateStaticParams() {
  return getAllLetterParams();
}

export async function generateMetadata({ params }: Props): Promise<Metadata> {
  const { collection, number } = await params;
  const letter = getLetterByCollectionAndNumber(collection, number);
  if (!letter) return {};

  const sender = letter.sender_name ?? 'Unknown';
  const yearLabel = formatApproxYear(letter.year_approx);
  const yearStr = yearLabel ? ` (${yearLabel})` : '';
  const displayNumber = getLetterDisplayNumber(letter);

  const title = prefaceTitle(letter) ?? (letter.recipient_name
    ? `${sender} to ${letter.recipient_name}${yearStr}`
    : `${sender} - Letter ${displayNumber}${yearStr}`);

  const rawDesc =
    (letter.quick_summary && letter.quick_summary.length <= 200
      ? letter.quick_summary
      : null)
    ?? letter.modern_english
    ?? letter.english_text;

  const description = rawDesc
    ? rawDesc.replace(/\s+/g, ' ').trim().slice(0, 160).replace(/\s\S*$/, '…')
    : `Letter ${displayNumber} from ${sender} in the ${collection.replace(/_/g, ' ')} collection.`;

  // Resolve OG image: prefer letter-specific, fall back to collection, then none
  const ogDir = path.join(process.cwd(), 'public', 'og');
  const letterImg = `${collection}-${number}.png`;
  const collectionImg = `collection-${collection}.png`;
  const ogImage = existsSync(path.join(ogDir, letterImg))
    ? `/og/${letterImg}`
    : existsSync(path.join(ogDir, collectionImg))
    ? `/og/${collectionImg}`
    : undefined;

  return {
    title,
    description,
    openGraph: {
      title: `${title} | Roman Letters`,
      description,
      type: 'article',
      ...(ogImage && {
        images: [{ url: ogImage, width: 1200, height: 630, alt: title }],
      }),
    },
  };
}

export default async function LetterPage({ params }: Props) {
  const { collection: collectionSlug, number } = await params;
  const letter = getLetterByCollectionAndNumber(collectionSlug, number);
  if (!letter) notFound();

  const collection = getCollectionBySlug(collectionSlug);
  if (letter.id === 5438 && letter.source_url === '/letters/symmachus/9014/#symmachus-ix-27') {
    return (
      <article className="max-w-4xl mx-auto px-4 sm:px-6 py-8" data-pagefind-body>
        <h1 className="text-3xl" data-pagefind-meta="title">Symmachus IX.27 to Alexander</h1>
        <p className="mt-4">
          <a className="text-theme-accent underline" href={letter.source_url}>Read IX.27 in the original text on L5425.</a>
          {' '}Seeck marks a gap after <i>qui ob rem</i> on p. 243. The catalogue transcription runs across it.
        </p>
        <h2 className="mt-8 text-xl">Letters formerly printed together on this page</h2>
        <ul className="mt-3 leading-relaxed">
          <li><a href="/letters/symmachus/9026/">IX.67 · end of L5437</a></li>
          {Array.from({ length: 19 }, (_, i) => i + 68).map(n => (
            <li key={n}><a href={`/letters/symmachus/${9000 + n}/`}>IX.{n}</a></li>
          ))}
          <li><a href="/letters/symmachus/9028/">IX.87 · beginning of L5439</a></li>
        </ul>
      </article>
    );
  }
  const adjacent = getAdjacentLetters(collectionSlug, letter.id);
  const related = getRelatedLetters(
    letter.id,
    letter.topics,
    letter.recipient_id,
    letter.year_approx,
  );

  const collectionLabel = collectionSlug.replace(/_/g, ' ');
  const jsonLd = letterJsonLd(letter);
  const topics = letter.topics
    ? letter.topics.split(',').map((t) => t.trim()).filter(Boolean)
    : [];

  const title = prefaceTitle(letter) ?? (letter.quick_summary
    ? `Letter ${getLetterDisplayNumber(letter)}: ${letter.quick_summary}`
    : `Letter ${getLetterDisplayNumber(letter)}`);
  const sourceUrl =
    letter.source_url?.trim() || letter.scan_url?.trim() || collection?.scan_url?.trim() || null;
  const manuscriptUrl = letter.scan_url?.trim() || collection?.scan_url?.trim() || null;
  const manuscriptSourceUrl =
    manuscriptUrl && manuscriptUrl !== sourceUrl ? manuscriptUrl : null;
  const revisions = getLetterRevisions(letter);
  const supplements: Record<number, [string, string]> = {
    6411: ['julian-8-wright-notes.txt', 'W. C. Wright’s notes to Letter 8'],
    7457: ['pliny-7457-appendices.txt', 'Pliny X.3a and X.3b · earlier and modern English'],
    7538: ['pliny-7538-appendices.txt', 'Pliny X.86a and X.86b · earlier and modern English'],
  };
  const supplement = supplements[letter.id];
  const fragmentReference = gregoryFragmentReference(letter.id, letter.latin_text);
  const englishWitness = englishWitnessKind(letter.id, letter.english_text);

  return (
    <div className="max-w-4xl mx-auto px-4 sm:px-6 py-8" data-pagefind-body>
      <script
        type="application/ld+json"
        dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
      />

      {/* Breadcrumbs */}
      <Breadcrumbs
        segments={[
          { label: 'Letters', href: '/letters/' },
          {
            label: collection?.author_name ?? collectionLabel,
            href: `/letters/${collectionSlug}/`,
          },
          { label: `Letter ${getLetterDisplayNumber(letter)}` },
        ]}
      />

      {/* Header */}
      <header className="mt-6">
        <h1
          className="text-2xl sm:text-3xl lg:text-4xl tracking-tight leading-tight"
          style={{ fontFamily: 'var(--font-serif)' }}
          data-pagefind-meta="title"
        >
          {title}
        </h1>

        {/* Metadata bar */}
        <div className="mt-5 flex flex-wrap items-center gap-x-4 gap-y-2 text-sm text-theme-muted">
          {(letter.sender_name || letter.recipient_name) && (
            <span className="flex items-center gap-2">
              <strong className="text-theme-text font-medium">
                {letter.sender_name ?? 'Unknown'}
              </strong>
              <span className="text-theme-accent">{'\u2192'}</span>
              <strong className="text-theme-text font-medium">
                {letter.recipient_name ?? 'Unknown'}
              </strong>
            </span>
          )}
          {letter.year_approx != null && (
            <>
              <span className="text-theme-muted/40">|</span>
              <span className="tabular-nums" style={{ fontVariantNumeric: 'oldstyle-nums' }}>
                {formatApproxYear(letter.year_approx)}
              </span>
            </>
          )}
          <span className="text-theme-muted/40">|</span>
          <span className="capitalize" data-pagefind-filter="collection">{collection?.author_name ?? collectionLabel}</span>
          {letter.origin_place && (
            <>
              <span className="text-theme-muted/40">|</span>
              <span>From {letter.origin_place}</span>
            </>
          )}
          {letter.dest_place && (
            <>
              <span className="text-theme-muted/40">|</span>
              <span>To {letter.dest_place}</span>
            </>
          )}
          {letter.translation_source && (
            <>
              <span className="text-theme-muted/40">|</span>
              {isScholarlySource(letter.translation_source) ? (
                <span className="inline-flex items-center gap-1 text-emerald-700 dark:text-emerald-400">
                  <svg className="w-3 h-3" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M16.704 4.153a.75.75 0 01.143 1.052l-8 10.5a.75.75 0 01-1.127.075l-4.5-4.5a.75.75 0 011.06-1.06l3.894 3.893 7.48-9.817a.75.75 0 011.05-.143z" clipRule="evenodd" />
                  </svg>
                  Human translated
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-amber-700 dark:text-amber-400">
                  <svg className="w-3 h-3" viewBox="0 0 20 20" fill="currentColor">
                    <path fillRule="evenodd" d="M8.485 2.495c.673-1.167 2.357-1.167 3.03 0l6.28 10.875c.673 1.167-.17 2.625-1.516 2.625H3.72c-1.347 0-2.189-1.458-1.515-2.625L8.485 2.495zM10 5a.75.75 0 01.75.75v3.5a.75.75 0 01-1.5 0v-3.5A.75.75 0 0110 5zm0 9a1 1 0 100-2 1 1 0 000 2z" clipRule="evenodd" />
                  </svg>
                  {letter.translation_source === 'project_english_unverified' ? 'Attribution unverified' : 'AI-assisted'}
                </span>
              )}
            </>
          )}
        </div>

        {/* Topic pills */}
        {topics.length > 0 && (
          <div className="mt-4 flex flex-wrap gap-1.5">
            {topics.map((topic) => (
              <Badge key={topic} topic={topic} />
            ))}
          </div>
        )}

        {/* Interesting note */}
        {letter.interesting_note && (
          <div
            className="mt-5 p-4 rounded-r-lg bg-theme-surface text-sm text-theme-muted leading-relaxed"
            style={{ borderLeft: '3px solid var(--color-accent)' }}
          >
            {letter.interesting_note}
          </div>
        )}
      </header>

      {/* Hidden text for Pagefind indexing (client tabs aren't in static HTML) */}
      {letter.modern_english && (
        <div data-pagefind-weight="2" className="hidden">
          {letter.modern_english}
        </div>
      )}
      {letter.english_text && (
        <div data-pagefind-weight="1" className="hidden">
          {letter.english_text}
        </div>
      )}
      {letter.latin_text && (
        <div data-pagefind-weight="1" className="hidden">
          {letter.latin_text}
        </div>
      )}

      {/* Divider between metadata and letter text */}
      <div className="mt-8 mb-8 flex items-center gap-3">
        <span className="h-px flex-1" style={{ backgroundColor: 'var(--color-border)' }} />
        <span className="text-theme-accent text-[10px]">&#9670;</span>
        <span className="h-px flex-1" style={{ backgroundColor: 'var(--color-border)' }} />
      </div>

      {/* Version tabs + letter content */}
      <section>
        <TextProvenance letter={letter} collection={collection} englishWitness={englishWitness} />
        <VersionTabs
          markSymmachusIX27={letter.id === 5425}
          modernEnglish={letter.modern_english}
          english={letter.english_text}
          latin={letter.latin_text}
          sourceUrl={sourceUrl}
          translationSource={letter.translation_source}
          translationUrl={letter.translation_url}
          englishWitness={englishWitness}
        />
        {fragmentReference && (
          <p className="mt-4 text-sm text-theme-muted">
            The Latin attached here contains an incomplete fragment of Gregory XI.33.{' '}
            <a className="text-theme-accent hover:underline" href={fragmentReference}>
              Read Gregory XI.33 in English.
            </a>
          </p>
        )}
        {letter.id === 7206 && englishWitness === 'project' && letter.translation_url && (
          <a className="text-sm text-theme-accent hover:underline" href={letter.translation_url}>
            W. R. W. Stephens’s earlier English at CCEL
          </a>
        )}
        {supplement && (
          <a className="text-sm text-theme-accent hover:underline" href={`/data/${supplement[0]}`}>
            {supplement[1]}
          </a>
        )}
        {letter.id === 7687 && englishWitness === 'project' && (
          <a className="text-sm text-theme-accent hover:underline" href="/data/alcuin-20-browne.txt">
            G. F. Browne’s abridged English translation (1908)
          </a>
        )}
      </section>

      {/* Source links */}
      {(sourceUrl || manuscriptSourceUrl) && (
        <div className="mt-6 flex flex-wrap gap-4 text-sm">
          {sourceUrl && (
            <a
              href={sourceUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="text-theme-accent hover:underline"
            >
              Text source &rarr;
            </a>
          )}
          {manuscriptSourceUrl && (
            <a
              href={manuscriptSourceUrl}
              target="_blank"
              rel="noopener noreferrer"
              className="text-theme-accent hover:underline inline-flex items-center gap-1.5"
            >
              <svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20" fill="currentColor" className="w-4 h-4 shrink-0">
                <path d="M10.75 16.82A7.462 7.462 0 0115 15.5c.71 0 1.396.098 2.046.282A.75.75 0 0018 15.06V3.81a.75.75 0 00-.567-.727A8.967 8.967 0 0015 2.75a8.94 8.94 0 00-4.25 1.065V16.82zM9.25 4.815A8.94 8.94 0 005 2.75a8.967 8.967 0 00-2.433.33A.75.75 0 002 3.81v11.25a.75.75 0 00.954.727A7.462 7.462 0 015 15.5a7.46 7.46 0 014.25 1.32V4.815z" />
              </svg>
              View original manuscript &rarr;
            </a>
          )}
        </div>
      )}

      <RevisionHistory revisions={revisions} />

      {/* Related letters */}
      {related.length > 0 && (
        <section className="mt-16 border-t border-theme pt-8 overflow-hidden">
          <h2
            className="text-lg sm:text-xl tracking-tight"
            style={{ fontFamily: 'var(--font-serif)' }}
          >
            Related Letters
          </h2>
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-2 gap-2">
            {related.filter((r) => r.id !== letter.id).map((r) => (
              <Link
                key={r.id}
                href={getLetterHref(r)}
                className="group block py-3 px-4 rounded-lg border border-theme bg-theme-surface
                  hover:border-[var(--color-accent)] transition-colors overflow-hidden"
              >
                <div className="flex items-baseline justify-between gap-2 text-sm min-w-0">
                  <span className="font-medium group-hover:text-theme-accent transition-colors truncate min-w-0">
                    {r.sender_name ?? 'Unknown'}
                    <span className="text-theme-accent mx-1.5">{'\u2192'}</span>
                    {r.recipient_name ?? 'Unknown'}
                  </span>
                  <span className="shrink-0 text-xs text-theme-muted tabular-nums">
                    {r.year_approx != null && <>{formatApproxYear(r.year_approx)} &middot; </>}
                    <span className="capitalize">{r.collection.replace(/_/g, ' ')}</span> #{getLetterDisplayNumber(r)}
                  </span>
                </div>
                {r.quick_summary && (
                  <p className="mt-1 text-sm text-theme-muted line-clamp-2">
                    {r.quick_summary}
                  </p>
                )}
              </Link>
            ))}
          </div>
        </section>
      )}

      {/* Prev/Next navigation */}
      <nav className="mt-16 border-t border-theme pt-8 pb-4">
        <div className="grid grid-cols-2 sm:grid-cols-3 items-center gap-4">
          {adjacent.prev ? (
            <Link
              href={`/letters/${adjacent.prev.collection}/${adjacent.prev.number}/`}
              className="group flex flex-col items-start gap-1 py-3 px-4 rounded-lg border border-theme
                bg-theme-surface hover:border-[var(--color-accent)] transition-colors"
            >
              <span className="text-xs text-theme-muted group-hover:text-theme-accent transition-colors">&larr; Previous</span>
              <span className="text-sm font-medium text-theme-text group-hover:text-theme-accent transition-colors">
                Letter {adjacent.prev.label ?? adjacent.prev.number}
              </span>
            </Link>
          ) : (
            <span />
          )}
          <div className="hidden sm:block text-center">
            <Link
              href={`/letters/${collectionSlug}/`}
              className="text-sm text-theme-muted hover:text-theme-accent transition-colors"
            >
              All {collection?.author_name ?? collectionLabel}
            </Link>
          </div>
          {adjacent.next ? (
            <Link
              href={`/letters/${adjacent.next.collection}/${adjacent.next.number}/`}
              className="group flex flex-col items-end gap-1 py-3 px-4 rounded-lg border border-theme
                bg-theme-surface hover:border-[var(--color-accent)] transition-colors"
            >
              <span className="text-xs text-theme-muted group-hover:text-theme-accent transition-colors">Next &rarr;</span>
              <span className="text-sm font-medium text-theme-text group-hover:text-theme-accent transition-colors">
                Letter {adjacent.next.label ?? adjacent.next.number}
              </span>
            </Link>
          ) : (
            <span />
          )}
        </div>
        <div className="mt-4 text-center sm:hidden">
          <Link
            href={`/letters/${collectionSlug}/`}
            className="text-sm text-theme-muted hover:text-theme-accent transition-colors"
          >
            All {collection?.author_name ?? collectionLabel}
          </Link>
        </div>
      </nav>
    </div>
  );
}
