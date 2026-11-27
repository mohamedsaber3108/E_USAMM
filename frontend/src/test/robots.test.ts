import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';

const robots = readFileSync(path.resolve(__dirname, '../../public/robots.txt'), 'utf-8');

describe('robots.txt (T-21a)', () => {
  it('points to the sitemap that Django serves', () => {
    expect(robots).toContain('Sitemap: https://edu.usamif.com/sitemap.xml');
    expect(robots).not.toContain('/api/sitemap.xml');
  });

  it('keeps api and admin out of the index', () => {
    expect(robots).toContain('Disallow: /api/');
    expect(robots).toContain('Disallow: /admin/');
  });
});
