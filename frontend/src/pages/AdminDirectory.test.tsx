import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor, act } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const api = vi.hoisted(() => ({ directory: vi.fn(), directoryDetail: vi.fn(), reveal: vi.fn() }));
vi.mock('@/api/admin', () => ({ adminApi: { access: api } }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div />,
}));
vi.mock('@/components/admin/aiCost/useGuarded', () => ({
  inputClass: '', btnClass: '', primaryClass: '', dangerClass: '',
  useGuarded: () => ({
    ask: async (c: { run: (r: string) => Promise<unknown>; after?: () => void }) => { await c.run('ticket 5'); c.after?.(); },
    dialog: null,
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

import AdminDirectory from './AdminDirectory';

const row = { id: 9, email: 'j***@example.com', name: 'J*** D***', is_active: true, is_staff: false, date_joined: '2026-01-01T00:00:00Z', last_login: null };
const detail = {
  overview: { ...row, is_superuser: false },
  access: { roles: [{ code: 'helpdesk', name: 'Help', expires_at: null, reason: '' }], grants: [] },
  learning: { enrollments: { completed: 2 }, total: 2 },
  can_reveal: true,
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(<QueryClientProvider client={qc}><MemoryRouter><AdminDirectory /></MemoryRouter></QueryClientProvider>);
}

describe('AdminDirectory', () => {
  it('shows masked data first and the real email only after a reason is given', async () => {
    api.directory.mockResolvedValue({ data: { results: [row], count: 1, page: 1, total_pages: 1 } });
    api.directoryDetail.mockResolvedValue({ data: detail });
    api.reveal.mockResolvedValue({ data: { id: 9, email: 'jane.doe@example.com', first_name: 'Jane', last_name: 'Doe' } });
    renderPage();
    fireEvent.click(await screen.findByTestId('dir-9'));
    expect(await screen.findByTestId('dir-detail')).toBeTruthy();
    expect(screen.queryByText('jane.doe@example.com')).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'adminDirectory.reveal' }));
    await waitFor(() => expect(api.reveal).toHaveBeenCalledWith(9, 'ticket 5'));
    expect(await screen.findByText('jane.doe@example.com')).toBeTruthy();
  });

  it('hides the revealed data again after a minute and when another person is picked', async () => {
    const other = { ...row, id: 10 };
    api.directory.mockResolvedValue({ data: { results: [row, other], count: 2, page: 1, total_pages: 1, can_reveal: true } });
    api.directoryDetail.mockResolvedValue({ data: { ...detail, can_reveal: true } });
    api.reveal.mockResolvedValue({ data: { id: 9, email: 'jane.doe@example.com', first_name: 'Jane', last_name: 'Doe' } });
    renderPage();
    fireEvent.click(await screen.findByTestId('dir-9'));
    fireEvent.click(await screen.findByRole('button', { name: 'adminDirectory.reveal' }));
    expect(await screen.findByText('jane.doe@example.com')).toBeTruthy();
    fireEvent.click(screen.getByTestId('dir-10'));
    await waitFor(() => expect(screen.queryByText('jane.doe@example.com')).toBeNull());
    fireEvent.click(screen.getByTestId('dir-9'));
    expect(screen.queryByText('jane.doe@example.com')).toBeNull(); // still hidden after coming back
  });

  it('hides revealed data when the timer runs out', async () => {
    api.directory.mockResolvedValue({ data: { results: [row], count: 1, page: 1, total_pages: 1, can_reveal: true } });
    api.directoryDetail.mockResolvedValue({ data: { ...detail, can_reveal: true } });
    api.reveal.mockResolvedValue({ data: { id: 9, email: 'jane.doe@example.com', first_name: 'Jane', last_name: 'Doe' } });
    const real = window.setTimeout.bind(window);
    const hide: (() => void)[] = [];
    const spy = vi.spyOn(window, 'setTimeout').mockImplementation(((fn: () => void, ms?: number, ...rest: unknown[]) => {
      if (ms === 60_000) { hide.push(fn); return 0; } // the reveal timer: run it by hand
      return real(fn, ms, ...rest);
    }) as typeof window.setTimeout);
    renderPage();
    fireEvent.click(await screen.findByTestId('dir-9'));
    fireEvent.click(await screen.findByRole('button', { name: 'adminDirectory.reveal' }));
    expect(await screen.findByText('jane.doe@example.com')).toBeTruthy();
    expect(hide).toHaveLength(1);
    await act(async () => { hide[0](); });
    spy.mockRestore();
    expect(screen.queryByText('jane.doe@example.com')).toBeNull();
  });

  it('offers no reveal button without the reveal right', async () => {
    api.directory.mockResolvedValue({ data: { results: [row], count: 1, page: 1, total_pages: 1, can_reveal: false } });
    api.directoryDetail.mockResolvedValue({ data: { ...detail, can_reveal: false } });
    renderPage();
    fireEvent.click(await screen.findByTestId('dir-9'));
    await screen.findByTestId('dir-detail');
    expect(screen.queryByRole('button', { name: 'adminDirectory.reveal' })).toBeNull();
    expect(screen.getByText('adminDirectory.exactOnly')).toBeTruthy();
  });

  it('refuses a search shorter than three characters', async () => {
    api.directory.mockResolvedValue({ data: { results: [], count: 0, page: 1, total_pages: 1 } });
    renderPage();
    fireEvent.change(await screen.findByLabelText('adminDirectory.search'), { target: { value: 'ja' } });
    expect(screen.getByText('adminDirectory.minSearch')).toBeTruthy();
    expect((screen.getByRole('button', { name: 'adminDirectory.searchButton' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('shows the access tab', async () => {
    api.directory.mockResolvedValue({ data: { results: [row], count: 1, page: 1, total_pages: 1 } });
    api.directoryDetail.mockResolvedValue({ data: detail });
    renderPage();
    fireEvent.click(await screen.findByTestId('dir-9'));
    fireEvent.click(await screen.findByRole('tab', { name: 'adminDirectory.tab.access' }));
    expect(await screen.findByText('helpdesk')).toBeTruthy();
  });
});
