import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import appSource from '@/App.tsx?raw';
import AdminMailboxes from './AdminMailboxes';
import { mailboxApi } from '@/api';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from '@/admin/design/navConfig';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = { is_staff: true, is_superuser: true };
let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o ? `${key}${JSON.stringify(o)}` : key),
    i18n: { language: mockLang },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  mailboxApi: { list: vi.fn(), setCredential: vi.fn() },
  staffMfaApi: {
    status: vi.fn(async () => ({
      data: { enrolled: true, verified_recently: true, window_minutes: 10, recovery_codes_left: 10, required: true },
    })),
    verify: vi.fn(),
  },
}));

vi.mock('@/api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}));

const CANARY_VALUE = 'canary-' + 'not-a-secret';
const box = {
  id: 7, name: 'ops', email: 'ops@example.com', provider: 'smtp', display_name: 'Ops mailbox', is_active: true,
  daily_send_limit: 500, has_secret: true, uses_file_fallback: false, updated_at: '2026-12-10T10:00:00Z',
};

const wrap = () => {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminMailboxes />
      </MemoryRouter>
    </QueryClientProvider>,
  );
};

const flat = (o: unknown, p = ''): string[] =>
  Object.entries(o as Record<string, unknown>).flatMap(([k, v]) =>
    typeof v === 'object' && v ? flat(v, `${p}${k}.`) : [`${p}${k}`],
  );

beforeEach(() => {
  mockUser = { is_staff: true, is_superuser: true };
  mockLang = 'en';
  vi.mocked(mailboxApi.list).mockReset();
  vi.mocked(mailboxApi.setCredential).mockReset();
});

describe('AdminMailboxes', () => {
  it('shows set / not set and the limit from the server, never a secret', async () => {
    vi.mocked(mailboxApi.list).mockResolvedValue({
      data: { results: [box, { ...box, id: 8, email: 'b@example.com', has_secret: false }], max_mailboxes: 5 },
    } as never);
    wrap();
    expect((await screen.findByTestId('mailbox-7-secret')).textContent).toBe('adminMailboxes.secretSet');
    expect(screen.getByTestId('mailbox-8-secret').textContent).toBe('adminMailboxes.secretNotSet');
    expect(screen.getByTestId('mailboxes-count').textContent).toContain('"max":5');
    const field = screen.getByLabelText('adminMailboxes.replaceLabel') as HTMLInputElement;
    expect(field.type).toBe('password');
    expect(field.value).toBe('');
  });

  it('counts without a limit when the server sends none', async () => {
    vi.mocked(mailboxApi.list).mockResolvedValue({ data: { results: [box], max_mailboxes: null } } as never);
    wrap();
    expect((await screen.findByTestId('mailboxes-count')).textContent).toContain('adminMailboxes.countOnly');
  });

  it('changes a credential only with a reason, sends it once, then clears the field', async () => {
    vi.mocked(mailboxApi.list).mockResolvedValue({ data: { results: [box], max_mailboxes: 5 } } as never);
    vi.mocked(mailboxApi.setCredential).mockResolvedValue({ data: box } as never);
    wrap();
    const field = (await screen.findByLabelText('adminMailboxes.replaceLabel')) as HTMLInputElement;
    const change = screen.getByTestId('mailbox-7-save') as HTMLButtonElement;
    expect(change.disabled).toBe(true); // nothing typed
    fireEvent.change(field, { target: { value: CANARY_VALUE } });
    fireEvent.click(change);
    await screen.findByTestId('aic-guard');
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    expect(confirm.disabled).toBe(true); // no reason yet
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'rotate' } });
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    await waitFor(() => expect(mailboxApi.setCredential).toHaveBeenCalledWith(7, { secret: CANARY_VALUE, reason: 'rotate' }));
    await waitFor(() => expect((screen.getByLabelText('adminMailboxes.replaceLabel') as HTMLInputElement).value).toBe(''));
    expect(document.body.textContent).not.toContain(CANARY_VALUE);
  });

  it('says mail is paused and what each mailbox is for', async () => {
    vi.mocked(mailboxApi.list).mockResolvedValue({ data: { results: [box], max_mailboxes: 5 } } as never);
    wrap();
    await screen.findByTestId('mailbox-7');
    expect(screen.getByTestId('mailboxes-paused').textContent).toBe('adminMailboxes.pausedNote');
    expect(screen.getByText('adminMailboxes.purpose')).toBeTruthy();
    expect(screen.getByText('adminMailboxes.providers.smtp{"defaultValue":"smtp"}')).toBeTruthy();
  });

  it('shows a plain next step, not the raw error, when saving fails', async () => {
    vi.mocked(mailboxApi.list).mockResolvedValue({ data: { results: [box], max_mailboxes: 5 } } as never);
    vi.mocked(mailboxApi.setCredential).mockRejectedValue({
      response: { status: 403, data: { detail: 'RAW mfa_step_up_required' } },
    });
    wrap();
    fireEvent.change(await screen.findByLabelText('adminMailboxes.replaceLabel'), { target: { value: CANARY_VALUE } });
    fireEvent.click(screen.getByTestId('mailbox-7-save'));
    await screen.findByTestId('aic-guard');
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'rotate' } });
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    expect((await screen.findByTestId('aic-guard-error')).textContent).toBe('adminMailboxes.errStepUp');
    expect(document.body.textContent).not.toContain('RAW');
  });

  it('shows an error when the list is refused (API switched off)', async () => {
    vi.mocked(mailboxApi.list).mockRejectedValue({ response: { status: 404 } });
    wrap();
    expect(await screen.findByTestId('mailboxes-error')).toBeTruthy();
  });

  it('sends non-staff away and does not call the API', () => {
    mockUser = { is_staff: false, is_superuser: false };
    wrap();
    expect(mailboxApi.list).not.toHaveBeenCalled();
    expect(screen.queryByTestId('mailboxes-root')).toBeNull();
  });

  it('has EN and AR strings with the same keys, and the page route exists', () => {
    const base = (o: unknown) => [...new Set(flat(o).map((k) => k.replace(/_(zero|one|two|few|many|other)$/, '')))].sort();
    expect(base((en as any).adminMailboxes)).toEqual(base((ar as any).adminMailboxes));
    // Arabic needs all six plural forms for the counts; English needs one and other.
    for (const k of ['countOfMax', 'countOnly']) {
      for (const f of ['zero', 'one', 'two', 'few', 'many', 'other']) expect((ar as any).adminMailboxes[`${k}_${f}`]).toBeTruthy();
      for (const f of ['one', 'other']) expect((en as any).adminMailboxes[`${k}_${f}`]).toBeTruthy();
    }
    for (const lang of [en, ar] as any[]) {
      for (const p of ['gmail_oauth', 'gmail_service_account', 'smtp', 'ses']) expect(lang.adminMailboxes.providers[p]).toBeTruthy();
      expect(lang.adminMailboxes.pausedNote).toBeTruthy();
      expect(lang.adminMailboxes.purpose).toBeTruthy();
    }
    expect(appSource).toContain('path="/admin/ops/mailboxes"');
  });

  it('nav entry shows only when its flag is on', () => {
    const item = ADMIN_NAV_GROUPS.flatMap((g) => g.items).find((i) => i.labelKey === 'opsMailboxes')!;
    expect(isNavItemVisible(item, () => false)).toBe(false);
    expect(isNavItemVisible(item, (f) => f === 'OPS_MAILBOXES_ENABLED')).toBe(true);
  });
});
