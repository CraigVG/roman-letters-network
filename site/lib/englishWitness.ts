import { createHash } from 'node:crypto';
import wave6 from '../../data/source_maps/import_wave6/english_witnesses.json';
import wave8 from '../../data/source_maps/import_wave8/english_witnesses.json';

import wave10 from '../../data/source_maps/import_wave10/english_witnesses.json';

export type EnglishWitnessKind = 'project' | 'shuckburgh';

const witnesses: Record<string, { sha256: string; kind: string }> = { ...wave6, ...wave8, ...wave10 };

export function englishWitnessKind(id: number, text: string | null): EnglishWitnessKind | undefined {
  const entry = witnesses[id];
  if (!entry || !text || createHash('sha256').update(text).digest('hex') !== entry.sha256) return;
  if (entry.kind === 'project' || entry.kind === 'shuckburgh') return entry.kind;
}
