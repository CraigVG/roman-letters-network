import { createHash } from 'node:crypto';
import packet from '../../data/source_maps/import_wave6/english_witnesses.json';

export type EnglishWitnessKind = 'project' | 'shuckburgh';

const witnesses: Record<string, { sha256: string; kind: string }> = packet;

export function englishWitnessKind(id: number, text: string | null): EnglishWitnessKind | undefined {
  const entry = witnesses[id];
  if (!entry || !text || createHash('sha256').update(text).digest('hex') !== entry.sha256) return;
  if (entry.kind === 'project' || entry.kind === 'shuckburgh') return entry.kind;
}
