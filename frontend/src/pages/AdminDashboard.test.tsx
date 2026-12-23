import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import ar10en from '@/i18n/modules/ar10-dashboard.en.json';
import ar10ar from '@/i18n/modules/ar10-dashboard.ar.json';
import AdminDashboard from './AdminDashboard';

// AR10 batch 1: the dashboard reads all its text from the ar10-dashboard side files.

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn(), lang: 'ar', admin: true }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = mocks.lang === 'ar' ? ar10ar : ar10en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang, dir: () => (mocks.lang === 'ar' ? 'rtl' : 'ltr') } }),
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({
    user: { is_staff: mocks.admin, is_superuser: false },
    isAuthenticated: true,
    isLoading: false,
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api/client', () => ({
  default: { get: (...a: unknown[]) => mocks.get(...a) },
}));

const overview = {
  total_users: 12500,
  active_users_today: 40,
  active_users_weekly: 300,
  active_users_monthly: 2100,
  new_users_today: 3,
  new_users_weekly: 55,
  new_users_monthly: 210,
  total_courses: 35,
  total_enrollments: 4200,
  active_enrollments: 900,
  total_completions: 1300,
  overall_completion_rate: 61.5,
  total_xp_awarded: 99000,
  total_badges_earned: 777,
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminDashboard />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  mocks.lang = 'ar';
  mocks.admin = true;
  mocks.get.mockReset();
  mocks.get.mockImplementation(async (url: string) => {
    if (url.includes('overview')) return { data: overview };
    return { data: [] };
  });
});

describe('AdminDashboard in Arabic', () => {
  it('is right-to-left, shows Arabic labels and no raw key', async () => {
    renderPage();
    expect(await screen.findByText(ar10ar.ar10Dashboard.title)).toBeTruthy();
    expect(screen.getByTestId('admin-dashboard').getAttribute('dir')).toBe('rtl');
    expect(screen.getByText(ar10ar.ar10Dashboard.actions.courses)).toBeTruthy();
    expect(screen.getByText(ar10ar.ar10Dashboard.stats.totalUsers)).toBeTruthy();
    expect(screen.getByText(ar10ar.ar10Dashboard.growth.empty)).toBeTruthy();
    expect(screen.getByText(ar10ar.ar10Dashboard.footer.xp)).toBeTruthy();
    expect(screen.getByText('12,500')).toBeTruthy();
    expect(document.body.textContent).not.toMatch(/ar10Dashboard\./);
    expect(screen.queryByText('Admin Dashboard')).toBeNull();
  });

  it('shows English labels in English and left-to-right', async () => {
    mocks.lang = 'en';
    renderPage();
    expect(await screen.findByText('Admin Dashboard')).toBeTruthy();
    expect(screen.getByTestId('admin-dashboard').getAttribute('dir')).toBe('ltr');
    expect(screen.getByText('Manage Courses')).toBeTruthy();
  });

  it('shows the Arabic access-denied text to a non-admin', async () => {
    mocks.admin = false;
    renderPage();
    expect(await screen.findByText(ar10ar.ar10Dashboard.denied.title)).toBeTruthy();
    expect(screen.getByText(ar10ar.ar10Dashboard.denied.body)).toBeTruthy();
  });
});
