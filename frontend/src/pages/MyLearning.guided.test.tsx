import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, fallback?: unknown) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : typeof fallback === 'string' ? fallback : key;
    },
    i18n: { language: lang.current },
  }),
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { first_name: 'Sam' }, isAuthenticated: true, isLoading: false }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/StreakWidget', () => ({ default: () => null }));
vi.mock('@/components/MasarSuggestions', () => ({ default: () => null }));
vi.mock('@/components/QuickActions', () => ({ default: () => null }));
vi.mock('@/components/LevelProgress', () => ({ default: () => null }));
vi.mock('@/components/LearningOnboardingModal', () => ({ default: () => null }));

const api = vi.hoisted(() => ({
  enrollmentsApi: { fetchMyCourses: vi.fn(), fetchMyProgress: vi.fn() },
  analyticsApi: { getMyStats: vi.fn() },
  bundlesApi: { fetchMyBundles: vi.fn() },
  journeyApi: { outline: vi.fn() },
}));
vi.mock('@/api', () => api);

import MyLearning from './MyLearning';

const enrollment = (id: number, slug: string, version: number, progress: number) => ({
  id, course: id, course_title: `Course ${slug}`, course_slug: slug, course_thumbnail: null, course_category: 'Cat',
  course_total_cards: 10, course_total_points: 100, course_structure_version: version, status: 'active',
  progress_percentage: progress, cards_revealed: 0, points_earned: 0, enrolled_at: '2026-01-01', last_accessed_at: '2026-01-02', completed_at: null,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}><MemoryRouter><MyLearning /></MemoryRouter></QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  localStorage.setItem('onboarding_completed', '1');
  api.enrollmentsApi.fetchMyCourses.mockResolvedValue({
    data: { results: [enrollment(1, 'v2-new', 2, 0), enrollment(2, 'v2-going', 2, 40), enrollment(3, 'v1-old', 1, 10)] },
  });
  api.enrollmentsApi.fetchMyProgress.mockResolvedValue({ data: { total_enrollments: 3, completed_courses: 0, in_progress: 3, total_points: 0, total_cards_revealed: 0, avg_progress: 0 } });
  api.analyticsApi.getMyStats.mockResolvedValue({ data: {} });
  api.bundlesApi.fetchMyBundles.mockResolvedValue({ data: [] });
  api.journeyApi.outline.mockResolvedValue({ data: {} });
});

const hrefs = () => screen.getAllByRole('link').map(a => a.getAttribute('href'));

describe('MyLearning guided path entry', () => {
  it('links v2 courses to /learn with Start or Continue, and keeps /player for v1', async () => {
    renderPage();
    expect(await screen.findByRole('link', { name: en.learn.entry.start })).toBeTruthy();
    expect(await screen.findByRole('link', { name: en.learn.entry.continue })).toBeTruthy();
    await waitFor(() => expect(hrefs()).toContain('/learn/v2-new'));
    expect(hrefs()).toContain('/learn/v2-going');
    expect(hrefs()).toContain('/player/v1-old');
    expect(hrefs()).not.toContain('/learn/v1-old');
    expect(api.journeyApi.outline).not.toHaveBeenCalledWith('v1-old');
  });

  it('keeps the classic /player button for a v2 course when the journey answers 404', async () => {
    api.journeyApi.outline.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    await waitFor(() => expect(api.journeyApi.outline).toHaveBeenCalledWith('v2-new'));
    await waitFor(() => expect(hrefs()).toContain('/player/v2-new'));
    expect(hrefs()).not.toContain('/learn/v2-new');
    expect(screen.queryByRole('link', { name: en.learn.entry.start })).toBeNull();
  });

  it('shows the Arabic labels', async () => {
    lang.current = 'ar';
    renderPage();
    expect(await screen.findByRole('link', { name: ar.learn.entry.start })).toBeTruthy();
    expect(await screen.findByRole('link', { name: ar.learn.entry.continue })).toBeTruthy();
  });

  it('has the same entry and nav keys in Arabic', () => {
    expect(Object.keys(ar.learn.entry).sort()).toEqual(Object.keys(en.learn.entry).sort());
    expect(typeof en.nav.myPath).toBe('string');
    expect(typeof ar.nav.myPath).toBe('string');
  });
});
