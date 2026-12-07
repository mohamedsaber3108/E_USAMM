import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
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
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: true }) }));
// jsdom has no scroll target: useScroll would throw "ref not hydrated" after the test ends
vi.mock('framer-motion', async (importActual) => {
  const actual = await importActual<typeof import('framer-motion')>();
  return { ...actual, useScroll: () => ({ scrollYProgress: actual.motionValue(0), scrollY: actual.motionValue(0) }) };
});
vi.mock('@/components/SEO', () => ({ default: () => null, buildCourseJsonLd: () => ({}) }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => null }));
vi.mock('@/api/client', () => ({ default: { get: vi.fn().mockResolvedValue({ data: [] }) } }));

const api = vi.hoisted(() => ({
  coursesApi: { fetchBySlug: vi.fn(), enroll: vi.fn(), fetchReviews: vi.fn() },
  journeyApi: { outline: vi.fn() },
}));
vi.mock('@/api', () => api);

import CourseDetail from './CourseDetail';

const course = (over: Record<string, unknown>) => ({
  id: 1, slug: 'js', title: 'JS', subtitle: '', description: 'd', difficulty: 'beginner', category: { id: 1, name: 'Cat' }, category_name: 'Cat',
  duration_hours: 2, total_cards: 10, total_points: 100, instructor_name: 'Ann', is_enrolled: true, user_progress: null,
  learning_outcomes: [], card_breakdown: { knowledge: 10 }, reviews_summary: { count: 0, average: 0 }, preview_cards: [],
  related_concepts: [], structure_version: 2, ...over,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/courses/js']}>
        <Routes><Route path="/courses/:slug" element={<CourseDetail />} /></Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.coursesApi.fetchReviews.mockResolvedValue({ data: { results: [] } });
  api.journeyApi.outline.mockResolvedValue({ data: {} });
});

describe('CourseDetail guided path entry', () => {
  it('shows Start guided path for an enrolled v2 course whose journey answers', async () => {
    api.coursesApi.fetchBySlug.mockResolvedValue({ data: course({}) });
    renderPage();
    const link = await screen.findByRole('link', { name: en.learn.entry.start });
    expect(link.getAttribute('href')).toBe('/learn/js');
    expect(screen.queryByRole('button', { name: new RegExp(en.courseDetail.continueLearning) })).toBeNull();
  });

  it('shows Continue guided path once there is progress, in Arabic too', async () => {
    lang.current = 'ar';
    api.coursesApi.fetchBySlug.mockResolvedValue({ data: course({ user_progress: { progress_percentage: 30, cards_revealed: 3, points_earned: 0, status: 'active' } }) });
    renderPage();
    expect(await screen.findByRole('link', { name: ar.learn.entry.continue })).toBeTruthy();
  });

  it('keeps the classic button when the journey answers 404', async () => {
    api.journeyApi.outline.mockRejectedValue({ response: { status: 404 } });
    api.coursesApi.fetchBySlug.mockResolvedValue({ data: course({}) });
    renderPage();
    expect(await screen.findByRole('button', { name: new RegExp(en.courseDetail.continueLearning) })).toBeTruthy();
    await waitFor(() => expect(api.journeyApi.outline).toHaveBeenCalledWith('js'));
    expect(screen.queryByRole('link', { name: en.learn.entry.start })).toBeNull();
  });

  it('keeps the classic button and never calls the journey for a v1 course', async () => {
    api.coursesApi.fetchBySlug.mockResolvedValue({ data: course({ structure_version: 1 }) });
    renderPage();
    expect(await screen.findByRole('button', { name: new RegExp(en.courseDetail.continueLearning) })).toBeTruthy();
    expect(api.journeyApi.outline).not.toHaveBeenCalled();
    expect(screen.queryByRole('link', { name: en.learn.entry.start })).toBeNull();
  });
});
