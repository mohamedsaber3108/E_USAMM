import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminSessions, { endErrorKey } from './AdminSessions';
import { adminApi } from '@/api/admin';

let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o ? `${key}${JSON.stringify(o)}` : key),
    i18n: { language: mockLang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/StaffStepUp', () => ({ default: () => <div data-testid="stepup" /> }));
vi.mock('@/api/admin', () => ({
  adminApi: { staffSessions: { list: vi.fn(), end: vi.fn() } },
}));

const rows = [
  { id: 1, user_id: 1, email: 'me@t.local', is_superuser: true, created_at: '2026-12-10T10:00:00Z', last_seen_at: '2026-12-10T11:00:00Z', ip_address: '10.0.0.1', user_agent: 'UA-1', current: true },
  { id: 2, user_id: 2, email: 'other@t.local', is_superuser: false, created_at: '2026-12-10T09:00:00Z', last_seen_at: '2026-12-10T10:30:00Z', ip_address: null, user_agent: '', current: false },
];

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminSessions />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const flat = (o: unknown, p = ''): string[] =>
  Object.entries(o as Record<string, unknown>).flatMap(([k, v]) => (v && typeof v === 'object' ? flat(v, `${p}${k}.`) : [`${p}${k}`]));

beforeEach(() => {
  mockLang = 'en';
  vi.mocked(adminApi.staffSessions.list).mockReset();
  vi.mocked(adminApi.staffSessions.end).mockReset();
});

describe('AdminSessions', () => {
  it('has the same keys in en and ar, and a nav label', () => {
    expect(flat((en as any).adminSessions).sort()).toEqual(flat((ar as any).adminSessions).sort());
    expect((en as any).adminNav.items.adminSessions).toBeTruthy();
    expect((ar as any).adminNav.items.adminSessions).toBeTruthy();
    expect(flat((en as any).adminIntegrations.rotation).sort()).toEqual(flat((ar as any).adminIntegrations.rotation).sort());
  });

  it('lists sessions; your own has no end button', async () => {
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: rows } } as never);
    renderPage();
    expect((await screen.findAllByTestId('session-row')).length).toBe(2);
    expect(screen.getByText('adminSessions.yours')).toBeTruthy();
    expect(screen.getAllByRole('button', { name: /ar9b\.sessions\.endFor/ }).length).toBe(1);
  });

  it('ends a session with a reason, then refreshes', async () => {
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: rows } } as never);
    vi.mocked(adminApi.staffSessions.end).mockResolvedValue({ data: { id: 2, ended: true } } as never);
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /ar9b\.sessions\.endFor/ }));
    const confirm = screen.getByText('adminSessions.confirm') as HTMLButtonElement;
    expect(confirm.disabled).toBe(true); // reason needed
    fireEvent.change(screen.getByLabelText('adminSessions.reasonLabel'), { target: { value: 'lost laptop' } });
    fireEvent.click(confirm);
    await waitFor(() => expect(adminApi.staffSessions.end).toHaveBeenCalledWith(2, 'lost laptop'));
    expect(await screen.findByTestId('sessions-ended')).toBeTruthy();
    await waitFor(() => expect(adminApi.staffSessions.list).toHaveBeenCalledTimes(2));
  });

  it('asks for the second step when the server wants it', async () => {
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: rows } } as never);
    vi.mocked(adminApi.staffSessions.end).mockRejectedValue({ response: { status: 403, data: { code: 'mfa_step_up_required' } } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /ar9b\.sessions\.endFor/ }));
    fireEvent.change(screen.getByLabelText('adminSessions.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminSessions.confirm'));
    expect((await screen.findByRole('alert')).textContent).toBe('adminSessions.stepUpNeeded');
  });

  it('says the feature is off when the list answers 404', async () => {
    vi.mocked(adminApi.staffSessions.list).mockRejectedValue({ response: { status: 404 } });
    renderPage();
    expect((await screen.findByRole('alert')).textContent).toBe('adminSessions.featureOff');
  });

  it('says no permission when the list answers 403', async () => {
    vi.mocked(adminApi.staffSessions.list).mockRejectedValue({ response: { status: 403 } });
    renderPage();
    expect((await screen.findByRole('alert')).textContent).toBe('adminSessions.noPermission');
  });

  it('a plain 403 on end is a permission message, not the step-up message', async () => {
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: rows } } as never);
    vi.mocked(adminApi.staffSessions.end).mockRejectedValue({ response: { status: 403, data: { detail: 'You do not have permission.' } } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /ar9b\.sessions\.endFor/ }));
    fireEvent.change(screen.getByLabelText('adminSessions.reasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminSessions.confirm'));
    expect((await screen.findByRole('alert')).textContent).toBe('adminSessions.noPermission');
  });

  it('the confirm box says the person is signed out now', async () => {
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: rows } } as never);
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: /ar9b\.sessions\.endFor/ }));
    expect(screen.getByTestId('sessions-signout-now').textContent).toContain('adminSessions.signOutNow');
    expect((en as any).adminSessions.signOutNow).toMatch(/signed out right away/);
    expect((ar as any).adminSessions.signOutNow).toContain('فورًا');
  });

  it('is RTL in Arabic', async () => {
    mockLang = 'ar';
    vi.mocked(adminApi.staffSessions.list).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    await screen.findByText('adminSessions.empty');
    expect(screen.getByTestId('sessions-root').getAttribute('dir')).toBe('rtl');
  });

  it('maps errors to messages', () => {
    expect(endErrorKey({ response: { status: 403, data: { code: 'mfa_step_up_required' } } })).toBe('stepUpNeeded');
    expect(endErrorKey({ response: { status: 403, data: { code: 'superuser_required' } } })).toBe('superuserOnly');
    expect(endErrorKey({ response: { status: 403 } })).toBe('noPermission');
    expect(endErrorKey({ response: { status: 404 } })).toBe('notFound');
    expect(endErrorKey({ response: { status: 400, data: { detail: 'This is your own session. Sign out instead.' } } })).toBe('ownSession');
    expect(endErrorKey({ response: { status: 500 } })).toBe('endFailed');
  });
});
