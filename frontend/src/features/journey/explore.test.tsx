import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import type { JourneyOutline } from '@/api';
import { buildExploreTree, flatCards, isOffPath, neighbours } from './exploreTree';

const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, string>) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k) => vars?.[k] ?? '');
    },
    i18n: { language: lang.current },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/SourcesPanel', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from '@/pages/LearnPlayer';

const ref = (id: number, completed = false) => ({ id, card_id: `c${id}`, title: `Card ${id}`, card_type: 'knowledge', phase: null, completed });
const outline = {
  course: { id: 1, slug: 'js', title: 'JS Essentials' },
  unlock_policy: 'sequential',
  mastery_threshold: 0.8,
  next_card_id: 12,
  modules: [{
    id: 1, title: 'Module A', position: 1, status: 'in_progress', mastery: 0,
    lessons: [
      { id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0.3, locked_reason: null, cards: [ref(11, true), ref(12), ref(13)] },
      { id: 2, title: 'Loops', position: 2, status: 'locked', mastery: 0, locked_reason: 'previous_lesson_incomplete', cards: [ref(21)] },
    ],
  }],
} as unknown as JourneyOutline;

const body = (id: number) => ({
  id, card_id: `c${id}`, title: `Card ${id}`, title_ar: '', type: 'knowledge', variant: '', phase: null,
  content: `Body of card ${id}`, content_ar: '', details: {}, details_ar: {},
});

function renderAt(url: string) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.journeyApi.outline.mockResolvedValue({ data: outline });
  api.journeyApi.next.mockResolvedValue({ data: { card: { ...ref(12), lesson_id: 1 } } });
  api.journeyApi.card.mockImplementation((_s: string, id: number) => Promise.resolve({ data: body(id) }));
});

describe('explore tree (pure)', () => {
  const tree = buildExploreTree(outline, 12);
  it('marks done, current, open and locked cards', () => {
    const states = Object.fromEntries(flatCards(tree).map(c => [c.id, c.state]));
    expect(states).toEqual({ 11: 'done', 12: 'current', 13: 'open', 21: 'locked' });
  });
  it('marks the guided next card as next when it is not the one on screen', () => {
    const states = Object.fromEntries(flatCards(buildExploreTree(outline, 11)).map(c => [c.id, c.state]));
    expect(states[12]).toBe('next');
  });
  it('gives neighbours in guided order and hides a locked one', () => {
    expect(neighbours(tree, 12).prev?.id).toBe(11);
    expect(neighbours(tree, 12).next?.id).toBe(13);
    expect(neighbours(tree, 13).next).toBeNull();
    expect(neighbours(tree, 11).prev).toBeNull();
  });
  it('is off path only when the card differs from the guided next card', () => {
    expect(isOffPath(outline, 12)).toBe(false);
    expect(isOffPath(outline, 11)).toBe(true);
    expect(isOffPath({ ...outline, next_card_id: null }, 11)).toBe(false);
  });
});

describe('LearnPlayer guided path and explore map', () => {
  it('shows the guided next card, with no return button and the map states', async () => {
    renderAt('/learn/js');
    expect(await screen.findByText('Body of card 12')).toBeTruthy();
    expect(screen.queryByRole('button', { name: en.learn.explore.returnToPath })).toBeNull();
    const map = screen.getByRole('navigation', { name: en.learn.sidebar });
    expect(within(map).getByRole('button', { name: /Card 11/ }).textContent).toContain(en.learn.explore.state.done);
    expect(within(map).getByRole('button', { name: /Card 12/ }).getAttribute('aria-current')).toBe('step');
    expect((within(map).getByRole('button', { name: /Card 21/ }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('goes next and back in the guided order', async () => {
    renderAt('/learn/js');
    await screen.findByText('Body of card 12');
    fireEvent.click(screen.getByRole('button', { name: en.learn.explore.next }));
    expect(await screen.findByText('Body of card 13')).toBeTruthy();
    expect(api.journeyApi.card).toHaveBeenLastCalledWith('js', 13);
    // last open card: the next one is locked, so Next is disabled
    expect((screen.getByRole('button', { name: en.learn.explore.next }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByRole('button', { name: en.learn.explore.back }));
    expect(await screen.findByText('Body of card 12')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.learn.explore.back }));
    expect(await screen.findByText('Body of card 11')).toBeTruthy();
    expect((screen.getByRole('button', { name: en.learn.explore.back }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('opens a card from the map, then Return to path goes back to the guided card', async () => {
    renderAt('/learn/js');
    await screen.findByText('Body of card 12');
    const map = screen.getByRole('navigation', { name: en.learn.sidebar });
    fireEvent.click(within(map).getByRole('button', { name: /Card 11/ }));
    expect(await screen.findByText('Body of card 11')).toBeTruthy();
    expect(screen.getByText(/You are off your guided path. Next: Card 12/)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.learn.explore.returnToPath }));
    expect(await screen.findByText('Body of card 12')).toBeTruthy();
    expect(screen.queryByRole('button', { name: en.learn.explore.returnToPath })).toBeNull();
  });

  it('opens the card named in ?card=', async () => {
    renderAt('/learn/js?card=13');
    expect(await screen.findByText('Body of card 13')).toBeTruthy();
    expect(screen.getByRole('button', { name: en.learn.explore.returnToPath })).toBeTruthy();
  });

  it('a locked card in ?card= shows the reason and no card body, and keeps the way back', async () => {
    api.journeyApi.card.mockImplementation((_s: string, id: number) =>
      id === 21 ? Promise.reject({ response: { status: 423, data: { reason: 'previous_lesson_incomplete' } } }) : Promise.resolve({ data: body(id) }));
    renderAt('/learn/js?card=21');
    expect(await screen.findByText(en.learn.lockedTitle)).toBeTruthy();
    expect(screen.queryByRole('button', { name: en.learn.submit })).toBeNull();
    expect(screen.queryByRole('button', { name: en.learn.gotIt })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.explore.returnToPath }));
    expect(await screen.findByText('Body of card 12')).toBeTruthy();
  });

  it('renders Arabic labels and mirrors the arrows for RTL', async () => {
    lang.current = 'ar';
    renderAt('/learn/js?card=11');
    expect(await screen.findByText('Body of card 11')).toBeTruthy();
    expect(screen.getByRole('button', { name: ar.learn.explore.returnToPath })).toBeTruthy();
    const nextBtn = screen.getByRole('button', { name: ar.learn.explore.next });
    expect(nextBtn.querySelector('svg')?.getAttribute('class')).toContain('rtl:rotate-180');
    const map = screen.getByRole('navigation', { name: ar.learn.sidebar });
    expect(map.className).toContain('md:border-e'); // logical edge, flips with direction
    expect(within(map).getByRole('button', { name: /Card 11/ }).className).toContain('text-start');
  });

  it('has the same explore keys in Arabic', () => {
    expect(Object.keys(ar.learn.explore).sort()).toEqual(Object.keys(en.learn.explore).sort());
    expect(Object.keys(ar.learn.explore.state).sort()).toEqual(Object.keys(en.learn.explore.state).sort());
  });
});
