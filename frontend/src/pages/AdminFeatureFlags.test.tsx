import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminFeatureFlags from './AdminFeatureFlags';
import { adminApi } from '@/api/admin';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api/admin', () => ({
  adminApi: { featureFlags: { list: vi.fn(), set: vi.fn() } },
}));

const mod = (key: string, group: string, enabled = true) => ({
  key,
  group,
  enabled,
  default: true,
  reason: '',
  updated_at: null,
  enforced: false,
});

const payload = {
  data: {
    note: 'recorded only, not enforced yet',
    modules: [mod('courses', 'learn'), mod('practice', 'practice', false), mod('ai_coach', 'guidance')],
  },
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/feature-flags']}>
        <Routes>
          <Route path="/admin/feature-flags" element={<AdminFeatureFlags />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

describe('AdminFeatureFlags', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: true };
    vi.mocked(adminApi.featureFlags.list).mockReset();
    vi.mocked(adminApi.featureFlags.set).mockReset();
  });

  it('has the same base keys in en and ar (ar adds plural forms)', () => {
    const base = (k: string) => k.replace(/_(zero|one|two|few|many|other)$/, '');
    const e = [...new Set(keysDeep((en as Record<string, Record<string, unknown>>).adminFeatureFlags).map(base))].sort();
    const a = [...new Set(keysDeep((ar as Record<string, Record<string, unknown>>).adminFeatureFlags).map(base))].sort();
    expect(a).toEqual(e);
  });

  it('shows modules by group with state and the not-enforced note', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    expect(await screen.findByTestId('flag-courses')).toBeDefined();
    expect(screen.getByTestId('flag-practice')).toBeDefined();
    expect(screen.getByText('adminFeatureFlags.groups.learn')).toBeDefined();
    expect(screen.getByText('adminFeatureFlags.groups.guidance')).toBeDefined();
    expect(screen.getByRole('note').textContent).toContain('recorded only, not enforced yet');
    expect(screen.getByRole('note').textContent).toContain('adminFeatureFlags.notEnforced');
  });

  it('requires a reason before it calls the api', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getAllByRole('switch')[0]);
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    expect(screen.getByText('adminFeatureFlags.reasonRequired')).toBeDefined();
    expect(adminApi.featureFlags.set).not.toHaveBeenCalled();
  });

  it('saves with the reason and announces it', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    const after = {
      data: { ...payload.data, modules: [mod('courses', 'learn', false), ...payload.data.modules.slice(1)] },
    };
    vi.mocked(adminApi.featureFlags.set).mockResolvedValue(after as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getAllByRole('switch')[0]);
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: '  maintenance  ' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    await waitFor(() =>
      expect(adminApi.featureFlags.set).toHaveBeenCalledWith({ key: 'courses', enabled: false, reason: 'maintenance' }),
    );
    expect(await screen.findByText('adminFeatureFlags.saved')).toBeDefined();
  });

  it('shows the detail on a 400 error', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.featureFlags.set).mockRejectedValue({
      response: { status: 400, data: { detail: 'Unknown module.' } },
    });
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getAllByRole('switch')[0]);
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    expect((await screen.findByRole('alert')).textContent).toContain('Unknown module.');
  });

  it('disables all toggles after a 403', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.featureFlags.set).mockRejectedValue({ response: { status: 403, data: {} } });
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getAllByRole('switch')[0]);
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    await waitFor(() => expect(screen.getByRole('alert').textContent).toContain('adminFeatureFlags.forbidden'));
    // the open form closes on error? No: the form stays, but other toggles are disabled.
    const switches = screen.queryAllByRole('switch') as HTMLButtonElement[];
    expect(switches.every((s) => s.disabled)).toBe(true);
  });

  it('disables toggles for staff who are not superusers', async () => {
    mockUser = { is_staff: true, is_superuser: false };
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    expect(screen.getByText('adminFeatureFlags.superuserOnly')).toBeDefined();
    (screen.getAllByRole('switch') as HTMLButtonElement[]).forEach((s) => expect(s.disabled).toBe(true));
  });

  it('shows an error message when the list call fails', async () => {
    vi.mocked(adminApi.featureFlags.list).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminFeatureFlags.loadFailed')).toBeDefined();
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(adminApi.featureFlags.list).not.toHaveBeenCalled();
  });
});
