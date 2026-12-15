import { describe, it, expect, vi } from 'vitest';
import { readFileSync } from 'node:fs';
import { resolve } from 'node:path';

type Policy = {
  DECK_CACHE: string;
  isDeckPresentPath: (p: string) => boolean;
  isAllowedDeckAsset: (u: string, origin: string) => boolean;
  filterDeckUrls: (u: string[], origin: string) => string[];
  isDeckRoute: (p: string) => boolean;
  isExpired: (savedAt: string | null, now?: number) => boolean;
};

// The file is a plain browser script, so run it the way importScripts does.
const source = readFileSync(resolve(__dirname, '../../../public/sw-deck-policy.js'), 'utf8');
const scope: Record<string, unknown> = {};
new Function('self', source)(scope);
const p = scope.DeckOfflinePolicy as Policy;
const O = 'https://app.example';

describe('deck offline policy (service worker routing)', () => {
  it('serves only the deck present API from the deck cache', () => {
    expect(p.isDeckPresentPath('/api/v1/decks/7/present/')).toBe(true);
    expect(p.isDeckPresentPath('/api/decks/7/present/')).toBe(true);
    for (const bad of ['/api/v1/decks/7/', '/api/v1/auth/user/', '/api/v1/decks/x/present/', '/api/v1/decks/7/present/x', '/api/v1/decks/live/3/poll/']) {
      expect(p.isDeckPresentPath(bad)).toBe(false);
    }
  });

  it('keeps same-origin images and assets, drops API, admin, pages and other origins', () => {
    expect(p.filterDeckUrls([
      '/media/a.png', '/assets/index-1.js', `${O}/media/b.webp`, '/media/a.png',
      '/api/v1/me/avatar.png', '/admin/x.png', '/dashboard', 'https://evil.example/c.png',
    ], O)).toEqual(['/media/a.png', '/assets/index-1.js', `${O}/media/b.webp`]);
  });

  it('opens only the presenter routes from the saved shell', () => {
    expect(p.isDeckRoute('/present/7')).toBe(true);
    expect(p.isDeckRoute('/present/7/console')).toBe(true);
    expect(p.isDeckRoute('/dashboard')).toBe(false);
    expect(p.isDeckRoute('/present/7/other')).toBe(false);
  });

  it('uses a versioned cache name the app and worker share', () => {
    expect(p.DECK_CACHE).toBe('eusam-deck-offline-v1');
  });

  it('drops a saved deck older than 7 days, keeps a fresh one', () => {
    const now = 1_800_000_000_000;
    const day = 24 * 60 * 60 * 1000;
    expect(p.isExpired(String(now - 6 * day), now)).toBe(false);
    expect(p.isExpired(String(now - 8 * day), now)).toBe(true);
    expect(p.isExpired(null, now)).toBe(true); // no stamp: treated as old
    expect(p.isExpired('junk', now)).toBe(true);
  });
});

describe('service worker without the deck policy file', () => {
  it('still starts and leaves the deck API to the network when importScripts fails', () => {
    const swSource = readFileSync(resolve(__dirname, '../../../public/sw.js'), 'utf8');
    const handlers: Record<string, (e: unknown) => void> = {};
    const self = {
      addEventListener: (type: string, fn: (e: unknown) => void) => { handlers[type] = fn; },
      location: { origin: 'https://app.example' },
    };
    const importScripts = () => { throw new Error('network error'); };
    const quiet = { log: () => {}, error: () => {} };
    new Function('self', 'importScripts', 'console', swSource)(self, importScripts, quiet);
    expect(Object.keys(handlers)).toEqual(expect.arrayContaining(['install', 'activate', 'fetch']));
    const respondWith = vi.fn();
    handlers.fetch({
      request: { method: 'GET', url: 'https://app.example/api/v1/decks/7/present/', mode: 'cors' },
      respondWith,
    });
    expect(respondWith).not.toHaveBeenCalled();
  });
});
