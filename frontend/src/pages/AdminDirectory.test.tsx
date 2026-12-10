import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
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
