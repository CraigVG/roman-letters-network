import { createHash } from 'node:crypto';
import wave6 from '../../data/source_maps/import_wave6/english_witnesses.json';
import wave8 from '../../data/source_maps/import_wave8/english_witnesses.json';

import wave10 from '../../data/source_maps/import_wave10/english_witnesses.json';

import wave11 from '../../data/source_maps/import_wave11/english_witnesses.json';
import wave12 from '../../data/source_maps/import_wave12/english_witnesses.json';
import wave21 from '../../data/source_maps/import_wave21/english_witnesses.json';
import gregoryFragment from '../../data/source_maps/import_wave11/gregory_fragment.json';

export function gregoryFragmentReference(id: number, original: string | null): string | undefined {
  if (id === gregoryFragment.source_id && original &&
      createHash('sha256').update(original).digest('hex') === gregoryFragment.source_sha256) {
    return gregoryFragment.target_route;
  }
}

export type EnglishWitnessKind = 'project' | 'shuckburgh';

const witnesses: Record<string, { sha256: string; kind: string }> = { ...wave6, ...wave8, ...wave10, ...wave11, ...wave12, ...wave21 };

export function englishWitnessKind(id: number, text: string | null): EnglishWitnessKind | undefined {
  const entry = witnesses[id];
  if (!entry || !text || createHash('sha256').update(text).digest('hex') !== entry.sha256) return;
  if (entry.kind === 'project' || entry.kind === 'shuckburgh') return entry.kind;
}
