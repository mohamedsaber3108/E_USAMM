import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import startSrc from '@/features/journey/LessonFlow.tsx?raw';

const lang = vi.hoisted(() => ({ value: 'en' }));

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const dict = lang.value === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      if (typeof v !== 'string') return key;
      return v.replace(/\{\{(\w+)\}\}/g, (_, k) => String(opts?.[k] ?? ''));
    },
    i18n: { language: lang.value },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const lessonInfo = {
  estimated_min: 7,
  summary: 'Use let for values that change.',
  summary_ar: 'استخدم let للقيم المتغيرة.',
  objectives: [{ text: 'Declare a variable', text_ar: 'أعلن متغيرًا', bloom_level: 'apply' }],
};
const outlineWith = (extra: Record<string, unknown>) => ({
  course: { id: 1, slug: 'js', title: 'JS Essentials' },
  unlock_policy: 'free',
  mastery_threshold: 0.8,
  next_card_id: 11,
  modules: [{
    id: 1, title: 'Module A', position: 1, status: 'in_progress', mastery: 0,
    lessons: [
      { id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0, locked_reason: null, ...extra,
        cards: [{ id: 11, card_id: 'k1', title: 'Intro', card_type: 'knowledge', phase: null }] },
      { id: 2, title: 'Loops', position: 2, status: 'available', mastery: 0, locked_reason: null,
        cards: [{ id: 21, card_id: 'k2', title: 'For', card_type: 'knowledge', phase: null }] },
    ],
  }],
});
const next = { card: { id: 11, card_id: 'k1', title: 'Intro', card_type: 'knowledge', phase: null, lesson_id: 1 } };
const cardBody = { id: 11, card_id: 'k1', title: 'Intro', title_ar: '', type: 'knowledge', variant: '', phase: null, content: 'Body', content_ar: '', details: {}, details_ar: {} };

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/learn/js']}>
      <Routes>
        <Route path="/learn/:slug" element={<LearnPlayer />} />
        <Route path="/player/:slug" element={<p>classic player</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.value = 'en';
  api.journeyApi.next.mockResolvedValue({ data: next });
  api.journeyApi.card.mockResolvedValue({ data: cardBody });
});

describe('P01-S2-T01 lesson start and end screens', () => {
  it('ON: shows objectives, Bloom verb and time on the first card', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outlineWith(lessonInfo) });
    renderPage();
    expect(await screen.findByText(/Declare a variable/)).toBeTruthy();
    expect(screen.getByText(en.learn.flow.bloom.apply)).toBeTruthy();
    expect(screen.getByText(en.learn.flow.minutes.replace('{{count}}', '7'))).toBeTruthy();
  });

  it('ON, Arabic: shows the Arabic objective text and Arabic Bloom verb', async () => {
    lang.value = 'ar';
    api.journeyApi.outline.mockResolvedValue({ data: outlineWith(lessonInfo) });
    renderPage();
    expect(await screen.findByText(/أعلن متغيرًا/)).toBeTruthy();
    expect(screen.getByText(ar.learn.flow.bloom.apply)).toBeTruthy();
  });

  it('shows takeaways, mastery and the next lesson after the last card', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outlineWith(lessonInfo) });
    api.journeyApi.attempt.mockResolvedValue({ data: { card_id: 11, is_correct: null, feedback: null, attempts: 1, lesson: { id: 1, status: 'mastered', mastery: 1 }, next_card_id: 21 } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.learn.gotIt }));
    expect(await screen.findByText('Use let for values that change.')).toBeTruthy();
    expect(screen.getByText('Mastery: 100%')).toBeTruthy();
    expect(screen.getByText('Next lesson: Loops')).toBeTruthy();
  });

  it('OFF (older server, no lesson info): no start or end screen, card still works', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outlineWith({}) });
    api.journeyApi.attempt.mockResolvedValue({ data: { card_id: 11, is_correct: null, feedback: null, attempts: 1, lesson: null, next_card_id: 21 } });
    renderPage();
    expect(await screen.findByText('Body')).toBeTruthy();
    expect(screen.queryByText(new RegExp(en.learn.flow.startTitle))).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.gotIt }));
    expect(await screen.findByText(en.learn.flow.endTitle, { exact: false })).toBeTruthy();
    expect(screen.queryByText(en.learn.flow.takeaways)).toBeNull();
  });

  it('OFF (journey flag off, API 404): goes to the classic player', async () => {
    api.journeyApi.outline.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    expect(await screen.findByText('classic player')).toBeTruthy();
  });

  it('has EN and AR keys and no physical left or right classes', () => {
    expect(Object.keys(ar.learn.flow).sort()).toEqual(Object.keys(en.learn.flow).sort());
    expect(startSrc).not.toMatch(/\b(ml|mr|pl|pr)-\d|text-left|text-right/);
  });
});
