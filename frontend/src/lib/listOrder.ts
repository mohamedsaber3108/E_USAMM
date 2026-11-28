export type SortMode = 'recommended' | 'popular' | 'newest';

export const SORT_MODES: SortMode[] = ['recommended', 'popular', 'newest'];

export function parseSort(value: string | null): SortMode {
  return SORT_MODES.includes(value as SortMode) ? (value as SortMode) : 'recommended';
}

interface Keys<T> {
  featured: (i: T) => boolean;
  /** Enrolled and not finished. */
  inProgress: (i: T) => boolean;
  popularity: (i: T) => number;
  /** Milliseconds. Omit when the API has no date; the API order is then kept as "newest". */
  created?: (i: T) => number;
}

/**
 * Stable order. recommended: featured, in-progress, popularity desc, newest.
 * popular: popularity desc. newest: created desc.
 * Ties keep the API order.
 */
export function sortItems<T>(items: T[], mode: SortMode, k: Keys<T>): T[] {
  const created = k.created ?? (() => 0);
  const rows = items.map((item, idx) => ({ item, idx }));
  const flag = (v: boolean) => (v ? 1 : 0);
  rows.sort((a, b) => {
    let d = 0;
    if (mode === 'recommended') {
      d =
        flag(k.featured(b.item)) - flag(k.featured(a.item)) ||
        flag(k.inProgress(b.item)) - flag(k.inProgress(a.item)) ||
        k.popularity(b.item) - k.popularity(a.item) ||
        created(b.item) - created(a.item);
    } else if (mode === 'popular') {
      d = k.popularity(b.item) - k.popularity(a.item);
    } else {
      d = created(b.item) - created(a.item);
    }
    return d || a.idx - b.idx;
  });
  return rows.map((r) => r.item);
}
