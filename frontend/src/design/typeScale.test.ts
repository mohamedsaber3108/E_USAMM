import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { wtTypeScale } from '../../tailwind.config';
import { applyTypeScaleFlag, WT_TYPE_SCALE_CLASS } from '../lib/typeScaleFlag';

const css = readFileSync(resolve(__dirname, '../index.css'), 'utf8');
const start = css.indexOf('/* WT-05a type scale.');
const wt = css.slice(start);
const latinBlock = wt.match(/html\.wt-type-scale\s*\{([^}]*)\}/)![1];
const arabicBlock = wt.match(/html\.wt-type-scale:lang\(ar\),[^{]*\{([^}]*)\}/)![1];

function vars(b: string): Record<string, string> {
  const out: Record<string, string> = {};
  for (const m of b.matchAll(/(--wt-[a-z0-9-]+)\s*:\s*([^;]+);/g)) out[m[1]] = m[2].trim();
  return out;
}
const latin = vars(latinBlock);
const arabic = { ...latin, ...vars(arabicBlock) };
const steps = Object.entries(wtTypeScale);

describe('WT-05a type scale tokens', () => {
  it('has 11 steps, each with size, line height and letter spacing', () => {
    expect(steps).toHaveLength(11);
    for (const [name, [fs, lh]] of steps) {
      expect(fs, name).toBeGreaterThan(0);
      expect(lh, name).toBeGreaterThan(fs);
      expect(latin[`--wt-fs-${name}`], name).toBe(`${fs}px`);
      expect(latin[`--wt-lh-${name}`], name).toBe(`${lh}px`);
      expect(latin[`--wt-ls-${name}`], name).toBeDefined();
    }
  });

  it('text-xs is 12px', () => {
    expect(wtTypeScale.xs[0]).toBe(12);
  });

  it('Arabic line height is larger than Latin on every step and letter spacing is 0', () => {
    for (const [name, [, lh, arLh]] of steps) {
      expect(arLh, name).toBeGreaterThan(lh);
      expect(arabic[`--wt-lh-${name}`], name).toBe(`${arLh}px`);
      expect(parseFloat(arabic[`--wt-ls-${name}`]), name).toBe(0);
    }
  });

  it('every new rule needs the flag class', () => {
    const selectors = wt.replace(/\/\*[\s\S]*?\*\//g, '').match(/[^{}]+(?=\{)/g)!.map((s) => s.trim());
    for (const sel of selectors) {
      for (const part of sel.split(',')) expect(part.trim(), part).toContain('html.wt-type-scale');
    }
  });
});

describe('WT-05a flag wiring', () => {
  it('sets the root class only when the variable is on', () => {
    for (const v of [undefined, '', '0', 'false', 'no']) {
      const root = document.createElement('html');
      expect(applyTypeScaleFlag(v, root)).toBe(false);
      expect(root.classList.contains(WT_TYPE_SCALE_CLASS)).toBe(false);
    }
    for (const v of ['1', 'true']) {
      const root = document.createElement('html');
      expect(applyTypeScaleFlag(v, root)).toBe(true);
      expect(root.classList.contains(WT_TYPE_SCALE_CLASS)).toBe(true);
    }
  });
});
