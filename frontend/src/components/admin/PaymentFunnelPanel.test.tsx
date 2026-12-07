import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import PaymentFunnelPanel from './PaymentFunnelPanel';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ lang: 'en', funnel: vi.fn() }));

const fakeT = (key: string, opts?: Any) => {
  let text: Any = mocks.lang === 'ar' ? ar : en;
  for (const part of key.split('.')) text = text?.[part];
  return typeof text === 'string' ? text.replace('{{count}}', String(opts?.count ?? '')) : key;
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang } }),
}));
vi.mock('@/api/admin', () => ({ default: { finance: { funnel: mocks.funnel } } }));

const STAGES = [
  { stage: 'pricing_viewed', events: 10, people: 10, of_previous_pct: null },
  { stage: 'checkout_started', events: 5, people: 5, of_previous_pct: 50 },
  { stage: 'promo_applied', events: 1, people: 1, of_previous_pct: null },
  { stage: 'order_paid', events: 2, people: 2, of_previous_pct: 40 },
  { stage: 'receipt_issued', events: 2, people: 2, of_previous_pct: 100 },
];

describe('PaymentFunnelPanel', () => {
  beforeEach(() => { mocks.lang = 'en'; mocks.funnel.mockReset(); });

  it('shows each step with its share of the step before', async () => {
    mocks.funnel.mockResolvedValue({ data: { stages: STAGES } });
    render(<PaymentFunnelPanel />);
    await waitFor(() => expect(screen.getByTestId('funnel-panel')).toBeTruthy());
    expect(screen.getByText(en.adminFinance.funnel.stages.order_paid)).toBeTruthy();
    expect(screen.getByText('50%')).toBeTruthy();
    expect(screen.getByText('40%')).toBeTruthy();
  });

  it('shows Arabic step names', async () => {
    mocks.lang = 'ar';
    mocks.funnel.mockResolvedValue({ data: { stages: STAGES } });
    render(<PaymentFunnelPanel />);
    await waitFor(() => expect(screen.getByText(ar.adminFinance.funnel.stages.order_paid)).toBeTruthy());
  });

  it('renders nothing while the server flag is off (404)', async () => {
    mocks.funnel.mockRejectedValue({ response: { status: 404 } });
    render(<PaymentFunnelPanel />);
    await waitFor(() => expect(mocks.funnel).toHaveBeenCalled());
    expect(screen.queryByTestId('funnel-panel')).toBeNull();
  });
});
