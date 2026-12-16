import type { DeckPresent } from '@/api/decks';

// The rules live in public/sw-deck-policy.js so the service worker and the app share them.
const DECK_CACHE_PREFIX = 'eusam-deck-offline-';
const DECK_CACHE = `${DECK_CACHE_PREFIX}v1`;
const IMAGE_RE = /\.(jpe?g|png|gif|webp|svg|avif)$/i;
// The service worker's older API reply cache is named eusam-api-<version> (eusam-api-v3 now).
const API_CACHE_PREFIX = 'eusam-api-';
const DECK_TTL_MS = 7 * 24 * 60 * 60 * 1000;
const SAVED_AT_HEADER = 'X-Deck-Saved-At';

/** Build-time switch. Off unless VITE_DECK_OFFLINE is exactly "true". */
export function isDeckOfflineEnabled(): boolean {
  return import.meta.env.VITE_DECK_OFFLINE === 'true';
}

export function deckOfflineSupported(): boolean {
  return typeof caches !== 'undefined' && typeof navigator !== 'undefined' && 'serviceWorker' in navigator;
}

/** Path the app calls for this deck. It is the cache key: a bare path, no headers, no tokens. */
export function presentKey(deckId: number): string {
  // Same value as api/client.ts. Not imported: AuthContext loads this file, and the client pulls in i18n.
  const base = String(import.meta.env.VITE_API_URL || '/api/v1').replace(/\/+$/, '');
  const path = base.startsWith('http') ? new URL(base).pathname.replace(/\/+$/, '') : base;
  return `${path}/decks/${deckId}/present/`;
}

/** Same-origin images and built assets named inside the deck. Nothing under /api/ or /admin. */
export function deckAssetUrls(deck: DeckPresent, origin = window.location.origin): string[] {
  const found = new Set<string>();
  const walk = (v: unknown) => {
    if (typeof v === 'string') {
      try {
        const u = new URL(v, origin);
        const ok = u.origin === origin && !u.pathname.startsWith('/api/') && !u.pathname.startsWith('/admin')
          && (IMAGE_RE.test(u.pathname) || u.pathname.startsWith('/assets/'));
        if (ok && /^(\/|https?:)/.test(v)) found.add(u.pathname + u.search);
      } catch { /* not a URL */ }
    } else if (Array.isArray(v)) v.forEach(walk);
    else if (v && typeof v === 'object') Object.values(v).forEach(walk);
  };
  walk(deck.cards);
  return [...found];
}

export function isSavedAtExpired(savedAt: string | null | undefined, now = Date.now()): boolean {
  const t = Number(savedAt);
  if (!Number.isFinite(t) || t <= 0) return true;
  const age = now - t;
  return age < 0 || age > DECK_TTL_MS;
}

/** True only for a saved copy younger than 7 days. An older one is dropped on the spot. */
export async function isDeckSaved(deckId: number): Promise<boolean> {
  if (!deckOfflineSupported()) return false;
  const cache = await caches.open(DECK_CACHE);
  const hit = await cache.match(presentKey(deckId));
  if (!hit) return false;
  if (isSavedAtExpired(hit.headers.get(SAVED_AT_HEADER))) {
    await clearDeckOffline();
    return false;
  }
  return true;
}

/** Drops every saved deck. Called by the remove button and on logout. */
export async function clearDeckOffline(): Promise<void> {
  if (typeof caches === 'undefined') return;
  const names = await caches.keys();
  await Promise.all(names.filter(n => n.startsWith(DECK_CACHE_PREFIX)).map(n => caches.delete(n)));
}

/**
 * Logout clean-up, works with the deck flag off. Drops saved decks and the service worker's
 * older API reply cache (eusam-api-v3 today, any eusam-api-* version), which can hold a
 * signed-in learner's replies. Each step runs even if the other fails.
 */
export async function clearLearnerCaches(): Promise<void> {
  if (typeof caches === 'undefined') return;
  await Promise.allSettled([
    clearDeckOffline(),
    caches.keys().then(names => Promise.all(names.filter(n => n.startsWith(API_CACHE_PREFIX)).map(n => caches.delete(n)))),
  ]);
}

/** Saves this one deck. Any earlier saved deck is removed first. Images are fetched without cookies. */
export async function saveDeckOffline(deck: DeckPresent): Promise<void> {
  await clearDeckOffline();
  const cache = await caches.open(DECK_CACHE);
  for (const url of deckAssetUrls(deck)) {
    try {
      const res = await fetch(url, { credentials: 'omit' });
      if (res.ok) await cache.put(url, res);
    } catch { /* one missing image does not stop the save */ }
  }
  await cache.put(presentKey(deck.id), new Response(JSON.stringify(deck), { headers: { 'Content-Type': 'application/json', [SAVED_AT_HEADER]: String(Date.now()) } }));
}
