import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import type { Enrollment } from '@/api';

const mocks = vi.hoisted(() => ({ fetch: vi.fn() }));
vi.mock('@/api', () => ({ enrollmentsApi: { fetchMyCourses: mocks.fetch } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, opts?: Record<string, unknown>) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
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

beforeEach(() => mocks.fetch.mockReset());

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

  it('renders nothing for a learner with no open course (no made-up content)', async () => {
    mocks.fetch.mockResolvedValue({ data: { count: 0, next: null, previous: null, results: [] } });
    renderCard();
    await new Promise((r) => setTimeout(r, 0));
    expect(screen.queryByTestId('continue-learning')).toBeNull();
  });

  it('has the same strings in Arabic', () => {
    expect(Object.keys(ar.dashboard.continue).sort()).toEqual(Object.keys(en.dashboard.continue).sort());
  });
});
