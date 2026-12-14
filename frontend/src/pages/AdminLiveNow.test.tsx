import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';

const get = vi.fn();
vi.mock('@/api/client', () => ({ default: { get: (...a: unknown[]) => get(...a) } }));
const auth = vi.hoisted(() => ({ user: { is_staff: true, is_superuser: false } as Record<string, boolean> }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: auth.user, isLoading: false }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));

import AdminLiveNow from './AdminLiveNow';

const rows = [
  { user_id: 5, email: 'a@example.com', last_seen: '2026-12-10T10:00:00Z', minutes_today: 12, sessions_today: 1 },
  { user_id: 6, email: 'b@example.com', last_seen: '2026-12-10T10:01:00Z', minutes_today: 1, sessions_today: 3 },
];

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdminLiveNow />
    </QueryClientProvider>,
  );
}

describe('AdminLiveNow', () => {
  beforeEach(async () => {
    get.mockReset();
    auth.user = { is_staff: true, is_superuser: false };
    await i18n.changeLanguage('en');
  });

  it('shows ids and no emails or search to non-super staff', async () => {
    get.mockResolvedValue({
      data: { count: 2, results: rows.map(({ email: _e, ...r }) => ({ ...r, initials: 'AL' })) },
    });
    renderPage();
    expect(await screen.findByText('Learner #5 (AL)')).toBeTruthy();
    expect(screen.getByText('2 learners online')).toBeTruthy();
    expect(screen.queryByText('a@example.com')).toBeNull();
    expect(screen.queryByRole('searchbox')).toBeNull();
    expect(get).toHaveBeenCalledWith('/analytics/online-now/', { params: { limit: 100 } });
  });

  it('shows emails and sends the search term for super admins', async () => {
    auth.user = { is_staff: true, is_superuser: true };
    get.mockResolvedValue({ data: { count: 2, results: rows } });
    renderPage();
    expect(await screen.findByText('a@example.com')).toBeTruthy();
    fireEvent.change(screen.getByRole('searchbox'), { target: { value: ' bob ' } });
    await waitFor(() => expect(get).toHaveBeenLastCalledWith('/analytics/online-now/', { params: { limit: 100, q: 'bob' } }));
  });

  it('says tracking is off on 404 and does not poll', async () => {
    get.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    expect(await screen.findByText('Live tracking is not turned on yet.')).toBeTruthy();
    expect(get).toHaveBeenCalledTimes(1);
  });

  it('says staff only on 403', async () => {
    get.mockRejectedValue({ response: { status: 403 } });
    renderPage();
    expect(await screen.findByText('This page is for staff only.')).toBeTruthy();
  });

  it('shows the empty message', async () => {
    get.mockResolvedValue({ data: { count: 0, results: [] } });
    renderPage();
    expect(await screen.findByText('Nobody is online right now.')).toBeTruthy();
  });

  it('uses Arabic plural forms and rtl', async () => {
    await i18n.changeLanguage('ar');
    get.mockResolvedValue({ data: { count: 2, results: rows } });
    const { container } = renderPage();
    expect(await screen.findByText('متعلمان متصلان')).toBeTruthy();
    expect(screen.getByText('دقيقة واحدة')).toBeTruthy();
    expect(screen.getByText('3 جلسات')).toBeTruthy();
    expect(container.firstElementChild?.getAttribute('dir')).toBe('rtl');
  });
});
