import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import ar from '../i18n/ar.json';
import en9 from '../i18n/modules/ar9b.en.json';
import ar9 from '../i18n/modules/ar9b.ar.json';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (k: string, o?: Record<string, string>) => {
      let cur: unknown = { ...(ar as Record<string, unknown>), ...ar9 };
      for (const p of k.split('.')) cur = (cur as Record<string, unknown> | undefined)?.[p];
      return typeof cur === 'string' ? cur.replace('{{email}}', o?.email ?? '') : k;
    },
    i18n: { language: 'ar' },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/StaffStepUp', () => ({ default: () => null }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    staffSessions: { list: vi.fn().mockResolvedValue({ data: { results: [{ id: 2, user_id: 2, email: 'other@t.local', is_superuser: false, created_at: '2026-12-10T09:00:00Z', last_seen_at: '2026-12-10T10:30:00Z', ip_address: null, user_agent: '', current: false }] } }), end: vi.fn() },
    integrations: vi.fn().mockResolvedValue({
      data: {
        integrations: [
          { key: 'stripe', group: 'payments', state: 'partial', vars: [] },
          { key: 'brand_new_service', group: 'api', state: 'set', vars: [] },
        ],
      },
    }),
  },
}));

import AdminSessions from './AdminSessions';
import AdminIntegrations from './AdminIntegrations';

const wrap = (ui: React.ReactNode) =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );

describe('AR9b', () => {
  it('side files have the same keys and a draft marker', () => {
    expect(Object.keys(ar9.ar9b.sessions)).toEqual(Object.keys(en9.ar9b.sessions));
    expect(ar9.ar9b.draft_ai).toBeTruthy();
  });

  it('Sessions: Arabic end button names the person', async () => {
    wrap(<AdminSessions />);
    expect(await screen.findByRole('button', { name: 'إنهاء جلسة other@t.local' })).toBeTruthy();
  });

  it('Integrations: Arabic labels from static maps, unknown service shows raw', async () => {
    wrap(<AdminIntegrations />);
    expect(await screen.findByText('سترايب')).toBeTruthy();
    expect(screen.getByText('مضبوط جزئيًا')).toBeTruthy();
    expect(screen.getByText('brand_new_service')).toBeTruthy();
  });
});
