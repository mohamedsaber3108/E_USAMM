/**
 * WT-07 raw-colour guard.
 *
 * Counts raw colours per file in frontend/src and compares them with
 * design/baseline.json. A file may not have MORE hits than its baseline, and a
 * file missing from the baseline may not have any. The baseline can only shrink:
 * when a file has fewer hits than its baseline, the stale-baseline test fails
 * until the baseline is lowered (see "How to update" in the failure text).
 *
 * Allowed token files (not scanned): src/index.css and everything in src/design/.
 * Test files and src/test/ are not scanned either.
 * Token names and rules: frontend/src/design/TOKENS.md.
 *
 * shortcut: palette words are a fixed list of Tailwind default colours; a custom
 * palette name added to tailwind.config.ts is not caught, extend PALETTE then.
 */
import { describe, it, expect } from 'vitest';
import { readFileSync, readdirSync, writeFileSync, existsSync } from 'node:fs';
import { join, relative, resolve, sep } from 'node:path';

const SRC = resolve(__dirname, '..');
const BASELINE_PATH = resolve(__dirname, 'baseline.json');

const PALETTE =
  'slate|gray|zinc|neutral|stone|red|orange|amber|yellow|lime|green|emerald|teal|cyan|sky|blue|indigo|violet|purple|fuchsia|pink|rose';
const UTILS =
  'bg|text|border|ring|fill|stroke|from|to|via|divide|outline|decoration|shadow|accent|caret|placeholder';

