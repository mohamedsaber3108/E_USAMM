import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

// ?raw returns empty for CSS under vitest, so read the file directly.
const css = readFileSync(resolve(__dirname, '../index.css'), 'utf8');

// WT-04: every new semantic variable has a :root and a .dark value, and the
// new colour pairs meet WCAG AA (4.5:1 text, 3:1 borders and focus ring).

function block(re: RegExp): Record<string, string> {
  const m = css.match(re);
  if (!m) throw new Error('block not found');
  const out: Record<string, string> = {};
  for (const d of m[1].matchAll(/(--[a-z0-9-]+)\s*:\s*([^;]+);/g)) out[d[1]] = d[2].trim();
  return out;
}
const light = block(/:root\s*\{([^}]*)\}/);
const dark = block(/(?:^|\n)\s*\.dark\s*\{([^}]*)\}/);

const NEW_VARS = [
  '--surface-1', '--surface-2', '--surface-3',
  '--text-1', '--text-2', '--text-3',
  '--border-subtle', '--border-strong',
  '--state-success', '--state-success-bg', '--state-warning', '--state-warning-bg',
  '--state-danger', '--state-danger-bg', '--state-info', '--state-info-bg',
  '--focus-ring', '--target-min',
  '--shadow-1', '--shadow-2', '--shadow-3',
  '--z-base', '--z-sticky', '--z-dropdown', '--z-overlay', '--z-modal', '--z-toast',
];
// Existing variables that had no .dark value before WT-04.
const NEW_DARK_ONLY = [
  '--success', '--warning', '--info',
  '--card-red', '--card-green', '--card-blue', '--card-yellow', '--card-black',
  '--deep-teal', '--accent-teal',
];

describe('WT-04 tokens: both themes', () => {
  it.each(NEW_VARS)('%s has :root and .dark values', (v) => {
    expect(light[v], `${v} :root`).toBeTruthy();
    expect(dark[v], `${v} .dark`).toBeTruthy();
  });
  it.each(NEW_DARK_ONLY)('%s has :root and .dark values', (v) => {
    expect(light[v], `${v} :root`).toBeTruthy();
    expect(dark[v], `${v} .dark`).toBeTruthy();
  });
  it('--target-min is 24px in both themes', () => {
    expect(light['--target-min']).toBe('24px');
    expect(dark['--target-min']).toBe('24px');
  });
  it('z-index scale rises from base to toast', () => {
    const order = ['--z-base', '--z-sticky', '--z-dropdown', '--z-overlay', '--z-modal', '--z-toast'];
    const n = order.map((v) => Number(light[v]));
    for (let i = 1; i < n.length; i++) expect(n[i]).toBeGreaterThan(n[i - 1]);
  });
});

function hslToLum(triplet: string): number {
  const m = triplet.match(/^([\d.]+)\s+([\d.]+)%\s+([\d.]+)%$/);
  if (!m) throw new Error(`not an HSL triplet: ${triplet}`);
  const h = Number(m[1]);
  const s = Number(m[2]) / 100;
  const l = Number(m[3]) / 100;
  const a = s * Math.min(l, 1 - l);
  const f = (n: number) => {
    const k = (n + h / 30) % 12;
    return l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1));
  };
  const lin = (c: number) => (c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4);
  return 0.2126 * lin(f(0)) + 0.7152 * lin(f(8)) + 0.0722 * lin(f(4));
}
function ratio(a: string, b: string): number {
  const [x, y] = [hslToLum(a), hslToLum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}

const TEXT_PAIRS: [string, string][] = [];
for (const t of ['--text-1', '--text-2', '--text-3'])
  for (const s of ['--surface-1', '--surface-2', '--surface-3']) TEXT_PAIRS.push([t, s]);
for (const k of ['success', 'warning', 'danger', 'info']) {
  TEXT_PAIRS.push([`--state-${k}`, `--state-${k}-bg`]);
  TEXT_PAIRS.push([`--state-${k}`, '--surface-1']);
}
TEXT_PAIRS.push(['--deep-teal', '--background']); // dark value added by WT-04

const NON_TEXT_PAIRS: [string, string][] = [];
for (const b of ['--border-subtle', '--border-strong'])
  for (const s of ['--surface-1', '--surface-2']) NON_TEXT_PAIRS.push([b, s]);
for (const s of ['--surface-1', '--surface-2', '--surface-3']) NON_TEXT_PAIRS.push(['--focus-ring', s]);

describe.each([['light', light], ['dark', dark]] as const)('WT-04 contrast (%s)', (name, vars) => {
  const get = (v: string) => (name === 'dark' ? vars[v] ?? light[v] : vars[v]);
  it.each(TEXT_PAIRS)('%s on %s is at least 4.5:1', (fg, bg) => {
    if (name === 'light' && fg === '--deep-teal') return; // light pair is the existing one
    expect(ratio(get(fg), get(bg))).toBeGreaterThanOrEqual(4.5);
  });
  it.each(NON_TEXT_PAIRS)('%s on %s is at least 3:1', (fg, bg) => {
    expect(ratio(get(fg), get(bg))).toBeGreaterThanOrEqual(3);
  });
});
