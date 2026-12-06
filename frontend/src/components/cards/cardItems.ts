export interface CardItem {
  id: string;
  text: string;
}

/** Keep only well-formed {id, text} entries with unique ids. */
export function parseItems(raw: unknown): CardItem[] {
  if (!Array.isArray(raw)) return [];
  const seen = new Set<string>();
  const out: CardItem[] = [];
  for (const it of raw) {
    const o = it as { id?: unknown; text?: unknown } | null;
    if (o && typeof o.id === 'string' && typeof o.text === 'string' && o.id && !seen.has(o.id)) {
      seen.add(o.id);
      out.push({ id: o.id, text: o.text });
    }
  }
  return out;
}

/**
 * Start order for a sorting card: a fixed shuffle (same for the same seed) that is never the authored order.
 * shortcut: this only keeps the screen from showing the authored order; the server should shuffle too.
 */
export function startOrder(items: CardItem[], seed: number): string[] {
  const ids = items.map(i => i.id);
  if (ids.length < 2) return ids;
  let s = (Math.abs(Math.trunc(seed)) % 2147483646) + 1;
  const next = () => (s = (s * 48271) % 2147483647) / 2147483647;
  const out = [...ids];
  for (let i = out.length - 1; i > 0; i--) {
    const j = Math.floor(next() * (i + 1));
    [out[i], out[j]] = [out[j], out[i]];
  }
  return out.every((id, i) => id === ids[i]) ? [...out.slice(1), out[0]] : out;
}

/** Per-item results from the grade response: objects such as {id, in_place} or {left_id, correct}. */
export function itemResults(raw: unknown, idKey: string, okKey: string): Map<string, boolean> {
  const map = new Map<string, boolean>();
  if (!Array.isArray(raw)) return map;
  for (const r of raw) {
    const o = r as Record<string, unknown> | null;
    if (o && typeof o[idKey] === 'string' && typeof o[okKey] === 'boolean') map.set(o[idKey] as string, o[okKey] as boolean);
  }
  return map;
}
