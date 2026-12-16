import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import ar from '../i18n/modules/ar9.ar.json';
import en from '../i18n/modules/ar9.en.json';

const refunds = [
  { id: 7, reference: 'R7', order_reference: 'O7', amount_minor: 1000, currency: 'EGP', status: 'partially_refunded', reason: '', created_at: '' },
  { id: 8, reference: 'R8', order_reference: 'O8', amount_minor: 500, currency: 'EGP', status: 'weird_new_status', reason: '', created_at: '' },
];

vi.mock('@/api/admin', () => ({
  default: {
    finance: {
      overview: vi.fn().mockResolvedValue({ data: null }),
      transactions: vi.fn().mockResolvedValue({ data: [] }),
      refunds: vi.fn().mockImplementation(() => Promise.resolve({ data: refunds })),
    },
  },
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (k: string) => {
      const parts = k.split('.');
      let cur: unknown = ar;
      for (const p of parts) cur = (cur as Record<string, unknown> | undefined)?.[p];
      return typeof cur === 'string' ? cur : k;
    },
    i18n: { language: 'ar' },
  }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/PaymentFunnelPanel', () => ({ default: () => null }));

import AdminFinance from './AdminFinance';
import { fireEvent } from '@testing-library/react';

describe('AR9 finance status labels', () => {
  it('side files have the same status keys', () => {
    expect(Object.keys(ar.ar9Finance.status).sort()).toEqual(Object.keys(en.ar9Finance.status).sort());
    expect(ar.ar9Finance.draft_ai).toBeTruthy();
  });

  it('shows Arabic for a known status and the raw value for an unknown one', async () => {
    render(<AdminFinance />);
    fireEvent.click(await screen.findByText('adminFinance.tabs.refunds'));
    expect(await screen.findByText('استرداد جزئي')).toBeTruthy();
    expect(screen.getByText('weird_new_status')).toBeTruthy();
  });
});
