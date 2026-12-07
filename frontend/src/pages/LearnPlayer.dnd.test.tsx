import { describe, it, expect, vi, beforeEach } from 'vitest';
import { act, render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, vars?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars?.[k] ?? '')) : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/SourcesPanel', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const outline = { course: { id: 1, slug: 'js', title: 'JS' }, unlock_policy: 'sequential', mastery_threshold: 0.8, next_card_id: 11, modules: [] };
const next = { card: { id: 11, card_id: 'q1', title: 'Card', card_type: 'quiz', phase: null, lesson_id: 1 } };
const order = {
  id: 11, card_id: 'q1', title: 'Card', title_ar: '', type: 'quiz', variant: 'order_steps', phase: null, content: 'Order', content_ar: '',
  details: { items: [{ id: 'a', text: 'Mix' }, { id: 'b', text: 'Bake' }, { id: 'c', text: 'Serve' }] }, details_ar: {},
};
const match = {
  id: 11, card_id: 'q1', title: 'Card', title_ar: '', type: 'quiz', variant: 'match', phase: null, content: 'Match', content_ar: '',
  details: { left: [{ id: 'l1', text: 'Cat' }, { id: 'l2', text: 'Dog' }], right: [{ id: 'r1', text: 'Meow' }, { id: 'r2', text: 'Woof' }] }, details_ar: {},
};

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/learn/js']}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.outline.mockResolvedValue({ data: outline });
  api.journeyApi.next.mockResolvedValue({ data: next });
  api.journeyApi.attempt.mockResolvedValue({
    data: { card_id: 11, is_correct: false, score: 0.5, feedback: null, attempts: 1, lesson: null, next_card_id: null,
      per_option_feedback: [{ id: 'a', in_place: false }], explanation: 'Because.' },
  });
});

describe('LearnPlayer with order_steps and match', () => {
  it('submits the shown order as a list of ids, and shows the grade feedback', async () => {
    api.journeyApi.card.mockResolvedValue({ data: order });
    renderPage();
    await screen.findByText('Order');
    // Let the card's first-render effect (it offers the shown order as the answer) run before we move anything.
    await act(async () => {});
    const ids = { Mix: 'a', Bake: 'b', Serve: 'c' } as Record<string, string>;
    const shown = () => screen.getAllByRole('listitem').map(li => ids[Object.keys(ids).find(k => li.textContent?.includes(k)) as string]);
    const before = shown();
    fireEvent.click(screen.getByRole('button', { name: `Move ${Object.keys(ids).find(k => ids[k] === before[0])} down` }));
    const expected = [before[1], before[0], before[2]];
    // shortcut: wait for the move to show; on a slow CI runner the update lands after the click returns.
    await waitFor(() => expect(shown()).toEqual(expected));
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: expected }));
    expect(await screen.findByText(en.learn.dnd.notInPlace)).toBeTruthy();
  });

  it('can submit the shown order without a move', async () => {
    api.journeyApi.card.mockResolvedValue({ data: order });
    renderPage();
    await screen.findByText('Order');
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledTimes(1));
    const answer = api.journeyApi.attempt.mock.calls[0][2].answer as string[];
    expect([...answer].sort()).toEqual(['a', 'b', 'c']);
  });

  it('keeps submit off until a pair is chosen, then sends an id map', async () => {
    api.journeyApi.card.mockResolvedValue({ data: match });
    renderPage();
    await screen.findByText('Match');
    expect((screen.getByRole('button', { name: en.learn.submit }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(screen.getByRole('combobox', { name: 'Match for Cat' }), { target: { value: 'r2' } });
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: { l1: 'r2' } }));
  });
});
