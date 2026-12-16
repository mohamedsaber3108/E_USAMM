import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import ar from '../i18n/ar.json';
import en9 from '../i18n/modules/ar9d.en.json';
import ar9 from '../i18n/modules/ar9d.ar.json';

const mocks = vi.hoisted(() => ({ get: vi.fn(), packages: vi.fn(), versions: vi.fn(), features: vi.fn(), promoList: vi.fn() }));

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: true }, isLoading: false, isAuthenticated: true }),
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
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/client', () => ({ default: { get: mocks.get } }));
vi.mock('@/api/admin', () => ({
  default: { promoBatch: { list: mocks.promoList } },
}));
vi.mock('@/api', () => ({
  pricingAdminApi: { packages: mocks.packages, versions: mocks.versions, features: mocks.features },
}));

import AdminAuditLog from './AdminAuditLog';
import AdminPackages from './AdminPackages';
import AdminPromoCodes from './AdminPromoCodes';

const wrap = (ui: React.ReactNode) =>
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>,
  );

describe('AR9d', () => {
  it('side files have the same keys and a draft marker', () => {
    expect(Object.keys(ar9.ar9d)).toEqual(Object.keys(en9.ar9d));
    expect(ar9.ar9d.draft_ai).toBeTruthy();
  });

  it('Audit log: Arabic action from a static map, unknown action shows raw, date in Latin digits', async () => {
    mocks.get.mockResolvedValue({
      data: {
        results: [
          { id: 1, user_email: 'a@t.com', user_name: 'Ann', action: 'delete', model_name: 'Course', object_id: '3', object_repr: 'X', changes: {}, ip_address: '1.2.3.4', created_at: '2026-11-10T12:00:00Z' },
          { id: 2, user_email: 'a@t.com', user_name: 'Ann', action: 'brand_new', model_name: 'Course', object_id: '3', object_repr: 'Y', changes: {}, ip_address: '1.2.3.4', created_at: '2026-11-10T12:00:00Z' },
        ],
        total: 2, page: 1, page_size: 20, total_pages: 1,
      },
    });
    wrap(<AdminAuditLog />);
    expect((await screen.findAllByText('حذف')).length).toBeGreaterThan(0);
    expect(screen.getByText('brand_new')).toBeTruthy();
    expect(screen.getAllByText(/2026/).length).toBeGreaterThan(0);
  });

  it('Packages: Arabic status from a static map, unknown status shows raw', async () => {
    mocks.packages.mockResolvedValue({ data: [{ code: 'pro', name: 'Pro', name_ar: 'احترافي', versions: 2, active_version: 1 }] });
    mocks.features.mockResolvedValue({ data: [] });
    mocks.versions.mockResolvedValue({
      data: [
        { id: 1, code: 'pro', version: 1, status: 'active' },
        { id: 2, code: 'pro', version: 2, status: 'weird' },
      ],
    });
    wrap(<AdminPackages />);
    (await screen.findByTestId('open-pro')).click();
    expect(await screen.findByText('نشطة')).toBeTruthy();
    expect(screen.getByText('weird')).toBeTruthy();
  });

  it('Promo codes: Arabic status and scope, date through fmtDate', async () => {
    mocks.promoList.mockResolvedValue({
      data: {
        results: [{
          id: 5, code: 'SAVE10', discount_type: 'percent', discount_value: '10.00', currency: 'EGP',
          min_order_amount: '0.00', max_uses: 5, uses_count: 2, per_user_limit: 1, starts_at: null,
          expires_at: '2026-12-10T09:00:00Z', is_active: true, hidden: false, deleted_at: null,
          scope_item_type: 'course', scope_item_ids: [3], first_purchase_only: false,
        }],
      },
    });
    wrap(<AdminPromoCodes />);
    expect(await screen.findByText('SAVE10')).toBeTruthy();
    expect(screen.getByText(/مفعّل/)).toBeTruthy();
    expect(screen.getAllByText(/الدورات/).length).toBeGreaterThan(0);
    expect(screen.getByText(/2026/)).toBeTruthy();
  });
});
