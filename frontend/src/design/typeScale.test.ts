import { describe, it, expect } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import postcss from 'postcss';
import tailwindcss from 'tailwindcss';
import config, { wtTypeScale, wtOffScale } from '../../tailwind.config';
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

// Sizes before WT-05a (frontend/tailwind.config.ts at origin/main). OFF must keep exactly these.
const TODAY: Record<string, [number, number]> = {
  xs: [11, 16], sm: [13, 18], base: [15, 22], lg: [17, 26], xl: [20, 28], '2xl': [24, 32],
  '3xl': [30, 38], '4xl': [36, 44], '5xl': [48, 56], '6xl': [60, 68], '7xl': [72, 80],
};

describe('WT-05a type scale tokens', () => {
  it('has 11 steps, each with size and line height', () => {
    expect(steps).toHaveLength(11);
    for (const [name, [fs, lh]] of steps) {
      expect(lh, name).toBeGreaterThan(fs);
      expect(latin[`--wt-fs-${name}`], name).toBe(`${fs}px`);
      expect(latin[`--wt-lh-${name}`], name).toBe(`${lh}px`);
    }
  });

  it('text-xs is 12px when on', () => {
    expect(wtTypeScale.xs[0]).toBe(12);
  });

  it('Arabic line height is larger than Latin on every step', () => {
    for (const [name, [, lh, arLh]] of steps) {
      expect(arLh, name).toBeGreaterThan(lh);
      expect(arabic[`--wt-lh-${name}`], name).toBe(`${arLh}px`);
    }
  });

  it('the css sets variables only and has no .text-N or letter-spacing rule', () => {
    const body = wt.replace(/\/\*[\s\S]*?\*\//g, '');
    expect(body).not.toMatch(/\.text-/);
    expect(body).not.toMatch(/letter-spacing|--wt-ls/);
    const selectors = body.match(/[^{}]+(?=\{)/g)!.map((s) => s.trim());
    for (const sel of selectors) {
      for (const part of sel.split(',')) expect(part.trim(), part).toContain('html.wt-type-scale');
    }
  });
});

describe('WT-05a generated Tailwind css', () => {
  async function build(content: string): Promise<string> {
    const cfg = { ...(config as object), content: [{ raw: content, extension: 'html' }] };
    const out = await postcss([tailwindcss(cfg as never)]).process('@tailwind utilities;', { from: undefined });
    return out.css;
  }
  const rule = (out: string, sel: string) => out.match(new RegExp(`${sel.replace(/[.:\\]/g, '\\$&')}\\s*\\{([^}]*)\\}`))![1];

  it('OFF keeps today sizes: every var() fallback equals the old value', async () => {
    const all = Object.keys(TODAY).map((k) => `text-${k}`).join(' ');
    const out = await build(all);
    for (const [k, [fs, lh]] of Object.entries(TODAY)) {
      const r = rule(out, `.text-${k}`);
      expect(r, k).toContain(`font-size: var(--wt-fs-${k}, ${fs}px)`);
      expect(r, k).toContain(`line-height: var(--wt-lh-${k}, ${lh}px)`);
      expect(wtOffScale[k as keyof typeof wtOffScale], k).toEqual([fs, lh]);
    }
  });

  it('a responsive variant is emitted after the base size, so it wins at equal specificity', async () => {
    const out = await build('text-xs md:text-lg lg:text-2xl');
    const base = out.indexOf('.text-xs {');
    const md = out.indexOf('.md\\:text-lg');
    const lg = out.indexOf('.lg\\:text-2xl');
    expect(base).toBeGreaterThan(-1);
    expect(md).toBeGreaterThan(base);
    expect(lg).toBeGreaterThan(md);
    expect(out).toContain('@media (min-width: 768px)');
    // the variant carries its own step variables, not the base size
    expect(out.slice(md)).toContain('var(--wt-fs-lg, 17px)');
  });

  it('tracking-* and leading-* come after text-N and text-N sets neither letter-spacing', async () => {
    const out = await build('text-xs tracking-wide leading-tight');
    expect(rule(out, '.text-xs')).not.toContain('letter-spacing');
    const base = out.indexOf('.text-xs {');
    expect(out.indexOf('.tracking-wide')).toBeGreaterThan(base);
    expect(out.indexOf('.leading-tight')).toBeGreaterThan(base);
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
