import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import reviewSrc from '@/features/journey/ReviewGrid.tsx?raw';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const lesson = (id: number, title: string, status: string, summary = '') => ({
  id, title, position: id, status, mastery: 0, locked_reason: null, summary,
  cards: [{ id: id * 10, card_id: `c${id}`, title: `Card ${id}`, card_type: 'knowledge', phase: null }],
});
const outline = {
  course: { id: 1, slug: 'js', title: 'JS Essentials' },
  unlock_policy: 'free',
  mastery_threshold: 0.8,
  next_card_id: 30,
  modules: [{
    id: 1, title: 'Module A', position: 1, status: 'in_progress', mastery: 0,
    lessons: [lesson(1, 'Done lesson', 'mastered', 'Summary one'), lesson(2, 'Open lesson', 'in_progress'), lesson(3, 'Fresh lesson', 'available')],
  }],
};
const cardBody = { id: 30, card_id: 'c3', title: 'Card 3', title_ar: '', type: 'knowledge', variant: '', phase: null, content: 'Body', content_ar: '', details: {}, details_ar: {} };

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
  api.journeyApi.next.mockResolvedValue({ data: { card: { id: 30, card_id: 'c3', title: 'Card 3', card_type: 'knowledge', phase: null, lesson_id: 3 } } });
  api.journeyApi.card.mockResolvedValue({ data: cardBody });
});

describe('P01-S2-T02 review mode', () => {
  it('OFF by default: the learner sees the card, not the grid', async () => {
    renderPage();
    expect(await screen.findByText('Body')).toBeTruthy();
    expect(screen.queryByText(en.learn.flow.reviewTitle)).toBeNull();
  });

  it('ON: the grid lists completed lessons only and flips to the summary', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.learn.flow.reviewOn }));
    expect(screen.getByText(en.learn.flow.reviewTitle)).toBeTruthy();
    const grid = screen.getByText(en.learn.flow.reviewTitle).parentElement as HTMLElement;
    expect(grid.querySelectorAll('li').length).toBe(1);
    expect(grid.textContent).toContain('Done lesson');
    expect(grid.textContent).not.toContain('Open lesson');
    expect(grid.textContent).not.toContain('Fresh lesson');
    expect(screen.queryByText('Summary one')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.flow.flip }));
    expect(screen.getByText('Summary one')).toBeTruthy();
    expect(screen.queryByText('Body')).toBeNull();
  });

  it('toggling back returns to the card', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.learn.flow.reviewOn }));
    fireEvent.click(screen.getByRole('button', { name: en.learn.flow.reviewOff }));
    expect(await screen.findByText('Body')).toBeTruthy();
  });

  it('has no physical left or right classes', () => {
    expect(reviewSrc).not.toMatch(/\b(ml|mr|pl|pr)-\d|text-left|text-right/);
  });
});