export const PATTERNS = {
  // #rgb, #rgba, #rrggbb, #rrggbbaa (not part of a longer word or URL path)
  hex: /(?<![\w&/])#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![\w-])/g,
  // rgb( or rgba( with a literal, not rgb(var(--x))
  rgb: /(?<![\w-])rgba?\((?!\s*var\()/g,
  // hsl( or hsla( with a literal, not hsl(var(--x))
  hsl: /(?<![\w-])hsla?\((?!\s*var\()/g,
  // Tailwind default palette classes: bg-white, text-gray-500, dark:bg-green-50/50 ...
  palette: new RegExp(
    `(?<![\\w-])(?:${UTILS})-(?:white|black|(?:${PALETTE})-(?:50|100|200|300|400|500|600|700|800|900|950))(?:\\/\\d+)?(?![\\w-])`,
    'g',
  ),
} as const;

export type PatternName = keyof typeof PATTERNS;
const NAMES = Object.keys(PATTERNS) as PatternName[];

const TOKEN_HINT: Record<PatternName, string> = {
  hex: 'use a CSS variable from src/index.css, for example hsl(var(--text-1)) or a Tailwind token class such as text-text-1',
  rgb: 'use a CSS variable from src/index.css, for example hsl(var(--text-1) / 0.5)',
  hsl: 'use hsl(var(--token)) with a variable from src/index.css',
  palette:
    'use a semantic class: bg-surface-1/2/3, text-text-1/2/3, border-border-subtle, text-state-success, bg-state-success-bg, bg-background, text-foreground',
};

type Counts = Partial<Record<PatternName, number>>;
type Baseline = { version: number; files: Record<string, Counts> };

function isScanned(rel: string): boolean {
  if (!/\.(tsx?|jsx?|css)$/.test(rel)) return false;
  if (/\.(test|spec)\.[tj]sx?$/.test(rel)) return false;
  if (rel === 'index.css') return false;
  if (rel.startsWith(`design${sep}`)) return false;
  if (rel.startsWith(`test${sep}`) || rel.includes(`${sep}__tests__${sep}`)) return false;
  return true;
}

function walk(dir: string, out: string[]): void {
  for (const entry of readdirSync(dir, { withFileTypes: true })) {
    if (entry.name === 'node_modules' || entry.name.startsWith('.')) continue;
    const full = join(dir, entry.name);
    if (entry.isDirectory()) walk(full, out);
    else out.push(full);
  }
}

export function scan(): Record<string, Counts> {
  const files: string[] = [];
  walk(SRC, files);
  const result: Record<string, Counts> = {};
  for (const full of files.sort()) {
    const rel = relative(SRC, full);
    if (!isScanned(rel)) continue;
    const text = readFileSync(full, 'utf8');
    const counts: Counts = {};
    for (const name of NAMES) {
      const n = (text.match(PATTERNS[name]) ?? []).length;
      if (n > 0) counts[name] = n;
    }
    if (Object.keys(counts).length > 0) result[rel.split(sep).join('/')] = counts;
  }
  return result;
}

function loadBaseline(): Baseline {
  return JSON.parse(readFileSync(BASELINE_PATH, 'utf8')) as Baseline;
}

const HOW_TO_UPDATE =
  'Token names: frontend/src/design/TOKENS.md. To lower a baseline after a fix, run the guard with WT07_WRITE_BASELINE=1 (it refuses to raise any count).';

// One-off writer. Never raises a count of an existing baseline.
if (process.env.WT07_WRITE_BASELINE === '1') {
  const current = scan();
  if (existsSync(BASELINE_PATH)) {
    const old = loadBaseline().files;
    for (const [file, counts] of Object.entries(current)) {
      for (const name of NAMES) {
        const now = counts[name] ?? 0;
        const before = old[file]?.[name] ?? 0;
        if (now > before) {
          throw new Error(
            `Refusing to raise baseline: ${file} ${name} ${before} -> ${now}. Use a token instead (${TOKEN_HINT[name]}).`,
          );
        }
      }
    }
  }
  const files: Record<string, Counts> = {};
  for (const [file, counts] of Object.entries(current)) files[file] = counts;
  writeFileSync(BASELINE_PATH, JSON.stringify({ version: 1, files }, null, 2) + '\n');
}

describe('raw colour guard (WT-07)', () => {
  const baseline = loadBaseline().files;
  const current = scan();

  it('no file has more raw colours than its baseline, and new files have none', () => {
    const problems: string[] = [];
    for (const [file, counts] of Object.entries(current)) {
      for (const name of NAMES) {
        const now = counts[name] ?? 0;
        const before = baseline[file]?.[name] ?? 0;
        if (now > before) {
          const where = baseline[file] ? `baseline ${before}` : 'new file, baseline 0';
          problems.push(
            `${file}: ${now} raw "${name}" colours (${where}). Fix: ${TOKEN_HINT[name]}.`,
          );
        }
      }
    }
    expect(problems, `Raw colours added.\n${problems.join('\n')}\n${HOW_TO_UPDATE}`).toEqual([]);
  });

  it('baseline is not stale: a file with fewer hits must have its baseline lowered', () => {
    const problems: string[] = [];
    for (const [file, counts] of Object.entries(baseline)) {
      for (const name of NAMES) {
        const before = counts[name] ?? 0;
        const now = current[file]?.[name] ?? 0;
        if (now < before) problems.push(`${file}: "${name}" is ${now}, baseline says ${before}.`);
      }
    }
    expect(problems, `Baseline is higher than the code (good news). Lower it.\n${problems.join('\n')}\n${HOW_TO_UPDATE}`).toEqual([]);
  });

  it('flags the patterns it should and ignores token use', () => {
    const hit = (name: PatternName, s: string) => (s.match(PATTERNS[name]) ?? []).length;
    expect(hit('hex', 'color: #fff; a: #1a2b3c; b: #1a2b3c4d')).toBe(3);
    expect(hit('hex', 'href="#section" &#39; /path/#abcdefg')).toBe(0);
    expect(hit('rgb', 'rgba(0,0,0,.5) rgb(1 2 3)')).toBe(2);
    expect(hit('rgb', 'rgb(var(--x))')).toBe(0);
    expect(hit('hsl', 'hsl(10 20% 30%) hsla(1,2%,3%,.5)')).toBe(2);
    expect(hit('hsl', 'hsl(var(--text-1)) hsl(var(--a) / 0.5)')).toBe(0);
    expect(hit('palette', 'bg-white text-gray-500 dark:bg-green-50/50 border-black')).toBe(4);
    expect(hit('palette', 'bg-surface-1 text-text-1 bg-usam-teal text-state-success')).toBe(0);
    expect(hit('palette', 'bg-white-ish xbg-white text-gray-5000')).toBe(0);
  });
});
