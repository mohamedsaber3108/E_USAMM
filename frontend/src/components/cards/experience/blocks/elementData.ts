import type { Lang, SceneBeat } from '../types';

/**
 * Safe readers for the Element Kit v2 blocks (RQ-028). Everything comes from beat.data as plain text and numbers.
 * Readers never throw: bad data gives an empty value and the block shows its static fallback frame.
 */
export type Rec = Record<string, unknown>;

export const isRec = (v: unknown): v is Rec => typeof v === 'object' && v !== null && !Array.isArray(v);

/** Text of an {en, ar} pair in the scene language. Falls back to English, then to empty. */
export function pair(v: unknown, lang: Lang): string {
  if (!isRec(v)) return '';
  const s = v[lang] ?? v.en;
  return typeof s === 'string' ? s : '';
}

export const recs = (v: unknown): Rec[] => (Array.isArray(v) ? v.filter(isRec) : []);
export const strs = (v: unknown): string[] => (Array.isArray(v) ? v.filter((s): s is string => typeof s === 'string') : []);
export const nums = (v: unknown): number[] => (Array.isArray(v) ? v.filter((n): n is number => typeof n === 'number' && Number.isFinite(n)) : []);
export const txt = (v: unknown): string => (typeof v === 'string' ? v : '');
export const num = (v: unknown): number => (typeof v === 'number' && Number.isFinite(v) ? v : 0);
export const clamp = (n: number, lo: number, hi: number): number => Math.min(hi, Math.max(lo, n));

export function beatData(beat: SceneBeat | undefined): Rec {
  return isRec(beat?.data) ? (beat?.data as Rec) : {};
}
