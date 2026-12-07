import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

const list = vi.fn();
const ack = vi.fn();
vi.mock('@/api/admin', () => ({ adminApi: { inbox: { list: (...a: unknown[]) => list(...a), ack: (...a: unknown[]) => ack(...a) } } }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div />,
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string, o?: Record<string, unknown>) => (o?.title ? `${k}:${o.title}` : k), i18n: { language: 'en' } }),
}));

import AdminInbox from './AdminInbox';

const row = { id: 7, severity: 'critical', category: 'flags', title: 'Kill switch on', body: '', status: 'open', count: 3, created_at: '2026-12-07T10:00:00Z', last_seen_at: '2026-12-07T11:00:00Z', acked_at: null };

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><AdminInbox /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('AdminInbox', () => {
  it('shows an alert with its count and acknowledges it', async () => {
    list.mockResolvedValue({ data: { results: [row], open_count: 1 } });
    ack.mockResolvedValue({ data: { ...row, status: 'acked' } });
    renderPage();
    expect(await screen.findByText('Kill switch on')).toBeTruthy();
    expect(screen.getByText('adminInbox.repeated')).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: 'adminInbox.ackKey:Kill switch on' }));
    await waitFor(() => expect(ack).toHaveBeenCalledWith(7));
  });

  it('shows the empty text', async () => {
    list.mockResolvedValue({ data: { results: [], open_count: 0 } });
    renderPage();
    expect(await screen.findByText('adminInbox.empty')).toBeTruthy();
  });
});
