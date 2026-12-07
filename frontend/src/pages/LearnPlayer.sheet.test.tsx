import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import sheetSrc from '@/features/journey/MapSheet.tsx?raw';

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

const outline = {
  course: { id: 1, slug: 'js', title: 'JS Essentials' },
  unlock_policy: 'free',
  mastery_threshold: 0.8,
  next_card_id: 11,
  modules: [{
    id: 1, title: 'Module A', position: 1, status: 'in_progress', mastery: 0,
    lessons: [{
      id: 1, title: 'Variables', position: 1, status: 'in_progress', mastery: 0, locked_reason: null,
      cards: [{ id: 11, card_id: 'k1', title: 'Intro', card_type: 'knowledge', phase: null }],
    }],
  }],
};
const cardBody = { id: 11, card_id: 'k1', title: 'Intro', title_ar: '', type: 'knowledge', variant: '', phase: null, content: 'Body', content_ar: '', details: {}, details_ar: {} };

function setWidth(narrow: boolean) {
  window.matchMedia = vi.fn().mockImplementation((query: string) => ({
    matches: narrow && query.includes('max-width: 767px'),
    media: query,
    addEventListener: () => {},
    removeEventListener: () => {},
  })) as unknown as typeof window.matchMedia;
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/learn/js']}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

const original = window.matchMedia;

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.outline.mockResolvedValue({ data: outline });
  api.journeyApi.next.mockResolvedValue({ data: { card: { id: 11, card_id: 'k1', title: 'Intro', card_type: 'knowledge', phase: null, lesson_id: 1 } } });
  api.journeyApi.card.mockResolvedValue({ data: cardBody });
});
afterEach(() => {
  window.matchMedia = original;
});

describe('P01-S2-T03 mobile bottom sheet', () => {
  it('wide screen: the lesson map is inline and there is no sheet button', async () => {
    setWidth(false);
    renderPage();
    expect(await screen.findByText('Body')).toBeTruthy();
    expect(screen.getByRole('navigation', { name: en.learn.sidebar })).toBeTruthy();
    expect(screen.queryByRole('button', { name: en.learn.flow.openLessons })).toBeNull();
  });

  it('under 768 px: the map is hidden until the button opens it as a sheet', async () => {
    setWidth(true);
    renderPage();
    expect(await screen.findByText('Body')).toBeTruthy();
    expect(screen.queryByRole('navigation', { name: en.learn.sidebar })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.learn.flow.openLessons }));
    expect(await screen.findByRole('dialog')).toBeTruthy();
    expect(screen.getByRole('navigation', { name: en.learn.sidebar })).toBeTruthy();
  });

  it('has no physical left or right classes', () => {
    expect(sheetSrc).not.toMatch(/\b(ml|mr|pl|pr)-\d|text-left|text-right/);
  });
});
