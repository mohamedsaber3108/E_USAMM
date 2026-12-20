import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { ReactElement } from 'react';
import ar8ben from '@/i18n/modules/ar8b.en.json';
import ar8bar from '@/i18n/modules/ar8b.ar.json';
import enBase from '@/i18n/en.json';
import arBase from '@/i18n/ar.json';
import Dashboard from './Dashboard';
import KnowledgeActivationPanel from '@/components/admin/KnowledgeActivationPanel';
import KnowledgeIngestionPanel from '@/components/admin/KnowledgeIngestionPanel';
import { ChartContainer, ChartTooltipContent } from '@/components/ui/chart';

// AR8b: Dashboard, chart tooltip and Knowledge panels in Arabic, from the real side files.

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn(), lang: 'ar' }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  const dicts: Any[] =
    mocks.lang === 'ar' ? [ar8bar, arBase] : [ar8ben, enBase];
  for (const d of dicts) {
    let text: Any = d;
    for (const part of key.split('.')) text = text?.[part];
    if (typeof text === 'string') {
      return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
    }
  }
  return key;
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: fakeT,
    i18n: { language: mocks.lang, dir: () => (mocks.lang === 'ar' ? 'rtl' : 'ltr') },
  }),
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: true, isLoading: false, user: { first_name: 'Mona' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/ContinueLearningCard', () => ({ default: () => null }));
vi.mock('@/components/LoadingSpinner', () => ({ default: () => null }));
vi.mock('@/lib/onboarding/engine', () => ({ startOnboarding: vi.fn(), isOnboardingComplete: () => false }));
vi.mock('@/api', () => ({
  dashboardApi: {
    getStats: async () => ({
      data: {
        enrollments: { active: 0, completed: 0, total: 1234 },
        streak: { current: 0 },
        certificates: { count: 0 },
        badges: { count: 3 },
        xp: { current_level: 2, level_name: 'Explorer', total: 4500 },
      },
    }),
  },
}));
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => mocks.get(...a), post: vi.fn() } }));

// jsdom has no IntersectionObserver; framer-motion needs one for whileInView.
class FakeObserver {
  observe() {}
  unobserve() {}
  disconnect() {}
  takeRecords() { return []; }
}
vi.stubGlobal('IntersectionObserver', FakeObserver);
vi.stubGlobal('ResizeObserver', FakeObserver);

function renderPage(el: ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{el}</MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.lang = 'ar';
  mocks.get.mockReset();
});

describe('AR8b', () => {
  it('side files have the same keys and a draft marker', () => {
    expect(Object.keys(ar8bar.ar8bDashboard).sort()).toEqual(Object.keys(ar8ben.ar8bDashboard).sort());
    expect(ar8bar.ar8bDashboard.draft_ai).toBeTruthy();
  });

  it('Dashboard shows Arabic labels and Latin digits', async () => {
    renderPage(<Dashboard />);
    expect(await screen.findByText(ar8bar.ar8bDashboard.quickActions)).toBeTruthy();
    expect(screen.getByText(ar8bar.ar8bDashboard.progressOverview)).toBeTruthy();
    expect(screen.getByText('1,234')).toBeTruthy();
    expect(screen.getByText('4,500')).toBeTruthy();
    expect(screen.queryByText('Quick Actions')).toBeNull();
  });

  it('Dashboard shows English in English', async () => {
    mocks.lang = 'en';
    renderPage(<Dashboard />);
    expect(await screen.findByText('Quick Actions')).toBeTruthy();
  });

  it('chart tooltip formats the number and takes the page direction', () => {
    const { container } = render(
      <ChartContainer config={{ a: { label: 'A' } }}>
        <div />
      </ChartContainer>,
    );
    expect(container.querySelector('[data-chart]')?.getAttribute('dir')).toBe('ltr');
    const tip = render(
      <ChartContainer config={{ a: { label: 'A' } }}>
        <ChartTooltipContent active payload={[{ dataKey: 'a', name: 'a', value: 12345, payload: {}, color: '#000' }] as Any} />
      </ChartContainer>,
    );
    expect(tip.container.innerHTML).toContain('12,345');
    expect(tip.container.innerHTML).toContain('dir="rtl"');
  });

  it('Knowledge activation panel maps a check id to its Arabic label', async () => {
    mocks.get.mockResolvedValue({
      data: { flag_enabled: false, ready: false, checks: [{ id: 'revoked', ok: true, count: 2 }, { id: 'new_one', ok: false, count: 1 }] },
    });
    renderPage(<KnowledgeActivationPanel />);
    expect(await screen.findByText(/لا يوجد مصدر معروض تم سحبه/)).toBeTruthy();
    expect(screen.getByText(/new_one/)).toBeTruthy();
  });

  it('Knowledge ingestion panel maps the run status', async () => {
    mocks.get.mockResolvedValue({ data: { chunks_active: 5, documents_pending: 1, runs: [{ id: 1, status: 'done' }] } });
    renderPage(<KnowledgeIngestionPanel />);
    await waitFor(() =>
      expect(screen.getByTestId('ingest-status').textContent).toContain((arBase as Any).adminKnowledge.runStatus_done),
    );
  });
});
