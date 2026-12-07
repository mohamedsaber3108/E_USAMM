/**
 * The API answers a list as a plain array or as a DRF page ({count, results}).
 * Admin pages call this so both shapes render, and anything else gives [].
 */
export function listData<T>(data: unknown): T[] {
  if (Array.isArray(data)) return data as T[];
  const results = (data as { results?: unknown } | null | undefined)?.results;
  return Array.isArray(results) ? (results as T[]) : [];
}
