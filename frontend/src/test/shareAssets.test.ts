import { existsSync, readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
// @ts-ignore plain .mjs helper without types
import { applyHtmlFlag } from '../../scripts/wt-html-flags.mjs';

const root = path.resolve(__dirname, '../..');
const publicDir = path.join(root, 'public');
const html = readFileSync(path.join(root, 'index.html'), 'utf-8');
const manifest = JSON.parse(readFileSync(path.join(publicDir, 'manifest.json'), 'utf-8'));

const SITE = 'https://edu.usamif.com';

// Local file paths named by href, src or content in index.html (both flag branches), minus source files.
function htmlFiles(source: string): string[] {
  const out = new Set<string>();
  for (const m of source.matchAll(/(?:href|src|content)="([^"]+)"/g)) {
    let v = m[1];
    if (v.startsWith(SITE + '/')) v = v.slice(SITE.length);
    if (!v.startsWith('/') || v.startsWith('/src/')) continue;
    if (!/\.[a-z0-9]+$/i.test(v)) continue;
    out.add(v);
  }
  return [...out];
}

function expectAllExist(files: string[]) {
  const missing = files.filter((f) => !existsSync(path.join(publicDir, f)));
  expect(missing).toEqual([]);
}

describe('share and install assets (WT-08)', () => {
  it('every public file named in index.html exists in frontend/public', () => {
    const files = htmlFiles(html);
    expect(files).toEqual(expect.arrayContaining(['/og-image.jpg', '/icon-192.png', '/manifest.json']));
    expectAllExist(files);
  });

  it('every file named in manifest.json exists in frontend/public', () => {
    const files = [...(manifest.icons ?? []), ...(manifest.screenshots ?? [])].map(
      (e: { src: string }) => e.src,
    );
    expect(files.length).toBeGreaterThan(0);
    expectAllExist(files);
  });

  it('manifest orientation is any', () => {
    expect(manifest.orientation).toBe('any');
  });

  it('flag off keeps today lines, flag on uses absolute share image and the install icon', () => {
    const off = applyHtmlFlag(html, 'WT_SHARE_ASSETS', false);
    const on = applyHtmlFlag(html, 'WT_SHARE_ASSETS', true);
    expect(off).toContain('content="/og-image.jpg"');
    expect(off).not.toContain('icon-192.png');
    expect(on).toContain(`content="${SITE}/og-image.jpg"`);
    expect(on).toContain('href="/icon-192.png"');
    expect(on).not.toContain('content="/og-image.jpg"');
    for (const out of [off, on]) {
      expect(out).not.toContain('WT_SHARE_ASSETS');
      expect(out).toContain('rel="manifest"');
    }
  });
});
