import type { LandingSectionRow } from '@/api';

/** The blocks Landing.tsx draws, in the order the page has always shown them. */
export const LANDING_SECTION_KEYS = [
  'hero',
  'stats',
  'how_it_works',
  'features',
  'bundles',
  'card_types',
  'testimonials',
  'final_cta',
] as const;
export type LandingSectionKey = (typeof LANDING_SECTION_KEYS)[number];

export interface LandingLayout {
  order: Record<string, number>;
  hidden: Set<string>;
}

/**
 * Turns the API rows into a CSS order per section and a set of hidden sections.
 * No rows (empty table, request failed, still loading) gives the static layout:
 * the default order and nothing hidden. Unknown keys are ignored. A section the
 * API does not list keeps its default slot (index * 10 + 10). The hero never hides.
 */
export function resolveLandingLayout(rows: LandingSectionRow[] | undefined): LandingLayout {
  const order: Record<string, number> = {};
  LANDING_SECTION_KEYS.forEach((k, i) => {
    order[k] = (i + 1) * 10;
  });
  const hidden = new Set<string>();
  for (const row of Array.isArray(rows) ? rows : []) {
    if (!(LANDING_SECTION_KEYS as readonly string[]).includes(row?.key)) continue;
    if (Number.isFinite(row.position)) order[row.key] = row.position;
    if (row.visible === false && row.key !== 'hero') hidden.add(row.key);
  }
  return { order, hidden };
}
