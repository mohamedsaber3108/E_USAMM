import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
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
  journeyApi: { outline: vi.fn(), next: vi.fn(), attempt: vi.fn(), card: vi.fn(), completeBeat: vi.fn() },
  coursesApi: { fetchContent: vi.fn() },
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

const outline = { course: { id: 1, slug: 'js', title: 'JS' }, unlock_policy: 'sequential', mastery_threshold: 0.8, next_card_id: 11, modules: [] };
const next = { card: { id: 11, card_id: 'k1', title: 'Card', card_type: 'knowledge', phase: null, lesson_id: 1 } };
const label = (e: string, a: string) => ({ en: e, ar: a });
const beat = (id: string, text: string) => ({ id, block: 'explainer_canvas', text: label(text, text), ops: [], reveal: 'auto' });
const plain = {
  id: 11, card_id: 'k1', title: 'Card', title_ar: '', type: 'knowledge', variant: '', phase: null,
  content: 'Plain body', content_ar: '', details: {}, details_ar: {},
};
const withScene = {
  ...plain,
  experience: {
    version: 1,
    spec: {
      elements: [{ id: 'e0', kind: 'box', x: 0, y: 0, style: 'primary', label: label('A', 'ا') }],
      beats: [beat('b0', 'Scene one'), beat('b1', 'Scene two'), beat('b2', 'Scene three')],
    },
  },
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
  api.journeyApi.completeBeat.mockResolvedValue({ data: {} });
});

describe('LearnPlayer with a card scene', () => {
  it('a card with no experience shows its plain body, as before', async () => {
    api.journeyApi.card.mockResolvedValue({ data: plain });
    renderPage();
    expect(await screen.findByText('Plain body')).toBeTruthy();
    expect(screen.queryByTestId('experience-card')).toBeNull();
  });

  it('a card with a published scene shows the beat player and steps through it', async () => {
    api.journeyApi.card.mockResolvedValue({ data: withScene });
    renderPage();
    expect(await screen.findByText('Scene one')).toBeTruthy();
    expect(screen.queryByText('Plain body')).toBeNull();
    fireEvent.click(within(screen.getByTestId('experience-card')).getByRole('button', { name: en.learn.experience.next }));
    expect(await screen.findByText('Scene two')).toBeTruthy();
  });
});
