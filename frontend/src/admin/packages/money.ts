/** Money helpers for the packages editor. Pounds are typed as text and sent as whole minor units (no floats). */

/** "199.50" -> 19950. Returns null when the text is not a pound amount with at most two decimals. */
export function poundsToMinor(text: string): number | null {
  const m = /^(\d{1,9})(?:\.(\d{1,2}))?$/.exec(text.trim());
  if (!m) return null;
  return parseInt(m[1], 10) * 100 + parseInt((m[2] ?? '').padEnd(2, '0') || '0', 10);
}

/** 19950 -> "199.50". Whole numbers only; the string is built from integer parts. */
export function minorToPounds(minor: number): string {
  const whole = Math.floor(minor / 100);
  const frac = String(minor % 100).padStart(2, '0');
  return `${whole}.${frac}`;
}

/** Flatten a DRF error body into lines of text. */
export function errorLines(data: unknown): string[] {
  if (typeof data === 'string') return [data];
  if (Array.isArray(data)) return data.flatMap(errorLines);
  if (data && typeof data === 'object') {
    return Object.entries(data as Record<string, unknown>).flatMap(([k, v]) =>
      errorLines(v).map((line) => (k === 'detail' || k === 'hint' || /^\d+$/.test(k) ? line : `${k}: ${line}`)),
    );
  }
  return [];
}
