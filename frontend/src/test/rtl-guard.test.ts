import { describe, it, expect } from 'vitest';
import { readdirSync, readFileSync, statSync } from 'node:fs';
import { join, relative, resolve } from 'node:path';
import baseline from './rtl-guard-baseline.json';

// RTL guard (P09 T11 / P11 A5). Physical-direction Tailwind classes break
// Arabic (RTL) layout. Use ms-/me-/ps-/pe-/text-start/text-end/start-/end-.
// The baseline lists files that still have hits. It may only shrink.

const NUM = String.raw`(?:\d+(?:\.\d+)?(?:\/\d+)?|px|auto|\[[^\]\s]+\])`;
const PHYSICAL = new RegExp(
  String.raw`(?<![\w-])(?:-?(?:ml|mr|pl|pr|left|right)-${NUM}|text-(?:left|right))(?![\w-])`,
  'g',
);

/** Returns every physical-direction class found in the text. */
export function findPhysicalClasses(text: string): string[] {
  return text.match(PHYSICAL) ?? [];
}

const SRC = resolve(__dirname, '..');

function listTsx(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir).sort()) {
    if (name === 'node_modules') continue;
    const full = join(dir, name);
    const st = statSync(full);
    if (st.isDirectory()) listTsx(full, out);
    else if (name.endsWith('.tsx')) out.push(full);
  }
  return out;
}

describe('findPhysicalClasses', () => {
  it('matches physical classes, with variants and negatives', () => {
    expect(findPhysicalClasses('<div className="ml-4">')).toEqual(['ml-4']);
    expect(findPhysicalClasses('mr-2 pl-0.5 pr-px')).toEqual(['mr-2', 'pl-0.5', 'pr-px']);
    expect(findPhysicalClasses('md:ml-4 lg:hover:pr-6')).toEqual(['ml-4', 'pr-6']);
    expect(findPhysicalClasses('-ml-4 -right-2')).toEqual(['-ml-4', '-right-2']);
    expect(findPhysicalClasses('left-0 right-1/2 text-left text-right')).toEqual([
      'left-0',
      'right-1/2',
      'text-left',
      'text-right',
    ]);
    expect(findPhysicalClasses('ml-[10px] ml-auto')).toEqual(['ml-[10px]', 'ml-auto']);
  });

  it('flags a fixture string with ml-4 that is not baselined', () => {
    const hits = findPhysicalClasses('<p className="mt-2 ml-4 text-sm">x</p>');
    expect(hits).toEqual(['ml-4']);
    expect((baseline.files as string[]).includes('fixture.tsx')).toBe(false);
  });

  it('ignores logical classes and look-alike words', () => {
    expect(findPhysicalClasses('ms-4 me-4 ps-2 pe-2 start-0 end-0 text-start text-end')).toEqual([]);
    expect(findPhysicalClasses('html-4 xml-2 dml-4 form-left-2')).toEqual([]);
    expect(findPhysicalClasses('ml-foo text-leftover pl- ml-4x')).toEqual([]);
    expect(findPhysicalClasses('pl-4_x pr-4-')).toEqual([]);
    expect(findPhysicalClasses('')).toEqual([]);
  });
});

describe('RTL guard', () => {
  const hits = new Map<string, string[]>();
  for (const file of listTsx(SRC)) {
    const found = findPhysicalClasses(readFileSync(file, 'utf8'));
    if (found.length) hits.set(relative(SRC, file).split('\\').join('/'), found);
  }
  const allowed = new Set<string>(baseline.files);

  it('has no new files with physical-direction classes', () => {
    const fresh = [...hits.keys()].filter((f) => !allowed.has(f));
    expect(
      fresh,
      `Physical-direction classes found. Use ms-/me-/ps-/pe-/text-start/text-end/start-/end- instead:\n${fresh
        .map((f) => `  ${f}: ${[...new Set(hits.get(f))].join(', ')}`)
        .join('\n')}`,
    ).toEqual([]);
  });

  it('baseline has no stale entries', () => {
    const stale = [...allowed].filter((f) => !hits.has(f));
    expect(
      stale,
      `These files no longer have physical-direction classes. Remove them from src/test/rtl-guard-baseline.json:\n${stale
        .map((f) => `  ${f}`)
        .join('\n')}`,
    ).toEqual([]);
  });

  it('baseline is sorted and unique', () => {
    expect(baseline.files).toEqual([...new Set(baseline.files)].sort());
  });
});
