import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { ReactElement } from 'react';
import AdminNotifications from './AdminNotifications';
import AdminBundles from './AdminBundles';
import AdminCertificates from './AdminCertificates';
import AdminChallenges from './AdminChallenges';
import AdminContentStandards from './AdminContentStandards';
import AdminLearningPaths from './AdminLearningPaths';
import AdminRoadmaps from './AdminRoadmaps';
import AdminLeaderboardAnalytics, { normalizeAnalytics } from './AdminLeaderboardAnalytics';
import { listData } from '@/lib/listData';

// Admin list endpoints answer with a DRF page: {count, next, previous, results}.
// These tests feed that real shape and check the page draws the rows instead of crashing.

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, d?: unknown) => (typeof d === 'string' ? d : key),
    i18n: { language: 'en', dir: () => 'ltr' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

const get = vi.fn();
vi.mock('@/api/client', () => ({
  default: {
    get: (...a: unknown[]) => get(...a),
    post: vi.fn(),
    patch: vi.fn(),
    put: vi.fn(),
    delete: vi.fn(),
  },
}));

// One row whose every text field reads "Paged-<n>", so any rendered field can be found.
const row = (n: number) => {
  const s = `Paged-${n}`;
  return new Proxy(
    { id: n, is_active: true, is_read: false, created_at: '2026-01-01T00:00:00Z', status: 'valid' } as Record<string, unknown>,
    {
      get: (t, k: string) => (k in t ? t[k] : k === 'then' || k === 'toJSON' ? undefined : s),
    },
  );
};
const rows = [row(1), row(2)].map((r) => ({
  ...Object.fromEntries(
    [
      'notif_type', 'title', 'title_ar', 'name', 'name_ar', 'slug', 'description', 'email_type', 'subject',
      'recipient_email', 'user_email', 'domain', 'domain_name', 'skill_level', 'bundle_type', 'term_en', 'term_ar',
      'name_en', 'path_type', 'career_goal_title', 'certificate_id', 'action_type', 'source_name', 'target_name',
      'relationship_type', 'authority_tier', 'difficulty_level', 'goal_summary',
    ].map((k) => [k, r[k]]),
  ),
  id: r.id,
  is_active: true,
  is_read: false,
  active: true,
  created_at: '2026-01-01T00:00:00Z',
  status: 'valid',
  price: '10',
  original_price: '10',
  user: { id: 1, email: 'a@b.c', first_name: 'Paged', last_name: 'User', full_name: 'Paged User' },
  course: { id: 1, title: 'Paged course', slug: 'paged' },
}));
const page = { count: 2, next: null, previous: null, results: rows };

function renderPage(el: ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{el}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  get.mockReset();
  get.mockImplementation(async (url: string) => {
    if (url.includes('/stats')) return { data: { total: 2, unread: 1, by_type: {}, emails_sent: 0, emails_failed: 0 } };
    return { data: page };
  });
});

describe('listData', () => {
  it('takes a plain array, a DRF page, and anything else as empty', () => {
    expect(listData([1, 2])).toEqual([1, 2]);
    expect(listData({ count: 1, results: [3] })).toEqual([3]);
    expect(listData(undefined)).toEqual([]);
    expect(listData({ results: 'x' })).toEqual([]);
  });
});

describe('admin pages given a DRF page ({count, results})', () => {
  it('AdminNotifications draws the notification rows', async () => {
    renderPage(<AdminNotifications />);
    expect((await screen.findAllByText('Paged-1')).length).toBeGreaterThan(0);
  });

  it('AdminBundles draws both bundle lists', async () => {
    renderPage(<AdminBundles />);
    expect((await screen.findAllByText(/Paged-1/)).length).toBeGreaterThan(0);
  });

  it('AdminCertificates counts both lists', async () => {
    renderPage(<AdminCertificates />);
    expect((await screen.findAllByText(/Paged/)).length).toBeGreaterThan(0);
  });

  it('AdminChallenges draws the challenge cards', async () => {
    renderPage(<AdminChallenges />);
    expect((await screen.findAllByText(/Paged-1/)).length).toBeGreaterThan(0);
  });

  it('AdminContentStandards draws the standards', async () => {
    renderPage(<AdminContentStandards />);
    expect((await screen.findAllByText(/Paged/)).length).toBeGreaterThan(0);
  });

  it('AdminLearningPaths draws the paths', async () => {
    renderPage(<AdminLearningPaths />);
    expect((await screen.findAllByText(/Paged-1/)).length).toBeGreaterThan(0);
  });

  it('AdminRoadmaps draws the goals', async () => {
    renderPage(<AdminRoadmaps />);
    expect((await screen.findAllByText(/Paged-1/)).length).toBeGreaterThan(0);
  });
});

describe('AdminLeaderboardAnalytics with the real API shape', () => {
  const real = {
    period: 'monthly',
    since: '2026-01-01T00:00:00Z',
    summary: { total_active_users: 4, total_xp_awarded: 900, total_transactions: 9, total_badges_earned: 2, avg_xp_per_user: 225 },
    xp_distribution: { '0': 0, '1-100': 3, '101-500': 1, '501-1000': 0, '1001+': 0 },
    top_movers: [{ user_id: 7, username: 'sara', name: 'Sara Ali', xp_gained: 500, level: 5 }],
    xp_by_source: [{ source: 'lesson', total: 400, count: 8 }],
  };

  it('maps summary, bucket object and movers', () => {
    const n = normalizeAnalytics(real);
    expect(n.engagement.total_active_users).toBe(4);
    expect(n.xp_distribution).toEqual([
      { range: '0', count: 0 }, { range: '1-100', count: 3 }, { range: '101-500', count: 1 },
      { range: '501-1000', count: 0 }, { range: '1001+', count: 0 },
    ]);
    expect(n.top_movers[0]).toMatchObject({ full_name: 'Sara Ali', current_level: 5 });
  });

  it('survives an empty body', () => {
    const n = normalizeAnalytics({});
    expect(n.xp_distribution).toEqual([]);
    expect(n.engagement.total_xp_awarded).toBe(0);
  });

  it('renders the page', async () => {
    get.mockImplementation(async () => ({ data: real }));
    renderPage(<AdminLeaderboardAnalytics />);
    await waitFor(() => expect(screen.getByText('Sara Ali')).toBeTruthy());
    expect(screen.getByText('1-100')).toBeTruthy();
  });
});
