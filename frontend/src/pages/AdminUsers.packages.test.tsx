import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminUserPackages from '@/components/admin/AdminUserPackages';
import { adminApi } from '@/api/admin';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o && Object.keys(o).length ? `${key}|${JSON.stringify(o)}` : key),
    i18n: { language: 'en' },
  }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    userPackages: { get: vi.fn(), assign: vi.fn(), cancel: vi.fn(), addOverride: vi.fn(), removeOverride: vi.fn() },
  },
}));

const api = adminApi.userPackages as unknown as Record<string, ReturnType<typeof vi.fn>>;

const payload = {
  user: { id: 7, email: 'u@t.com' },
  grants: [
    { id: 1, package: 'pro', package_version: 2, status: 'active', source: 'manual', name: 'Pro', name_ar: 'احترافي',
      starts_at: '2026-12-01T00:00:00Z', ends_at: null, current: true },
  ],
  overrides: [
    { id: 5, feature: 'beta.on', value: true, reason: 'trial', starts_at: null, ends_at: null, current: true },
  ],
  features: [
    { key: 'ai.seats', name: 'Seats', name_ar: 'مقاعد', value_type: 'int', value: 5, overridden: false },
    { key: 'beta.on', name: 'Beta', name_ar: 'تجريبي', value_type: 'bool', value: true, overridden: true },
    { key: 'tier', name: 'Tier', name_ar: 'مستوى', value_type: 'enum', value: null, overridden: false },
  ],
  available_packages: [{ code: 'pro', name: 'Pro', name_ar: 'احترافي', version: 2 }],
};

function renderIt() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdminUserPackages userId={7} />
    </QueryClientProvider>,
  );
}

