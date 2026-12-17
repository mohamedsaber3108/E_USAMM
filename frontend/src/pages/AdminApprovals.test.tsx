import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminApprovals from './AdminApprovals';
import { adminApi } from '@/api/admin';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
let flagOn = true;
vi.mock('@/admin/design/useEnabledFlags', () => ({
  useEnabledFlags: () => ({ loaded: true, isOn: () => flagOn }),
}));
vi.mock('@/api/admin', () => ({
  adminApi: { approvals: { list: vi.fn(), decide: vi.fn() } },
}));

const row = (id: number, over: Record<string, unknown> = {}) => ({
  id,
  kind: 'refund',
  status: 'pending',
  reason: 'customer asked',
  payload: { amount: 5 },
  requested_by: 'r@t.com',
  decided_by: null,
  decided_at: null,
  decision_note: '',
  expires_at: new Date(Date.now() + 86400000).toISOString(),
  created_at: new Date().toISOString(),
  superuser_only: true,
  can_decide: true,
  ...over,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/approvals']}>
        <Routes>
          <Route path="/admin/approvals" element={<AdminApprovals />} />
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

describe('AdminApprovals', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: true };
    flagOn = true;
    vi.mocked(adminApi.approvals.list).mockReset();
    vi.mocked(adminApi.approvals.decide).mockReset();
  });

  it('has the same keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminApprovals).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminApprovals).sort();
    expect(a).toEqual(e);
  });

  it('lists waiting requests with buttons only where the server says can_decide', async () => {
    vi.mocked(adminApi.approvals.list).mockResolvedValue({
      data: { results: [row(1), row(2, { can_decide: false })] },
    } as never);
    renderPage();
    await screen.findByTestId('approval-1');
    expect(adminApi.approvals.list).toHaveBeenCalledWith('pending');
    expect(screen.getByTestId('approve-1')).toBeDefined();
    expect(screen.queryByTestId('approve-2')).toBeNull();
    expect(screen.getByTestId('cannot-2').textContent).toBe('adminApprovals.cannotSuperuser');
  });

  it('sends approve with the note, then says so', async () => {
    vi.mocked(adminApi.approvals.list).mockResolvedValue({ data: { results: [row(1)] } } as never);
    vi.mocked(adminApi.approvals.decide).mockResolvedValue({ data: row(1, { status: 'approved' }) } as never);
    renderPage();
    await screen.findByTestId('approval-1');
    fireEvent.change(screen.getByLabelText('adminApprovals.note'), { target: { value: ' ok ' } });
    fireEvent.click(screen.getByTestId('approve-1'));
    await waitFor(() => expect(adminApi.approvals.decide).toHaveBeenCalledWith(1, { approve: true, note: 'ok' }));
    expect(await screen.findByText('adminApprovals.approved')).toBeDefined();
  });

  it('sends reject', async () => {
    vi.mocked(adminApi.approvals.list).mockResolvedValue({ data: { results: [row(1)] } } as never);
    vi.mocked(adminApi.approvals.decide).mockResolvedValue({ data: row(1, { status: 'rejected' }) } as never);
    renderPage();
    await screen.findByTestId('approval-1');
    fireEvent.click(screen.getByTestId('reject-1'));
    await waitFor(() => expect(adminApi.approvals.decide).toHaveBeenCalledWith(1, { approve: false, note: '' }));
  });

  it('shows the server text when the decision is refused', async () => {
    vi.mocked(adminApi.approvals.list).mockResolvedValue({ data: { results: [row(1)] } } as never);
    vi.mocked(adminApi.approvals.decide).mockRejectedValue({
      response: { status: 403, data: { detail: 'You cannot decide your own request.' } },
    });
    renderPage();
    await screen.findByTestId('approval-1');
    fireEvent.click(screen.getByTestId('approve-1'));
    expect((await screen.findByRole('alert')).textContent).toBe('You cannot decide your own request.');
  });

  it('switches to decided requests', async () => {
    vi.mocked(adminApi.approvals.list).mockImplementation((async (s: string) => ({
      data: { results: s === 'decided' ? [row(9, { status: 'approved', decided_by: 'root@t.com', can_decide: false })] : [] },
    })) as never);
    renderPage();
    expect(await screen.findByText('adminApprovals.emptyPending')).toBeDefined();
    fireEvent.click(screen.getByText('adminApprovals.decided'));
    await screen.findByTestId('approval-9');
    expect(screen.queryByTestId('approve-9')).toBeNull();
    expect(adminApi.approvals.list).toHaveBeenCalledWith('decided');
  });

  it('shows an error when the list fails', async () => {
    vi.mocked(adminApi.approvals.list).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminApprovals.loadFailed')).toBeDefined();
  });

  it('shows the switched-off state and makes no call while the flag is off', () => {
    flagOn = false;
    renderPage();
    expect(screen.getByTestId('approvals-flag-off')).toBeDefined();
    expect(adminApi.approvals.list).not.toHaveBeenCalled();
  });

  it('shows the 403 state when the server refuses the list', async () => {
    vi.mocked(adminApi.approvals.list).mockRejectedValue({ response: { status: 403, data: { detail: 'no' } } });
    renderPage();
    expect(await screen.findByTestId('approvals-403')).toBeDefined();
    expect(screen.getByText('c7Approvals.forbiddenTitle')).toBeDefined();
  });

  it('c7 side files have the same keys in en and ar, and the pricing kind has a label', async () => {
    const [e, a] = await Promise.all([import('@/i18n/modules/c7.en.json'), import('@/i18n/modules/c7.ar.json')]);
    expect(keysDeep(a.default as never).sort()).toEqual(keysDeep(e.default as never).sort());
    vi.mocked(adminApi.approvals.list).mockResolvedValue({ data: { results: [row(3, { kind: 'pricing' })] } } as never);
    renderPage();
    await screen.findByTestId('approval-3');
    expect(screen.getByText('c7Approvals.pricingKind')).toBeDefined();
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(adminApi.approvals.list).not.toHaveBeenCalled();
  });
});
