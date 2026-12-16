import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminUsers from './AdminUsers';

const h = vi.hoisted(() => ({
  on: false,
  list: vi.fn(),
  bulk: vi.fn(),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string, d?: unknown) =>
      typeof d === 'string' ? d : d && typeof d === 'object' ? `${key} ${JSON.stringify(d)}` : key, i18n: { language: 'en' } }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn(), message: vi.fn() } }));
vi.mock('framer-motion', () => ({
  motion: new Proxy({}, { get: () => ({ children, ...p }: { children?: unknown }) => <div {...(p as object)}>{children as never}</div> }),
  AnimatePresence: ({ children }: { children?: unknown }) => <>{children as never}</>,
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { id: 1, is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false }),
}));
vi.mock('@/admin/design/useEnabledFlags', () => ({
  useEnabledFlags: () => ({ loaded: true, isOn: (k?: string) => !k || (k === 'USERS_BULK_ENABLED' && h.on) }),
}));
vi.mock('@/api/admin', () => ({
  adminApi: {
    users: {
      stats: vi.fn().mockResolvedValue({ data: { total_users: 0, active_today: 0, new_this_week: 0, staff_count: 0 } }),
      list: (...a: unknown[]) => h.list(...a),
      tags: vi.fn().mockResolvedValue({ data: { results: [{ id: 3, name: 'VIP', users: 1 }] } }),
      bulk: (...a: unknown[]) => h.bulk(...a),
    },
  },
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminUserInsights', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminUserPackages', () => ({ default: () => null }));
vi.mock('@/components/admin/aiCost/UserAILimitPanel', () => ({ default: () => null }));
vi.mock('@/components/admin/aiCost/BulkOverrideBar', () => ({ default: () => null }));
vi.mock('@/components/admin/PeopleImport', () => ({ default: () => null }));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminUsers />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const ROW = {
  id: 7, email: 'a@x.test', first_name: 'A', last_name: 'B', is_active: true, is_staff: false,
  date_joined: '2026-01-01T00:00:00Z', last_login: null, profile: null,
};

beforeEach(() => {
  h.on = false;
  h.list.mockReset().mockResolvedValue({ data: { results: [ROW], count: 1 } });
  h.bulk.mockReset().mockResolvedValue({ data: { affected: 1, requested: 1 } });
});

describe('AdminUsers filters and bulk bar', () => {
  it('shows nothing and sends no filter while the flag is off', async () => {
    renderPage();
    await screen.findByText('a@x.test');
    expect(screen.queryByText('usersBulk.statusAny')).toBeNull();
    expect(screen.queryByLabelText(/selectUser/)).toBeNull();
    expect(h.list.mock.calls[0][0]).not.toHaveProperty('status');
  });

  it('sends the chosen filter and runs a bulk action on the selection', async () => {
    h.on = true;
    renderPage();
    await screen.findByText('a@x.test');
    fireEvent.change(screen.getByLabelText('usersBulk.status'), { target: { value: 'invited' } });
    await waitFor(() => expect(h.list).toHaveBeenLastCalledWith(expect.objectContaining({ status: 'invited' })));
    fireEvent.click(await screen.findByLabelText(/selectUser/));
    fireEvent.change(screen.getByLabelText('usersBulk.action'), { target: { value: 'invite' } });
    fireEvent.change(screen.getByLabelText('usersBulk.reason'), { target: { value: 'first invite' } });
    fireEvent.click(screen.getByText('usersBulk.run'));
    expect(h.bulk).not.toHaveBeenCalled(); // the click only opens the confirm dialog
    fireEvent.click(await screen.findByText('usersBulk.confirmYes'));
    await waitFor(() =>
      expect(h.bulk).toHaveBeenCalledWith({ action: 'invite', user_ids: [7], params: {}, reason: 'first invite' }),
    );
  });

  async function selectRow() {
    h.on = true;
    renderPage();
    await screen.findByText('a@x.test');
    fireEvent.click(await screen.findByLabelText(/selectUser/));
  }

  it('has no default action and keeps Run disabled until one is chosen', async () => {
    await selectRow();
    expect((screen.getByLabelText('usersBulk.action') as HTMLSelectElement).value).toBe('');
    expect((screen.getByText('usersBulk.run') as HTMLButtonElement).disabled).toBe(true);
  });

  it('asks to confirm with the exact count, and Cancel sends nothing', async () => {
    await selectRow();
    fireEvent.change(screen.getByLabelText('usersBulk.action'), { target: { value: 'invite' } });
    fireEvent.change(screen.getByLabelText('usersBulk.reason'), { target: { value: 'first invite' } });
    fireEvent.click(screen.getByText('usersBulk.run'));
    const dialog = await screen.findByRole('dialog');
    expect(dialog.textContent).toContain('usersBulk.confirmCount {"count":1}');
    expect(dialog.textContent).toContain('usersBulk.confirmInvite');
    fireEvent.click(screen.getByText('usersBulk.cancel'));
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(h.bulk).not.toHaveBeenCalled();
  });

  it('Escape closes the confirm dialog without sending', async () => {
    await selectRow();
    fireEvent.change(screen.getByLabelText('usersBulk.action'), { target: { value: 'invite' } });
    fireEvent.change(screen.getByLabelText('usersBulk.reason'), { target: { value: 'first invite' } });
    fireEvent.click(screen.getByText('usersBulk.run'));
    const dialog = await screen.findByRole('dialog');
    fireEvent.keyDown(dialog, { key: 'Escape' });
    expect(screen.queryByRole('dialog')).toBeNull();
    expect(h.bulk).not.toHaveBeenCalled();
  });

  it('clears the selection when the page changes', async () => {
    h.list.mockResolvedValue({ data: { results: [ROW], count: 45 } });
    await selectRow();
    expect(screen.getByText(/usersBulk\.selected/)).toBeTruthy();
    fireEvent.click(screen.getByText('2'));
    await waitFor(() => expect(screen.queryByText(/usersBulk\.selected/)).toBeNull());
  });

  it('shows a plain message when the list fails', async () => {
    h.list.mockRejectedValue(new Error('Request failed with status code 500'));
    renderPage();
    expect(await screen.findByText('usersBulk.listFailed')).toBeTruthy();
    expect(screen.queryByText(/status code 500/)).toBeNull();
  });

  it('shows the skipped reasons after a run', async () => {
    h.bulk.mockResolvedValue({ data: { affected: 0, requested: 1, skipped: { already_tagged: 1 } } });
    await selectRow();
    fireEvent.change(screen.getByLabelText('usersBulk.action'), { target: { value: 'tag_add' } });
    await waitFor(() => expect(screen.getAllByText('VIP').length).toBeGreaterThan(1));
    const tagSelects = screen.getAllByLabelText('usersBulk.tag');
    fireEvent.change(tagSelects[tagSelects.length - 1], { target: { value: '3' } });
    fireEvent.click(screen.getByText('usersBulk.run'));
    fireEvent.click(await screen.findByText('usersBulk.confirmYes'));
    expect(await screen.findByText(/usersBulk.skipped.already_tagged: 1/)).toBeTruthy();
  });
});