const flat = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? flat(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`]));

// Sets the override form's end date to `days` from now (negative = past), in datetime-local text.
const setEnd = (form: HTMLElement, days: number) => {
  const d = new Date(Date.now() + days * 86_400_000);
  const pad = (n: number) => String(n).padStart(2, '0');
  const text = `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}`;
  fireEvent.change(form.querySelector('input[type="datetime-local"]') as HTMLInputElement, { target: { value: text } });
};
const typeReason = (text: string) =>
  fireEvent.change(screen.getByLabelText('adminUserPackages.reasonLabel'), { target: { value: text } });

beforeEach(() => {
  vi.clearAllMocks();
  api.get.mockResolvedValue({ data: payload });
});

describe('AdminUserPackages (admin user drawer)', () => {
  it('has the same keys in en and ar', () => {
    const e = flat((en as Record<string, Record<string, unknown>>).adminUserPackages).sort();
    const a = flat((ar as Record<string, Record<string, unknown>>).adminUserPackages).sort();
    expect(a).toEqual(e);
  });

  it('shows the current package and the resolved features from the api', async () => {
    renderIt();
    const grants = await screen.findByTestId('pk-grants');
    expect(grants.textContent).toContain('Pro');
    expect(grants.textContent).toContain('adminUserPackages.current');
    const feats = screen.getByTestId('pk-features').textContent ?? '';
    expect(feats).toContain('Seats');
    expect(feats).toContain('5');
    expect(feats).toContain('adminUserPackages.denied');
    expect(within(screen.getByTestId('pk-features')).getAllByText('adminUserPackages.overridden')).toHaveLength(1);
  });

  it('asks for a reason before it assigns, then sends the window as ISO text', async () => {
    api.assign.mockResolvedValue({ data: {} });
    renderIt();
    await screen.findByTestId('pk-assign-form');
    const form = screen.getByTestId('pk-assign-form');
    fireEvent.change(form.querySelector('select') as HTMLSelectElement, { target: { value: 'pro' } });
    const [from, to] = Array.from(form.querySelectorAll('input[type="datetime-local"]')) as HTMLInputElement[];
    fireEvent.change(from, { target: { value: '2026-12-10T09:00' } });
    fireEvent.change(to, { target: { value: '2027-01-10T09:00' } });
    fireEvent.click(screen.getByText('adminUserPackages.assign'));
    expect(screen.getByText('adminUserPackages.reasonRequired')).toBeDefined();
    expect(api.assign).not.toHaveBeenCalled();
    typeReason('  Support case  ');
    fireEvent.click(screen.getByText('adminUserPackages.assign'));
    await waitFor(() => expect(api.assign).toHaveBeenCalledTimes(1));
    const [uid, body] = api.assign.mock.calls[0];
    expect(uid).toBe(7);
    expect(body.package_code).toBe('pro');
    expect(body.reason).toBe('Support case');
    expect(body.starts_at).toBe(new Date('2026-12-10T09:00').toISOString());
    expect(body.ends_at).toBe(new Date('2027-01-10T09:00').toISOString());
  });

  it('adds a number override and checks the number first', async () => {
    api.addOverride.mockResolvedValue({ data: {} });
    renderIt();
    const form = await screen.findByTestId('pk-override-form');
    fireEvent.change(form.querySelector('select') as HTMLSelectElement, { target: { value: 'ai.seats' } });
    typeReason('Pilot');
    setEnd(form, 10);
    const input = form.querySelector('input:not([type="datetime-local"])') as HTMLInputElement;
    fireEvent.change(input, { target: { value: '1.5' } });
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    expect((await screen.findByText('adminUserPackages.badNumber'))).toBeDefined();
    expect(api.addOverride).not.toHaveBeenCalled();
    fireEvent.change(input, { target: { value: '-1' } });
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    await waitFor(() =>
      expect(api.addOverride).toHaveBeenCalledWith(7, {
        feature_key: 'ai.seats', value: -1, ends_at: expect.any(String), reason: 'Pilot',
      }),
    );
  });

  it('refuses an override with no end date, a past date, or more than 90 days', async () => {
    renderIt();
    const form = await screen.findByTestId('pk-override-form');
    fireEvent.change(form.querySelector('select') as HTMLSelectElement, { target: { value: 'ai.seats' } });
    typeReason('Pilot');
    fireEvent.change(form.querySelector('input:not([type="datetime-local"])') as HTMLInputElement, { target: { value: '5' } });
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    expect(await screen.findByText('adminUserPackages.expiryRequired')).toBeDefined();
    setEnd(form, -1);
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    expect(await screen.findByText('adminUserPackages.expiryPast')).toBeDefined();
    setEnd(form, 120);
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    expect(await screen.findByText('adminUserPackages.expiryTooLong')).toBeDefined();
    expect(api.addOverride).not.toHaveBeenCalled();
  });

  it('adds a yes/no override as a real boolean', async () => {
    api.addOverride.mockResolvedValue({ data: {} });
    renderIt();
    const form = await screen.findByTestId('pk-override-form');
    fireEvent.change(form.querySelector('select') as HTMLSelectElement, { target: { value: 'beta.on' } });
    const selects = form.querySelectorAll('select');
    fireEvent.change(selects[1], { target: { value: 'false' } });
    typeReason('Off for now');
    setEnd(form, 10);
    fireEvent.click(screen.getByText('adminUserPackages.addOverride'));
    await waitFor(() => expect(api.addOverride.mock.calls[0][1].value).toBe(false));
  });

  it('removes an override only with a reason', async () => {
    api.removeOverride.mockResolvedValue({});
    renderIt();
    const list = await screen.findByTestId('pk-overrides');
    const btn = within(list).getByRole('button');
    fireEvent.click(btn);
    expect(api.removeOverride).not.toHaveBeenCalled();
    typeReason('Trial over');
    fireEvent.click(btn);
    await waitFor(() => expect(api.removeOverride).toHaveBeenCalledWith(7, 5, 'Trial over'));
  });

  it('ends a package grant with the reason', async () => {
    api.cancel.mockResolvedValue({ data: {} });
    renderIt();
    const list = await screen.findByTestId('pk-grants');
    typeReason('Mistake');
    fireEvent.click(within(list).getByRole('button'));
    await waitFor(() => expect(api.cancel).toHaveBeenCalledWith(7, 1, 'Mistake'));
  });

  it('shows the server text when a save is refused', async () => {
    api.assign.mockRejectedValue({ response: { status: 400, data: { package_code: ['No active package with this code.'] } } });
    renderIt();
    const form = await screen.findByTestId('pk-assign-form');
    fireEvent.change(form.querySelector('select') as HTMLSelectElement, { target: { value: 'pro' } });
    typeReason('x');
    fireEvent.click(screen.getByText('adminUserPackages.assign'));
    expect((await screen.findByRole('alert')).textContent).toBe('No active package with this code.');
  });

  it('shows a permission message instead of the forms on 403', async () => {
    api.get.mockRejectedValue({ response: { status: 403, data: {} } });
    renderIt();
    expect((await screen.findByRole('alert')).textContent).toBe('adminUserPackages.forbidden');
    expect(screen.queryByTestId('pk-assign-form')).toBeNull();
  });
});
