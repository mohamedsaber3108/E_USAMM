import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import type { Enrollment } from '@/api';

const mocks = vi.hoisted(() => ({ fetch: vi.fn(), outline: vi.fn() }));
const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('@/api', () => ({ enrollmentsApi: { fetchMyCourses: mocks.fetch }, journeyApi: { outline: mocks.outline } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], lang.current === 'ar' ? ar : en);
      return typeof v === 'string' ? v.replace('{{pct}}', String(opts?.pct ?? '')) : key;
    },
  }),
}));

import ContinueLearningCard from './ContinueLearningCard';
import { pickContinue } from '@/lib/continueLearning';

const enr = (id: number, extra: Partial<Enrollment>): Enrollment => ({
  id, course: id, course_title: `Course ${id}`, course_slug: `course-${id}`, course_thumbnail: null,
  course_category: 'x', course_total_cards: 10, course_total_points: 100, status: 'active',
  progress_percentage: 30, cards_revealed: 3, points_earned: 30, enrolled_at: '2026-11-01T00:00:00Z',
  last_accessed_at: '2026-11-10T00:00:00Z', completed_at: null, ...extra,
});

function renderCard() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><ContinueLearningCard /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.fetch.mockReset();
  mocks.outline.mockReset();
  mocks.outline.mockResolvedValue({ data: {} });
  lang.current = 'en';
});

describe('pickContinue (FE-23)', () => {
  it('picks the unfinished course touched last', () => {
    const list = [enr(1, { last_accessed_at: '2026-11-10T00:00:00Z' }), enr(2, { last_accessed_at: '2026-11-20T00:00:00Z' })];
    expect(pickContinue(list)?.id).toBe(2);
  });

  it('skips finished courses', () => {
    const list = [enr(1, {}), enr(2, { status: 'completed', progress_percentage: 100, last_accessed_at: '2026-11-30T00:00:00Z' })];
    expect(pickContinue(list)?.id).toBe(1);
  });

  it('skips dropped courses', () => {
    const list = [enr(1, {}), enr(2, { status: 'dropped', last_accessed_at: '2026-11-30T00:00:00Z' })];
    expect(pickContinue(list)?.id).toBe(1);
  });

  it('accepts progress sent as a string and a missing last-opened date', () => {
    const list = [
      enr(1, { progress_percentage: '45.00' as unknown as number, last_accessed_at: '' as unknown as string }),
      enr(2, { progress_percentage: '100.00' as unknown as number }),
    ];
    expect(pickContinue(list)?.id).toBe(1);
  });

  it('returns null when nothing is open', () => {
    expect(pickContinue([enr(1, { status: 'completed', progress_percentage: 100 })])).toBeNull();
    expect(pickContinue([])).toBeNull();
  });
});

describe('ContinueLearningCard', () => {
  it('shows the course, its progress and a link to the player', async () => {
    mocks.fetch.mockResolvedValue({ data: { count: 1, next: null, previous: null, results: [enr(7, { progress_percentage: 42 })] } });
    renderCard();
    expect(await screen.findByText('Course 7')).toBeTruthy();
    expect(screen.getByRole('progressbar').getAttribute('aria-valuenow')).toBe('42');
    expect(screen.getByRole('link', { name: en.dashboard.continue.button }).getAttribute('href')).toBe('/player/course-7');
    expect(mocks.fetch).toHaveBeenCalledWith({ order: 'recent' });
  });

  it('v2 course: the button goes to the guided path once the journey answers', async () => {
    mocks.fetch.mockResolvedValue({ data: { results: [enr(8, { course_structure_version: 2 })] } });
    renderCard();
    await screen.findByText('Course 8');
    await waitFor(() =>
      expect(screen.getByRole('link', { name: en.dashboard.continue.button }).getAttribute('href')).toBe('/learn/course-8'));
    expect(mocks.outline).toHaveBeenCalledWith('course-8');
  });

  it('v2 course whose journey answers 404 (flag off): the button goes to the player', async () => {
    mocks.outline.mockRejectedValue({ response: { status: 404 } });
    mocks.fetch.mockResolvedValue({ data: { results: [enr(9, { course_structure_version: 2 })] } });
    renderCard();
    await screen.findByText('Course 9');
    await waitFor(() => expect(mocks.outline).toHaveBeenCalledWith('course-9'));
    expect(screen.getByRole('link', { name: en.dashboard.continue.button }).getAttribute('href')).toBe('/player/course-9');
  });

  it('v1 course: the button goes to the player and the journey is never called', async () => {
    mocks.fetch.mockResolvedValue({ data: { results: [enr(10, { course_structure_version: 1 })] } });
    renderCard();
    await screen.findByText('Course 10');
    expect(screen.getByRole('link', { name: en.dashboard.continue.button }).getAttribute('href')).toBe('/player/course-10');
    expect(mocks.outline).not.toHaveBeenCalled();
  });

  it('empty state: a link to /courses, and no card', async () => {
    mocks.fetch.mockResolvedValue({ data: { count: 0, next: null, previous: null, results: [] } });
    renderCard();
    expect(await screen.findByText(en.dashboard.continue.empty)).toBeTruthy();
    expect(screen.getByRole('link', { name: en.dashboard.continue.browse }).getAttribute('href')).toBe('/courses');
    expect(screen.queryByTestId('continue-learning')).toBeNull();
  });

  it('shows nothing (no wrong empty state) while the request fails', async () => {
    mocks.fetch.mockRejectedValue(new Error('network'));
    renderCard();
    await new Promise((r) => setTimeout(r, 20));
    expect(screen.queryByTestId('continue-learning-empty')).toBeNull();
  });

  it('renders in Arabic with logical (RTL-safe) layout classes', async () => {
    lang.current = 'ar';
    mocks.fetch.mockResolvedValue({ data: { results: [enr(11, {})] } });
    renderCard();
    const link = await screen.findByRole('link', { name: ar.dashboard.continue.button });
    expect(link.getAttribute('href')).toBe('/player/course-11');
    const html = (await screen.findByTestId('continue-learning')).outerHTML;
    expect(html).toContain('min-w-0'); // layout uses flex gap, no side-specific margins (guarded by rtl-guard.test)
    expect(html).not.toMatch(/\b[mp][lr]-\d/);
  });

  it('has the same strings in Arabic', () => {
    expect(Object.keys(ar.dashboard.continue).sort()).toEqual(Object.keys(en.dashboard.continue).sort());
  });
});
