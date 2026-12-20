import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import type { ReactElement } from 'react';
import ar8en from '@/i18n/modules/ar8.en.json';
import ar8ar from '@/i18n/modules/ar8.ar.json';
import AdminChallenges from './AdminChallenges';
import AdminKnowledge from './AdminKnowledge';
import AdminSimulationGenerator from './AdminSimulationGenerator';

// AR8: the three pages read their text from the real ar8 side files, in English and in Arabic.

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn(), lang: 'ar' }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = mocks.lang === 'ar' ? ar8ar : ar8en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang, dir: () => (mocks.lang === 'ar' ? 'rtl' : 'ltr') } }),
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ isLoading: false, isAdmin: true }),
  AdminLoadingSkeleton: () => null,
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/KnowledgeManagerPanels', () => ({ default: () => null }));
vi.mock('@/components/admin/KnowledgeActivationPanel', () => ({ default: () => null }));
vi.mock('@/components/admin/KnowledgeAssetsPanel', () => ({ default: () => null }));
vi.mock('@/components/admin/KnowledgeIngestionPanel', () => ({ default: () => null }));
vi.mock('@/api/client', () => ({
  default: { get: (...a: unknown[]) => mocks.get(...a), post: vi.fn(), put: vi.fn(), delete: vi.fn() },
}));

function renderPage(el: ReactElement) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{el}</MemoryRouter>
    </QueryClientProvider>,
  );
}

const challenge = {
  id: 7,
  title: 'Spring sprint',
  title_ar: 'سباق الربيع',
  icon: '🏆',
  action_type: 'reach_xp',
  target_count: 1500,
  xp_reward: 250,
  starts_at: '2026-03-01T00:00:00Z',
  ends_at: '2026-03-31T00:00:00Z',
  status: 'draft',
  featured: true,
};

beforeEach(() => {
  mocks.lang = 'ar';
  mocks.get.mockReset();
  mocks.get.mockImplementation(async (url: string) => {
    if (url.includes('global-challenges')) return { data: [challenge] };
    return { data: [] };
  });
});

describe('AR8 admin pages in Arabic', () => {
  it('AdminChallenges shows Arabic labels, the Arabic title and a Latin-digit count', async () => {
    renderPage(<AdminChallenges />);
    expect(await screen.findByText('سباق الربيع')).toBeTruthy();
    expect(screen.getByText(ar8ar.adminChallenges.title)).toBeTruthy();
    expect(screen.getByText(ar8ar.adminChallenges.status.draft)).toBeTruthy();
    expect(screen.getByText(/1,500/)).toBeTruthy();
    expect(screen.getByLabelText(ar8ar.adminChallenges.activate)).toBeTruthy();
    expect(screen.queryByText('Challenge Manager')).toBeNull();
  });

  it('AdminChallenges shows English labels in English', async () => {
    mocks.lang = 'en';
    renderPage(<AdminChallenges />);
    expect(await screen.findByText('Spring sprint')).toBeTruthy();
    expect(screen.getByText('Challenge Manager')).toBeTruthy();
  });

  it('AdminKnowledge shows the Arabic header, tabs and empty state', async () => {
    renderPage(<AdminKnowledge />);
    expect(await screen.findByText(ar8ar.adminKnowledgePage.title)).toBeTruthy();
    expect(screen.getByText(ar8ar.adminKnowledgePage.tabs.review)).toBeTruthy();
    expect(await screen.findByText(ar8ar.adminKnowledgePage.sources.empty)).toBeTruthy();
    expect(screen.getByLabelText(ar8ar.adminKnowledgePage.sources.search)).toBeTruthy();
    expect(screen.queryByText('Knowledge Library')).toBeNull();
  });

  it('AdminSimulationGenerator shows the Arabic form and level buttons', () => {
    renderPage(<AdminSimulationGenerator />);
    expect(screen.getByText(ar8ar.adminSimGenerator.title)).toBeTruthy();
    expect(screen.getByText(ar8ar.adminSimGenerator.steps.configure)).toBeTruthy();
    expect(screen.getByLabelText(ar8ar.adminSimGenerator.form.domain)).toBeTruthy();
    fireEvent.click(screen.getByText(ar8ar.adminSimGenerator.levels.advanced));
    expect(screen.getByText(ar8ar.adminSimGenerator.form.generate)).toBeTruthy();
    expect(screen.queryByText('AI Simulation Generator')).toBeNull();
  });
});
