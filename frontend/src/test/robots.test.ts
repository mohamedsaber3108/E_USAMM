import { readFileSync } from 'node:fs';
import path from 'node:path';
import { describe, expect, it } from 'vitest';
import { NOINDEX_PATHS } from '../components/SEO';

const robots = readFileSync(path.resolve(__dirname, '../../public/robots.txt'), 'utf-8');

const disallows = robots
  .split('\n')
  .filter((l) => l.startsWith('Disallow:'))
  .map((l) => l.slice('Disallow:'.length).trim());

// Public paths (WT-09): never noindex, never disallowed.
const NEVER_BLOCKED = [
  '/',
  '/courses',
  '/courses/intro-to-python',
  '/programs',
  '/programs/data-analyst',
  '/pricing',
  '/certificates/verify/abc-123',
];

describe('robots.txt (T-21a)', () => {
  it('points to the sitemap that Django serves', () => {
    expect(robots).toContain('Sitemap: https://edu.usamif.com/sitemap.xml');
    expect(robots).not.toContain('/api/sitemap.xml');
  });

  it('keeps api and admin out of the index', () => {
    expect(robots).toContain('Disallow: /api/');
    expect(robots).toContain('Disallow: /admin');
  });

  it('disallows private account paths', () => {
    for (const p of ['/dashboard', '/login', '/checkout', '/profile', '/my-learning']) {
      expect(disallows).toContain(p);
    }
  });

  it('never disallows a public path (WT-09)', () => {
    for (const p of NEVER_BLOCKED) {
      const blocked = disallows.some((d) => d !== '' && p.startsWith(d));
      expect(blocked, `${p} must not be disallowed`).toBe(false);
    }
  });

  it('never lists a public path in NOINDEX_PATHS (WT-09)', () => {
    for (const p of NEVER_BLOCKED) {
      const listed = NOINDEX_PATHS.some((n) => p === n || p.startsWith(`${n}/`));
      expect(listed, `${p} must not be in NOINDEX_PATHS`).toBe(false);
    }
  });
});
