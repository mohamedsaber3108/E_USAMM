import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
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
}));
vi.mock('@/api', () => api);

import LearnPlayer from './LearnPlayer';

function outline(extra: Record<string, unknown>, moduleStatus: string) {
  return {
    course: { id: 1, slug: 'js', title: 'JS Essentials' },
    unlock_policy: 'sequential',
    mastery_threshold: 0.8,
    next_card_id: null,
    ...extra,
    modules: [{
      id: 7, title: 'Module A', position: 1, status: moduleStatus, mastery: 1,
      lessons: [{ id: 1, title: 'Variables', position: 1, status: 'completed', mastery: 1, locked_reason: null, cards: [] }],
    }],
  };
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/learn/js']}>
      <Routes><Route path="/learn/:slug" element={<LearnPlayer />} /></Routes>
    </MemoryRouter>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.journeyApi.next.mockResolvedValue({ data: { card: null } });
});

describe('LearnPlayer module check link (P02)', () => {
  it('links to the check when the flag is on and the module is done', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outline({ mastery_check_enabled: true }, 'completed') });
    renderPage();
    const link = await screen.findByRole('link', { name: /Take the module check/ });
    expect(link.getAttribute('href')).toBe('/learn/js/check/7');
  });

  it('shows no link when the flag is off, absent, or the module is not done', async () => {
    api.journeyApi.outline.mockResolvedValue({ data: outline({ mastery_check_enabled: false }, 'completed') });
    const first = renderPage();
    await screen.findByText('Variables');
    expect(screen.queryByRole('link', { name: /module check/ })).toBeNull();
    first.unmount();
    api.journeyApi.outline.mockResolvedValue({ data: outline({}, 'completed') });
    const second = renderPage();
    await screen.findByText('Variables');
    expect(screen.queryByRole('link', { name: /module check/ })).toBeNull();
    second.unmount();
    api.journeyApi.outline.mockResolvedValue({ data: outline({ mastery_check_enabled: true }, 'in_progress') });
    renderPage();
    await screen.findByText('Variables');
    expect(screen.queryByRole('link', { name: /module check/ })).toBeNull();
  });

  it('has English and Arabic masteryCheck strings with the same keys', () => {
    expect(Object.keys(ar.masteryCheck).sort()).toEqual(Object.keys(en.masteryCheck).sort());
    for (const v of Object.values(ar.masteryCheck)) expect(v.length).toBeGreaterThan(0);
  });
});
