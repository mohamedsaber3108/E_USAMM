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
    // Echo the key, plus the count when one is passed, so plural use is visible.
    t: (key: string, o?: { count?: number }) => (o && typeof o.count === 'number' ? `${key}:${o.count}` : key),
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api/admin', () => ({
  adminApi: { featureFlags: { list: vi.fn(), set: vi.fn() }, launchState: { get: vi.fn() } },
}));

const mod = (key: string, group: string, enabled = true, wired = false) => ({
  key,
  group,
  enabled,
  default: true,
  reason: '',
  updated_at: null,
  enforced: false,
  wired,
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
    vi.mocked(adminApi.launchState.get).mockReset();
    vi.mocked(adminApi.launchState.get).mockResolvedValue({ data: { passed: 0, total: 0, flags: [] } } as never);
    vi.mocked(adminApi.featureFlags.list).mockReset();
    vi.mocked(adminApi.featureFlags.set).mockReset();
  });

  it('has the same base keys in en and ar (ar adds plural forms)', () => {
    const base = (k: string) => k.replace(/_(zero|one|two|few|many|other)$/, '');
    const e = [...new Set(keysDeep((en as Record<string, Record<string, unknown>>).adminFeatureFlags).map(base))].sort();
    const a = [...new Set(keysDeep((ar as Record<string, Record<string, unknown>>).adminFeatureFlags).map(base))].sort();
    expect(a).toEqual(e);
  });

  it('has every plural form of offCount (ar: six, en: one and other)', () => {
    const forms = (o: Record<string, unknown>) =>
      Object.keys(o).filter((k) => k.startsWith('offCount_')).sort();
    const enFF = (en as Record<string, Record<string, unknown>>).adminFeatureFlags;
    const arFF = (ar as Record<string, Record<string, unknown>>).adminFeatureFlags;
    expect(forms(enFF)).toEqual(['offCount_one', 'offCount_other']);
    expect(forms(arFF)).toEqual(
      ['offCount_few', 'offCount_many', 'offCount_one', 'offCount_other', 'offCount_two', 'offCount_zero'],
    );
  });

  it('shows an unknown group under other and counts only what it shows', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue({
      data: { ...payload.data, modules: [...payload.data.modules, mod('labs', 'beta', false)] },
    } as never);
    renderPage();
    expect(await screen.findByTestId('flag-labs')).toBeDefined();
    expect(screen.getByText('adminFeatureFlags.groups.other')).toBeDefined();
    expect(screen.getByTestId('off-count').textContent).toBe('adminFeatureFlags.offCount:2');
  });

  it('refuses a whitespace-only reason and caps the reason at 200', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('toggle-courses'));
    const input = screen.getByLabelText('adminFeatureFlags.reasonLabel') as HTMLInputElement;
    expect(input.maxLength).toBe(200);
    fireEvent.change(input, { target: { value: '    ' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    expect(screen.getByText('adminFeatureFlags.reasonRequired')).toBeDefined();
    expect(adminApi.featureFlags.set).not.toHaveBeenCalled();
  });

  it('locks other toggles while a form is open and returns focus on cancel', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('toggle-courses'));
    expect((screen.getByTestId('toggle-practice') as HTMLButtonElement).disabled).toBe(true);
    fireEvent.click(screen.getByText('adminFeatureFlags.cancel'));
    await waitFor(() => expect(document.activeElement).toBe(screen.getByTestId('toggle-courses')));
  });

  it('names each toggle with its visible action', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    expect(screen.getByTestId('toggle-courses').getAttribute('aria-label')).toBe('adminFeatureFlags.turnOffKey');
    expect(screen.getByTestId('toggle-practice').getAttribute('aria-label')).toBe('adminFeatureFlags.turnOnKey');
    expect(screen.queryAllByRole('switch')).toHaveLength(0);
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
    expect(screen.getByTestId('off-count').textContent).toBe('adminFeatureFlags.offCount:1');
  });

  it('badges only the modules that nothing reads', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue({
      data: { ...payload.data, modules: [...payload.data.modules, mod('learning_events', 'progress', false, true)] },
    } as never);
    renderPage();
    await screen.findByTestId('flag-learning_events');
    expect(screen.getByTestId('not-wired-courses').textContent).toBe('adminFeatureFlags.notWired');
    expect(screen.queryByTestId('not-wired-learning_events')).toBeNull();
  });

  it('requires a reason before it calls the api', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('toggle-courses'));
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
    fireEvent.click(screen.getByTestId('toggle-courses'));
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: '  maintenance  ' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    await waitFor(() =>
      expect(adminApi.featureFlags.set).toHaveBeenCalledWith({ key: 'courses', enabled: false, reason: 'maintenance' }),
    );
    expect(await screen.findByText('adminFeatureFlags.saved')).toBeDefined();
    await waitFor(() => expect(document.activeElement).toBe(screen.getByTestId('toggle-courses')));
  });

  it('shows the detail on a 400 error', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.featureFlags.set).mockRejectedValue({
      response: { status: 400, data: { detail: 'Unknown module.' } },
    });
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('toggle-courses'));
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Unknown module.');
    // the error sits inside the open form, next to the input
    expect(alert.closest('form')).not.toBeNull();
  });

  it('disables all toggles after a 403', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.featureFlags.set).mockRejectedValue({ response: { status: 403, data: {} } });
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('toggle-courses'));
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmOff'));
    await waitFor(() => expect(screen.getByText('adminFeatureFlags.forbidden')).toBeDefined());
    // the form closes, the message shows once, and every toggle is disabled
    expect(screen.queryByLabelText('adminFeatureFlags.reasonLabel')).toBeNull();
    expect(screen.getAllByText('adminFeatureFlags.forbidden')).toHaveLength(1);
    const toggles = screen.getAllByTestId(/^toggle-/) as HTMLButtonElement[];
    expect(toggles).toHaveLength(3);
    expect(toggles.every((b) => b.disabled)).toBe(true);
  });

  it('disables toggles for staff who are not superusers', async () => {
    mockUser = { is_staff: true, is_superuser: false };
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    expect(screen.getByText('adminFeatureFlags.superuserOnly')).toBeDefined();
    (screen.getAllByTestId(/^toggle-/) as HTMLButtonElement[]).forEach((s) => expect(s.disabled).toBe(true));
  });

  it('shows an error message when the list call fails', async () => {
    vi.mocked(adminApi.featureFlags.list).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminFeatureFlags.loadFailed')).toBeDefined();
  });

  it('kill switch needs a reason and posts kill_switch, not enabled', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.featureFlags.set).mockResolvedValue({ data: payload.data } as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    fireEvent.click(screen.getByTestId('kill-courses'));
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmKillOn'));
    expect(adminApi.featureFlags.set).not.toHaveBeenCalled();
    fireEvent.change(screen.getByLabelText('adminFeatureFlags.reasonLabel'), { target: { value: 'Bad data' } });
    fireEvent.click(screen.getByText('adminFeatureFlags.confirmKillOn'));
    await waitFor(() =>
      expect(adminApi.featureFlags.set).toHaveBeenCalledWith({ key: 'courses', kill_switch: true, reason: 'Bad data' }),
    );
  });

  it('shows the launch state card with PASS and FAIL rows to a super admin', async () => {
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    vi.mocked(adminApi.launchState.get).mockResolvedValue({
      data: {
        passed: 1,
        total: 2,
        flags: [
          { name: 'AI_VAULT_ENABLED', state: 'off', target: 'on', ok: false, owner_action: 'OA-07', last_change: null },
          { name: 'PAYMENTS_ENABLED', state: 'off', target: 'off', ok: true, owner_action: 'OA-15', last_change: '2026-12-01T10:00:00Z' },
        ],
      },
    } as never);
    renderPage();
    const bad = await screen.findByTestId('launch-AI_VAULT_ENABLED');
    expect(bad.textContent).toContain('adminLaunchState.fail');
    expect(screen.getByTestId('launch-oa-AI_VAULT_ENABLED').textContent).toContain('OA-07');
    expect(screen.queryByTestId('launch-oa-PAYMENTS_ENABLED')).toBeNull();
    expect(screen.getByTestId('launch-PAYMENTS_ENABLED').textContent).toContain('adminLaunchState.pass');
  });

  it('hides the launch state card and makes no call for staff who are not superusers', async () => {
    mockUser = { is_staff: true, is_superuser: false };
    vi.mocked(adminApi.featureFlags.list).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('flag-courses');
    expect(screen.queryByTestId('launch-state-card')).toBeNull();
    expect(adminApi.launchState.get).not.toHaveBeenCalled();
  });

  it('has the launch state keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminLaunchState).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminLaunchState).sort();
    expect(a).toEqual(e);
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(adminApi.featureFlags.list).not.toHaveBeenCalled();
  });
});
