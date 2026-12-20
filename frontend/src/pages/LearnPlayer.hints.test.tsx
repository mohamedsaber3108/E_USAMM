import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((x, k) => (x as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v.replace(/\{\{(\w+)\}\}/g, (_m, k) => String(o?.[k] ?? '')) : key;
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
const hints = vi.hoisted(() => ({ next: vi.fn() }));
vi.mock('@/api/p27/hints', async () => {
  const actual = await vi.importActual<typeof import('@/api/p27/hints')>('@/api/p27/hints');
  return { ...actual, hintsApi: hints };
});

import LearnPlayer from './LearnPlayer';

const outline = {
  course: { id: 1, slug: 'js', title: 'JS' }, unlock_policy: 'sequential', mastery_threshold: 0.8, next_card_id: 11,
  modules: [{ id: 1, title: 'M', position: 1, status: 'in_progress', mastery: 0, lessons: [
    { id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0, locked_reason: null, cards: [] },
  ] }],
};
const quiz = { card: { id: 11, card_id: 'q1', title: 'Pick one', card_type: 'quiz', phase: null, lesson_id: 1 } };
const quizBody = {
  id: 11, card_id: 'q1', title: 'Pick one', title_ar: '', type: 'quiz', variant: '', phase: null,
  content: 'What is let?', content_ar: '', details: { options: ['A keyword', 'A fruit'] }, details_ar: {},
};
const result = {
  card_id: 11, is_correct: false, score: 0, feedback: 'because', attempts: 1, lesson: null, next_card_id: null,
  review_card_id: null, next_step: null, mastery_delta: null,
};

function renderPlayer() {
  return render(
    <MemoryRouter initialEntries={['/learn/js']}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.next.mockResolvedValue({ data: quiz });
  api.journeyApi.card.mockResolvedValue({ data: quizBody });
  api.journeyApi.attempt.mockResolvedValue({ data: result });
  hints.next.mockResolvedValue({ data: { card_id: 11, level: 1, of: 2, kind: 'hint', text: 'Think about keywords.', text_ar: '', text_ar_is_fallback: true, last: false, variant: 'default' } });
});

describe('LearnPlayer hint wiring (P27-04b)', () => {
  it('flag on: a hint is asked for the open card, and the attempt body is unchanged', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: { ...outline, hint_ladders: true } });
    renderPlayer();
    fireEvent.click(await screen.findByRole('button', { name: en.p27Hints.show }));
    expect(await screen.findByText('Think about keywords.')).toBeTruthy();
    expect(hints.next).toHaveBeenCalledWith('js', 11);
    fireEvent.click(screen.getByRole('radio', { name: 'A fruit' }));
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 1 }));
    expect(screen.getByText('Think about keywords.')).toBeTruthy(); // steps stay after the answer
    expect(screen.queryByRole('button', { name: en.p27Hints.next })).toBeNull(); // but no new ask
  });

  it('flag off or absent: no hint UI and no call', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outline });
    renderPlayer();
    expect(await screen.findByText('What is let?')).toBeTruthy();
    expect(screen.queryByTestId('hint-ladder')).toBeNull();
    expect(hints.next).not.toHaveBeenCalled();
  });
});
