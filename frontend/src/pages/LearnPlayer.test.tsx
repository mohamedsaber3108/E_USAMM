import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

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
vi.mock('@/components/SourcesPanel', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const outline = {
  course: { id: 1, slug: 'js', title: 'JS Essentials' },
  unlock_policy: 'sequential',
  mastery_threshold: 0.8,
  next_card_id: 11,
  modules: [{
    id: 1, title: 'Module A', position: 1, status: 'in_progress', mastery: 0,
    lessons: [
      { id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0, locked_reason: null, cards: [] },
      { id: 2, title: 'Loops', position: 2, status: 'locked', mastery: 0, locked_reason: 'previous_lesson_incomplete', cards: [] },
    ],
  }],
};
const next = { card: { id: 11, card_id: 'q1', title: 'Pick one', card_type: 'quiz', phase: null, lesson_id: 1 } };
const cardBody = {
  id: 11, card_id: 'q1', title: 'Pick one', title_ar: '', type: 'quiz', variant: '', phase: null,
  content: 'What is let?', content_ar: '', details: { options: ['A keyword', 'A fruit'] }, details_ar: {},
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
  api.journeyApi.card.mockResolvedValue({ data: cardBody });
});

describe('LearnPlayer', () => {
  it('reads the card body from the journey card endpoint, not the course content', async () => {
    renderPage();
    expect(await screen.findByText('What is let?')).toBeTruthy();
    expect(screen.getByText('A keyword')).toBeTruthy();
    expect(api.journeyApi.card).toHaveBeenCalledWith('js', 11);
    expect(api.coursesApi.fetchContent).not.toHaveBeenCalled();
  });

  it('shows the sidebar from the outline and one card from next', async () => {
    renderPage();
    expect(await screen.findByText('Pick one')).toBeTruthy();
    expect(screen.getByText('Variables')).toBeTruthy();
    expect(screen.getByText('Loops')).toBeTruthy();
    expect(screen.getByText(en.learn.lockedReason.previous_lesson_incomplete)).toBeTruthy();
    expect(screen.getByText('A keyword')).toBeTruthy();
  });

  it('submits the chosen option as a number and shows the feedback', async () => {
    api.journeyApi.attempt.mockResolvedValue({ data: { card_id: 11, is_correct: true, feedback: 'Yes', attempts: 1, lesson: null, next_card_id: null } });
    renderPage();
    fireEvent.click(await screen.findByRole('radio', { name: 'A keyword' }));
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    await waitFor(() => expect(api.journeyApi.attempt).toHaveBeenCalledWith('js', 11, { answer: 0 }));
    expect(await screen.findByText(en.learn.correct)).toBeTruthy();
  });

  it('shows the locked message with its reason on 423', async () => {
    api.journeyApi.attempt.mockRejectedValue({ response: { status: 423, data: { reason: 'previous_lesson_not_mastered' } } });
    renderPage();
    fireEvent.click(await screen.findByRole('radio', { name: 'A fruit' }));
    fireEvent.click(screen.getByRole('button', { name: en.learn.submit }));
    expect(await screen.findByText(en.learn.lockedTitle)).toBeTruthy();
    expect(screen.getByText(en.learn.lockedReason.previous_lesson_not_mastered)).toBeTruthy();
  });

  it('on 404 redirects to the classic player with no error page', async () => {
    api.journeyApi.outline.mockRejectedValue({ response: { status: 404 } });
    render(
      <MemoryRouter initialEntries={['/learn/js']}>
        <Routes>
          <Route path="/learn/:slug" element={<LearnPlayer />} />
          <Route path="/player/:slug" element={<p>classic player</p>} />
        </Routes>
      </MemoryRouter>,
    );
    expect(await screen.findByText('classic player')).toBeTruthy();
    expect(screen.queryByText(en.learn.notAvailable)).toBeNull();
    expect(screen.queryByRole('alert')).toBeNull();
  });

  it.each([404, 423, undefined])('shows an error with retry when the card call fails (%s)', async (status) => {
    api.journeyApi.card.mockRejectedValueOnce(status ? { response: { status } } : new Error('network'));
    renderPage();
    expect(await screen.findByText(en.learn.failed)).toBeTruthy();
    expect(screen.queryByRole('radio')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.retry }));
    expect(await screen.findByText('What is let?')).toBeTruthy();
    expect(api.journeyApi.card).toHaveBeenCalledTimes(2);
  });

  it('has the same learn keys in Arabic', () => {
    const keys = (o: unknown, p = ''): string[] =>
      Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
        typeof v === 'object' && v ? keys(v, `${p}${k}.`) : [`${p}${k}`]);
    expect(keys(ar.learn).sort()).toEqual(keys(en.learn).sort());
  });
});
