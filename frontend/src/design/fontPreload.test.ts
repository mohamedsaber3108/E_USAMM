import { describe, it, expect, afterEach } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';
import { applyFontPreloadFlag } from '../lib/fontPreloadFlag';

const css = readFileSync(resolve(__dirname, '../index.css'), 'utf8');
const URLS = ['/assets/latin.woff2', '/assets/arabic.woff2'];

afterEach(() => {
  document.head.querySelectorAll('link[rel="preload"]').forEach((n) => n.remove());
});

describe('WT-05b font preload flag', () => {
  it.each([undefined, '', '0', 'true', 'false'])('value %s adds no link', (v) => {
    expect(applyFontPreloadFlag(v, URLS)).toBe(false);
    expect(document.head.querySelectorAll('link[rel="preload"]').length).toBe(0);
  });

  it('value "1" adds exactly two font preload links with crossorigin', () => {
    expect(applyFontPreloadFlag('1', URLS)).toBe(true);
    const links = Array.from(document.head.querySelectorAll('link[rel="preload"]'));
    expect(links.length).toBe(2);
    for (const l of links) {
      expect(l.getAttribute('as')).toBe('font');
      expect(l.hasAttribute('crossorigin')).toBe(true);
    }
    expect(links.map((l) => l.getAttribute('href'))).toEqual(URLS);
  });

  it('every imported @font-face file uses font-display: swap, EN and AR covered', () => {
    const imports = [...css.matchAll(/@import '(@fontsource\/[^']+\.css)'/g)].map((m) => m[1]);
    expect(imports.some((i) => i.includes('ibm-plex-sans/latin'))).toBe(true);
    expect(imports.some((i) => i.includes('ibm-plex-sans-arabic/arabic'))).toBe(true);
    for (const imp of imports) {
      const file = readFileSync(resolve(__dirname, '../../node_modules', imp), 'utf8');
      const faces = file.match(/@font-face\s*\{[^}]*\}/g) ?? [];
      expect(faces.length).toBeGreaterThan(0);
      for (const f of faces) expect(f).toMatch(/font-display:\s*swap/);
    }
  });
});
