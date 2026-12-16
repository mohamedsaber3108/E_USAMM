import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminAIInsights from './AdminAIInsights';
import { aiInsightsApi } from '@/api';
import { ADMIN_NAV_GROUPS } from '@/admin/design/navConfig';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;
let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o ? `${key} ${JSON.stringify(o)}` : key),
    i18n: { language: mockLang },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api', () => ({
  aiInsightsApi: { searchQueries: vi.fn(), courseHealth: vi.fn() },
}));

const health = {
  course_id: 4, title: 'SQL basics', title_ar: 'أساسيات SQL', day: '2026-12-07',
  issues: ['stale', 'bad_questions'], stale_days: 200, enrolled: 0, completed: 0, bad_card_ids: [11, 12],
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/ai-control/insights']}>
        <Routes>
          <Route path="/admin/ai-control/insights" element={<AdminAIInsights />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

describe('AdminAIInsights', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: true };
    mockLang = 'en';
    Object.values(aiInsightsApi).forEach((f) => vi.mocked(f).mockReset());
  });

  it('has the same keys in en and ar, and a nav label in both', () => {
    const e = en as unknown as Record<string, Record<string, unknown>>;
    const a = ar as unknown as Record<string, Record<string, unknown>>;
    expect(keysDeep(a.adminAIInsights).sort()).toEqual(keysDeep(e.adminAIInsights).sort());
    const nav = (x: Record<string, Record<string, unknown>>) => (x.adminNav as { items: Record<string, string> }).items;
    expect(nav(e).aiInsights).toBeTruthy();
    expect(nav(a).aiInsights).toBeTruthy();
  });

  it('is linked from the admin navigation', () => {
    const paths = ADMIN_NAV_GROUPS.flatMap((g) => g.items.map((i) => i.path));
    expect(paths).toContain('/admin/ai-control/insights');
  });

  it('shows searches and courses with issues', async () => {
    vi.mocked(aiInsightsApi.searchQueries).mockResolvedValue({
      data: { enabled: true, days: 30, results: [{ query: 'python', count: 7 }] },
    } as never);
    vi.mocked(aiInsightsApi.courseHealth).mockResolvedValue({ data: { enabled: true, results: [health] } } as never);
    renderPage();
    expect(await screen.findByText('python')).toBeDefined();
    expect(screen.getByText('7')).toBeDefined();
    expect(await screen.findByText('SQL basics')).toBeDefined();
    expect(screen.getByText('adminAIInsights.issue.stale')).toBeDefined();
    expect(screen.getByText('adminAIInsights.issue.bad_questions')).toBeDefined();
  });

  it('has the same p27Doer keys in en and ar', () => {
    const e = en as unknown as Record<string, Record<string, unknown>>;
    const a = ar as unknown as Record<string, Record<string, unknown>>;
    expect(keysDeep(e.p27Doer).length).toBeGreaterThan(0);
    expect(keysDeep(a.p27Doer).sort()).toEqual(keysDeep(e.p27Doer).sort());
  });

  it('shows the doing share and the low badge', async () => {
    vi.mocked(aiInsightsApi.searchQueries).mockResolvedValue({ data: { enabled: true, days: 30, results: [] } } as never);
    vi.mocked(aiInsightsApi.courseHealth).mockResolvedValue({
      data: { enabled: true, results: [{ ...health, issues: [], doer_ratio: 0.25, doer_low: true, doer_self_reported_n: 2 }] },
    } as never);
    renderPage();
    expect(await screen.findByText('p27Doer.low')).toBeDefined();
    expect(screen.getByTestId('p27-doer-ratio').textContent).toContain('"percent":25');
    expect(screen.getByTestId('p27-doer-ratio').textContent).toContain('p27Doer.selfReported');
  });

  it('shows no doing share when the row has none', async () => {
    vi.mocked(aiInsightsApi.searchQueries).mockResolvedValue({ data: { enabled: true, days: 30, results: [] } } as never);
    vi.mocked(aiInsightsApi.courseHealth).mockResolvedValue({
      data: { enabled: true, results: [{ ...health, doer_ratio: null, doer_low: false }] },
    } as never);
    renderPage();
    expect(await screen.findByText('SQL basics')).toBeDefined();
    expect(screen.queryByTestId('p27-doer-ratio')).toBeNull();
    expect(screen.queryByText('p27Doer.low')).toBeNull();
  });

  it('shows the Arabic course title in Arabic', async () => {
    mockLang = 'ar';
    vi.mocked(aiInsightsApi.searchQueries).mockResolvedValue({ data: { enabled: true, days: 30, results: [] } } as never);
    vi.mocked(aiInsightsApi.courseHealth).mockResolvedValue({ data: { enabled: true, results: [health] } } as never);
    renderPage();
    expect(await screen.findByText('أساسيات SQL')).toBeDefined();
    expect(screen.getByTestId('aii-root').getAttribute('dir')).toBe('rtl');
  });

  it('says when each switch is off and when there is nothing to show', async () => {
    vi.mocked(aiInsightsApi.searchQueries).mockResolvedValue({ data: { enabled: false, days: 30, results: [] } } as never);
    vi.mocked(aiInsightsApi.courseHealth).mockResolvedValue({ data: { enabled: false, results: [] } } as never);
    renderPage();
    expect(await screen.findByText('adminAIInsights.searchOff')).toBeDefined();
    expect(await screen.findByText('adminAIInsights.healthOff')).toBeDefined();
    expect(screen.getByText('adminAIInsights.searchEmpty')).toBeDefined();
    expect(screen.getByText('adminAIInsights.healthEmpty')).toBeDefined();
  });

  it('shows an error when a report fails to load', async () => {
    vi.mocked(aiInsightsApi.searchQueries).mockRejectedValue(new Error('x'));
    vi.mocked(aiInsightsApi.courseHealth).mockRejectedValue(new Error('x'));
    renderPage();
    await waitFor(() => expect(screen.getAllByRole('alert').length).toBe(2));
  });

  it('sends a non-admin home', async () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(await screen.findByTestId('home')).toBeDefined();
    expect(aiInsightsApi.searchQueries).not.toHaveBeenCalled();
  });
});
