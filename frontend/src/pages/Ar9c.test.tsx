import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import ar from '../i18n/ar.json';
import en9 from '../i18n/modules/ar9c.en.json';
import ar9 from '../i18n/modules/ar9c.ar.json';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (k: string) => {
      let cur: unknown = { ...(ar as Record<string, unknown>), ...ar9 };
      for (const p of k.split('.')) cur = (cur as Record<string, unknown> | undefined)?.[p];
      return typeof cur === 'string' ? cur : k;
    },
    i18n: { language: 'ar' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/admin/design/useEnabledFlags', () => ({ useEnabledFlags: () => ({ loaded: true, isOn: () => true }) }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    approvals: {
      list: vi.fn().mockResolvedValue({
        data: {
          results: [
            { id: 7, kind: 'refund', status: 'approved', requested_by: 'a@t.local', reason: 'r', payload: {}, created_at: '2026-12-10T09:00:00Z', expires_at: '2026-12-11T09:00:00Z', decided_by: 'b@t.local', decided_at: '2026-12-10T10:00:00Z', decision_note: '', can_decide: false, superuser_only: false },
            { id: 8, kind: 'brand_new_kind', status: 'rejected', requested_by: null, reason: 'x', payload: {}, created_at: '2026-12-10T09:00:00Z', expires_at: '2026-12-11T09:00:00Z', decided_by: null, decided_at: null, decision_note: '', can_decide: false, superuser_only: false },
          ],
        },
      }),
      decide: vi.fn(),
    },
    inbox: {
      list: vi.fn().mockResolvedValue({
        data: { open_count: 1, results: [{ id: 1, severity: 'critical', category: 'ops.disk', title: 'Disk', body: '', count: 1, status: 'open', last_seen_at: '2026-12-10T09:00:00Z' }] },
      }),
      ack: vi.fn(),
    },
  },
}));

import AdminApprovals from './AdminApprovals';
import AdminInbox from './AdminInbox';

const wrap = (ui: React.ReactNode) =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );

describe('AR9c', () => {
  it('side files have the same keys and a draft marker', () => {
    expect(Object.keys(ar9.ar9c)).toEqual(Object.keys(en9.ar9c));
    expect(ar9.ar9c.draft_ai).toBeTruthy();
  });

  it('Approvals: Arabic kind and status from static maps, unknown kind shows raw', async () => {
    wrap(<AdminApprovals />);
    expect(await screen.findByText('استرداد')).toBeTruthy();
    expect(screen.getByText('تمت الموافقة')).toBeTruthy();
    expect(screen.getByText('brand_new_kind')).toBeTruthy();
    expect(screen.getByText('مرفوض')).toBeTruthy();
  });

  it('Inbox: Arabic severity and open count in Latin digits', async () => {
    wrap(<AdminInbox />);
    expect(await screen.findByText('حرج')).toBeTruthy();
    expect(screen.getByText(/مفتوحة \(1\)/)).toBeTruthy();
  });
});
