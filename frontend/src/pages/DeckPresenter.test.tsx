import { describe, it, expect, vi, beforeEach } from 'vitest';
import { act, render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import DeckPresenter from './DeckPresenter';
import DeckStudy from './DeckStudy';

const env = vi.hoisted(() => ({ lang: 'en' }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const dict = env.lang === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? ''));
    },
    i18n: { language: env.lang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
const api = vi.hoisted(() => ({ decksApi: { present: vi.fn(), study: vi.fn() } }));
vi.mock('@/api/decks', () => api);
vi.mock('@/api', () => ({ journeyApi: { completeBeat: vi.fn() } }));
vi.mock('framer-motion', async importOriginal => ({
  ...(await importOriginal<typeof import('framer-motion')>()),
  useReducedMotion: () => true,
}));

const card = (id: number, title: string, extra = {}) => ({
  id, card_id: `c${id}`, title, title_ar: `ع${id}`, type: 'knowledge', variant: '', phase: null,
  content: `Body ${id}`, content_ar: `نص ${id}`, details: {}, details_ar: {}, ...extra,
});
const deck = {
  id: 7, title: 'Lecture', title_ar: 'محاضرة', status: 'published',
  settings: { target_minutes: 5, target_card_count: 3, density: 'standard', interaction_level: 'medium', languages: ['en', 'ar'] },
  cards: [
    card(1, 'One', { speaker_notes: 'Say hello', speaker_notes_ar: 'قل مرحبا' }),
    card(2, 'Two', { speaker_notes: '', speaker_notes_ar: '' }),
    card(3, 'Three', { speaker_notes: 'End', speaker_notes_ar: '' }),
  ],
};

function open(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route path="/present/:deckId" element={<DeckPresenter mode="screen" />} />
        <Route path="/present/:deckId/console" element={<DeckPresenter mode="console" />} />
        <Route path="/decks/:deckId" element={<DeckStudy />} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.stubGlobal('BroadcastChannel', undefined); // real channels deliver late messages between tests
  env.lang = 'en';
  api.decksApi.present.mockReset();
  api.decksApi.study.mockReset();
  api.decksApi.present.mockResolvedValue({ data: deck });
  api.decksApi.study.mockResolvedValue({ data: { id: 7, title: 'Lecture', title_ar: 'محاضرة', settings: null, cards: deck.cards.map(c => {
    const { speaker_notes: _a, speaker_notes_ar: _b, ...plain } = c as typeof c & { speaker_notes?: string; speaker_notes_ar?: string };
    return plain;
  }) } });
});

describe('presenter screen', () => {
  it('moves with the arrow keys and stops at the ends', async () => {
    open('/present/7');
    expect(await screen.findByRole('heading', { name: 'One' })).toBeTruthy();
    await act(async () => {}); // let the key listener attach (passive effect)
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(await screen.findByRole('heading', { name: 'Two' })).toBeTruthy();
    fireEvent.keyDown(window, { key: 'End' });
    expect((await screen.findByTestId('card-status')).textContent).toBe('Card 3 of 3');
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(screen.getByTestId('card-status').textContent).toBe('Card 3 of 3');
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    expect(screen.getByTestId('card-status').textContent).toBe('Card 2 of 3');
  });

  it('B toggles a black screen and T shows the timer', async () => {
    open('/present/7');
    await screen.findByRole('heading', { name: 'One' });
    await act(async () => {});
    fireEvent.keyDown(window, { key: 'b' });
    expect(screen.getByTestId('black-screen')).toBeTruthy();
    fireEvent.keyDown(window, { key: 'b' });
    expect(screen.queryByTestId('black-screen')).toBeNull();
    expect(screen.queryByTestId('screen-timer')).toBeNull();
    fireEvent.keyDown(window, { key: 't' });
    expect(screen.getByTestId('screen-timer').textContent).toBe('00:00');
  });

  it('swaps the arrows in Arabic and shows Arabic titles', async () => {
    env.lang = 'ar';
    open('/present/7');
    expect(await screen.findByRole('heading', { name: 'ع1' })).toBeTruthy();
    await act(async () => {});
    fireEvent.keyDown(window, { key: 'ArrowLeft' });
    expect(await screen.findByRole('heading', { name: 'ع2' })).toBeTruthy();
    fireEvent.keyDown(window, { key: 'ArrowRight' });
    expect(await screen.findByRole('heading', { name: 'ع1' })).toBeTruthy();
    expect(document.querySelector('[data-testid="deck-card"]')?.getAttribute('dir')).toBe('rtl');
  });

  it('a key press inside a text box does not move the deck', async () => {
    open('/present/7');
    await screen.findByRole('heading', { name: 'One' });
    await act(async () => {});
    const box = document.createElement('textarea');
    document.body.appendChild(box);
    fireEvent.keyDown(box, { key: 'ArrowRight' });
    expect(screen.getByTestId('card-status').textContent).toBe('Card 1 of 3');
    box.remove();
  });

  it('shows the no-access message when the server refuses (403)', async () => {
    api.decksApi.present.mockRejectedValue({ response: { status: 403 } });
    open('/present/7');
    expect((await screen.findByRole('alert')).textContent).toBe(en.decks.forbidden);
  });
});

describe('presenter console', () => {
  it('shows notes, the next card and the timer against the plan', async () => {
    open('/present/7/console');
    expect((await screen.findByTestId('speaker-notes')).textContent).toBe('Say hello');
    expect(screen.getByTestId('next-card').textContent).toBe('Two');
    expect(screen.getByTestId('console-timer').textContent).toBe('00:00 of 05:00 planned');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await waitFor(() => expect(screen.getByTestId('speaker-notes').textContent).toBe(en.decks.console.noNotes));
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    await waitFor(() => expect(screen.getByTestId('next-card').textContent).toBe(en.decks.console.lastCard));
  });

  it('uses Arabic notes in Arabic', async () => {
    env.lang = 'ar';
    open('/present/7/console');
    expect((await screen.findByTestId('speaker-notes')).textContent).toBe('قل مرحبا');
    expect(screen.getByTestId('speaker-notes').getAttribute('dir')).toBe('rtl');
  });
});

describe('self-study', () => {
  it('walks the deck with Next and never shows notes', async () => {
    open('/decks/7');
    expect(await screen.findByRole('heading', { name: 'One' })).toBeTruthy();
    expect(document.body.textContent).not.toContain('Say hello');
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByRole('heading', { name: 'Two' })).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'Next' }));
    expect(await screen.findByText(en.decks.study.done)).toBeTruthy();
    expect((screen.getByRole('button', { name: 'Next' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows the generic error when the deck cannot be read', async () => {
    api.decksApi.study.mockRejectedValue({ response: { status: 404 } });
    open('/decks/7');
    expect((await screen.findByRole('alert')).textContent).toBe(en.decks.failed);
  });
});
