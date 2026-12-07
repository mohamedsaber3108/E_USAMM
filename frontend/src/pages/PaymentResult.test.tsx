import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import PaymentResult, { resultKind } from './PaymentResult';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ lang: 'en', getOrder: vi.fn() }));

const fakeT = (key: string, def?: unknown) => {
  let text: Any = mocks.lang === 'ar' ? ar : en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text === 'string') return text;
  return typeof def === 'string' ? def : key;
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({ paymentsApi: { getOrder: mocks.getOrder } }));

// API fixtures: the shape OrderSerializer returns.
const order = (over: Record<string, unknown>) => ({
  id: 5,
  reference: 'E-PAY-00000005',
  item_type: 'course',
  course: 7,
  bundle: null,
  item_label: 'Marketing 101',
  amount: '300.00',
  currency: 'EGP',
  provider: 'manual',
  status: 'pending',
  provider_reference: '',
  paid_at: null,
  entitlement_granted: false,
  created_at: '2026-12-07T10:00:00Z',
  ...over,
});

function renderPage(url = '/checkout/result/5?course=marketing-101') {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes>
        <Route path="/checkout/result/:orderId" element={<PaymentResult />} />
      </Routes>
    </MemoryRouter>,
  );
}

const hrefOf = (name: string) => screen.getByRole('link', { name }).getAttribute('href');

describe('PaymentResult', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.lang = 'en';
  });

  it('maps order statuses to a state', () => {
    expect(resultKind('paid')).toBe('success');
    for (const s of ['failed', 'cancelled', 'expired']) expect(resultKind(s)).toBe('failed');
    for (const s of ['created', 'pending', 'authorized', 'requires_action', 'processing']) expect(resultKind(s)).toBe('pending');
    expect(resultKind('refunded')).toBe('unknown');
  });

  it('renders success from a paid order, with course and dashboard links', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'paid', entitlement_granted: true, paid_at: 'x' }) });
    renderPage();
    await screen.findByText(en.paymentResult.successTitle);
    expect(mocks.getOrder).toHaveBeenCalledWith(5);
    expect(screen.getByText(en.paymentResult.successBody)).toBeTruthy();
    expect(screen.getByText('E-PAY-00000005')).toBeTruthy();
    expect(screen.getByText('Marketing 101')).toBeTruthy();
    expect(screen.getByText(/300/)).toBeTruthy();
    expect(hrefOf(en.paymentResult.toCourse)).toBe('/courses/marketing-101');
    expect(hrefOf(en.paymentResult.toDashboard)).toBe('/dashboard');
    expect(screen.getByTestId('payment-result').getAttribute('data-result')).toBe('success');
  });

  it('says access is being set up when paid but not yet granted', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'paid', entitlement_granted: false }) });
    renderPage();
    await screen.findByText(en.paymentResult.successNoAccess);
  });

  it('renders pending with the manual next step, and re-checks on click', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'pending', provider: 'manual' }) });
    renderPage();
    await screen.findByText(en.paymentResult.pendingTitle);
    expect(screen.getByText(en.paymentResult.pendingManualBody)).toBeTruthy();
    expect(screen.queryByText(en.paymentResult.successTitle)).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: en.paymentResult.pendingRefresh }));
    await waitFor(() => expect(mocks.getOrder).toHaveBeenCalledTimes(2));
  });

  it('renders pending for an online provider with its own text', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'processing', provider: 'paymob' }) });
    renderPage();
    await screen.findByText(en.paymentResult.pendingOnlineBody);
  });

  it.each([
    ['failed', 'failedBody'],
    ['cancelled', 'failedCancelled'],
    ['expired', 'failedExpired'],
  ])('renders failed for %s with a try-again link', async (status, key) => {
    mocks.getOrder.mockResolvedValue({ data: order({ status }) });
    renderPage();
    await screen.findByText(en.paymentResult.failedTitle);
    expect(screen.getByText((en.paymentResult as Any)[key])).toBeTruthy();
    expect(hrefOf(en.paymentResult.tryAgain)).toBe('/checkout/marketing-101');
    expect(screen.getByRole('alert')).toBeTruthy();
  });

  it('does not show success from the URL alone: an unpaid order stays pending', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'pending' }) });
    renderPage('/checkout/result/5?course=marketing-101&status=paid');
    await screen.findByText(en.paymentResult.pendingTitle);
    expect(screen.queryByText(en.paymentResult.successTitle)).toBeNull();
  });

  it('shows an error and a dashboard link when the order cannot be loaded', async () => {
    mocks.getOrder.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    await screen.findByText(en.paymentResult.loadError);
    expect(hrefOf(en.paymentResult.toDashboard)).toBe('/dashboard');
  });

  it('links only to the dashboard when no course slug is known', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'paid', entitlement_granted: true }) });
    renderPage('/checkout/result/5');
    await screen.findByText(en.paymentResult.successTitle);
    expect(screen.queryByRole('link', { name: en.paymentResult.toCourse })).toBeNull();
    expect(hrefOf(en.paymentResult.toDashboard)).toBe('/dashboard');
  });

  it('renders Arabic text in a right-to-left container', async () => {
    mocks.lang = 'ar';
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'pending', provider: 'manual' }) });
    renderPage();
    await screen.findByText(ar.paymentResult.pendingTitle);
    expect(screen.getByText(ar.paymentResult.pendingManualBody)).toBeTruthy();
    expect(screen.getByTestId('payment-result').getAttribute('dir')).toBe('rtl');
    // The order reference stays left-to-right inside the RTL page.
    expect(screen.getByText('E-PAY-00000005').getAttribute('dir')).toBe('ltr');
  });

  it('renders English in a left-to-right container', async () => {
    mocks.getOrder.mockResolvedValue({ data: order({ status: 'pending' }) });
    renderPage();
    await screen.findByText(en.paymentResult.pendingTitle);
    expect(screen.getByTestId('payment-result').getAttribute('dir')).toBe('ltr');
  });

  it('has the same paymentResult keys in en.json and ar.json', () => {
    expect(Object.keys(ar.paymentResult).sort()).toEqual(Object.keys(en.paymentResult).sort());
    for (const v of Object.values(ar.paymentResult)) expect((v as string).length).toBeGreaterThan(0);
  });
});
