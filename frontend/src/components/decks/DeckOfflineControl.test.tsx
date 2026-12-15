import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DeckOfflineControl from './DeckOfflineControl';
import { deckAssetUrls, isDeckSaved, presentKey } from './deckOffline';
import type { DeckPresent } from '@/api/decks';

const env = vi.hoisted(() => ({ lang: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: env.lang },
  }),
}));
vi.mock('@/api/client', () => ({ default: { defaults: { baseURL: '/api/v1' } } }));

const stores = new Map<string, Map<string, Response>>();
const fakeCaches = {
  open: async (name: string) => {
    if (!stores.has(name)) stores.set(name, new Map());
    const s = stores.get(name)!;
    return {
      put: async (k: string, r: Response) => { s.set(k, r); },
      match: async (k: string) => s.get(k),
    };
  },
  keys: async () => [...stores.keys()],
  delete: async (name: string) => stores.delete(name),
};

const deck = {
  id: 7, title: 'Lecture', title_ar: 'محاضرة', status: 'published', settings: null,
  cards: [{
    id: 1, title: 'One', content: 'x', details: { image: '/media/decks/a.png', other: 'https://evil.example/b.png', api: '/api/v1/me/secret.png', page: '/dashboard' },
    speaker_notes: '', speaker_notes_ar: '',
  }],
} as unknown as DeckPresent;

beforeEach(() => {
  stores.clear();
  env.lang = 'en';
  vi.stubGlobal('caches', fakeCaches);
  Object.defineProperty(navigator, 'serviceWorker', { value: {}, configurable: true });
  vi.stubGlobal('fetch', vi.fn(async () => new Response('img', { status: 200 })));
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
  Reflect.deleteProperty(navigator, 'serviceWorker');
});

describe('deck offline control', () => {
  it('is hidden while the flag is off (the default)', () => {
    const { container } = render(<DeckOfflineControl deck={deck} />);
    expect(container).toBeEmptyDOMElement();
  });

  it('shows English and Arabic labels when the flag is on', () => {
    vi.stubEnv('VITE_DECK_OFFLINE', 'true');
    const first = render(<DeckOfflineControl deck={deck} />);
    expect(screen.getByRole('button', { name: en.decks.offline.save })).toBeInTheDocument();
    first.unmount();
    env.lang = 'ar';
    render(<DeckOfflineControl deck={deck} />);
    expect(screen.getByRole('button', { name: ar.decks.offline.save })).toBeInTheDocument();
  });

  it('saves only the deck JSON and its same-origin images, then removes them', async () => {
    vi.stubEnv('VITE_DECK_OFFLINE', 'true');
    render(<DeckOfflineControl deck={deck} />);
    fireEvent.click(screen.getByRole('button', { name: en.decks.offline.save }));
    await screen.findByText(en.decks.offline.saved);
    const kept = [...(stores.get('eusam-deck-offline-v1')?.keys() ?? [])].sort();
    expect(kept).toEqual(['/api/v1/decks/7/present/', '/media/decks/a.png']);
    expect(vi.mocked(fetch)).toHaveBeenCalledWith('/media/decks/a.png', { credentials: 'omit' });
    fireEvent.click(screen.getByRole('button', { name: en.decks.offline.remove }));
    await waitFor(() => expect(stores.size).toBe(0));
  });

  it('drops a saved deck older than 7 days and keeps a fresh one', async () => {
    const put = (stamp: number) => stores.set('eusam-deck-offline-v1', new Map([
      [presentKey(7), new Response('{}', { headers: { 'X-Deck-Saved-At': String(stamp) } })],
    ]));
    put(Date.now() - 8 * 24 * 60 * 60 * 1000);
    expect(await isDeckSaved(7)).toBe(false);
    expect(stores.size).toBe(0);
    put(Date.now() - 60 * 1000);
    expect(await isDeckSaved(7)).toBe(true);
  });

  it('lists no cross-origin, API or page URLs', () => {
    expect(deckAssetUrls(deck, window.location.origin)).toEqual(['/media/decks/a.png']);
    expect(presentKey(7)).toBe('/api/v1/decks/7/present/');
  });
});
