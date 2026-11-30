import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminAuditLog from './AdminAuditLog';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ get: vi.fn() }));

const fakeT = (key: string, opts?: Record<string, unknown>) => {
  let text: Any = en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return Object.entries(opts ?? {}).reduce((s, [k, v]) => s.replace(`{{${k}}}`, String(v)), text);
};

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: fakeT, i18n: { language: 'en' } }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true }, isLoading: false, isAuthenticated: true }),
}));
vi.mock('@/api/client', () => ({ default: { get: mocks.get } }));

const ROW = {
  id: 1, user_email: 'a@t.com', user_name: 'Ann', action: 'update', model_name: 'Course',
  object_id: '3', object_repr: 'Intro to SQL', changes: {}, ip_address: '1.2.3.4',
  created_at: '2026-11-10T12:00:00Z',
};
const page = (results: object[]) => ({
  data: { results, total: results.length, page: 1, page_size: 20, total_pages: 1 },
});

function renderAt(url: string) {
  const router = createMemoryRouter([{ path: '*', element: <AdminAuditLog /> }], { initialEntries: [url] });
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
  return router;
}

const lastUrl = () => new URL('http://x' + mocks.get.mock.calls.at(-1)![0]);

beforeEach(() => {
  mocks.get.mockReset().mockResolvedValue(page([ROW]));
});

describe('AdminAuditLog', () => {
  it('has the same keys in en and ar', () => {
    const keys = (o: Any, p = ''): string[] =>
      Object.entries(o).flatMap(([k, v]) => (typeof v === 'object' ? keys(v, p + k + '.') : [p + k]));
    expect(keys((ar as Any).adminAudit).sort()).toEqual(keys((en as Any).adminAudit).sort());
  });

  it('shows the action as a translated label, with Arabic for every action', async () => {
    renderAt('/admin/audit');
    expect(await screen.findByText('Update')).toBeTruthy();
    for (const a of ['create', 'update', 'delete', 'bulk_action']) {
      expect(typeof (ar as Any).adminAudit.actions[a]).toBe('string');
    }
  });

  it('sends filters from the URL to the API', async () => {
    renderAt('/admin/audit-log?actor=ann&action=delete&from=2026-11-01&to=2026-11-30&q=sql&model=Course');
    await screen.findByText('Intro to SQL');
    const p = lastUrl().searchParams;
    expect(p.get('actor')).toBe('ann');
    expect(p.get('action')).toBe('delete');
    expect(p.get('date_from')).toBe('2026-11-01');
    expect(p.get('date_to')).toBe('2026-11-30');
    expect(p.get('search')).toBe('sql');
    expect(p.get('model')).toBe('Course');
  });

  it('writes a filter to the URL with replace, not push', async () => {
    const router = renderAt('/admin/audit-log');
    await screen.findByText('Intro to SQL');
    fireEvent.change(screen.getByLabelText('Person'), { target: { value: 'ann' } });
    await waitFor(() => expect(router.state.location.search).toBe('?actor=ann'));
    expect(router.state.historyAction).toBe('REPLACE');
    fireEvent.change(screen.getByLabelText('From date'), { target: { value: '2026-11-01' } });
    await waitFor(() => expect(router.state.location.search).toContain('from=2026-11-01'));
    expect(router.state.historyAction).toBe('REPLACE');
  });

  it('clear filters empties the URL', async () => {
    const router = renderAt('/admin/audit-log?actor=ann&q=x');
    await screen.findByText('Intro to SQL');
    fireEvent.click(screen.getByRole('button', { name: 'Clear filters' }));
    await waitFor(() => expect(router.state.location.search).toBe(''));
    expect(router.state.historyAction).toBe('REPLACE');
  });

  it('shows the empty state', async () => {
    mocks.get.mockResolvedValue(page([]));
    renderAt('/admin/audit-log');
    expect(await screen.findByText('No audit entries found.')).toBeTruthy();
  });

  it('shows the error state, and a different text for a 400', async () => {
    mocks.get.mockImplementation(async () => { throw new Error('boom'); });
    renderAt('/admin/audit-log');
    expect((await screen.findByRole('alert')).textContent).toContain('Could not load the audit log.');
  });

  it('says the filters are bad on a 400', async () => {
    mocks.get.mockImplementation(async () => { throw Object.assign(new Error('bad'), { response: { status: 400 } }); });
    renderAt('/admin/audit-log?from=nope');
    expect((await screen.findByRole('alert')).textContent).toContain('The filters are not valid');
  });
});
