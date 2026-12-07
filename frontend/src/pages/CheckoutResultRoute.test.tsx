import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import Checkout from './Checkout';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({
  fetchBySlug: vi.fn(),
  getProviders: vi.fn(),
  checkout: vi.fn(),
}));

const fakeT = (key: string, def?: unknown) => {
  let text: Any = en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text === 'string') return text;
  return typeof def === 'string' ? def : key;
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: true }) }));
vi.mock('@/contexts/CurrencyContext', () => ({
  useCurrency: () => ({ isDisplayOnly: false, displayCurrency: 'EGP' }),
}));
vi.mock('@/api', () => ({
  coursesApi: { fetchBySlug: mocks.fetchBySlug },
  paymentsApi: {
    getProviders: mocks.getProviders,
    previewPromo: vi.fn(),
    checkout: mocks.checkout,
  },
}));

const COURSE = { id: 7, title: 'Course', price: '300.00', pricing_type: 'one_time', slug: 'c' };
const ORDER = { id: 42, status: 'pending', provider: 'manual' };

function LocationProbe() {
  return <div data-testid="result-page">result</div>;
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/checkout/c']}>
      <Routes>
        <Route path="/checkout/:slug" element={<Checkout />} />
        <Route path="/checkout/result/:orderId" element={<LocationProbe />} />
      </Routes>
    </MemoryRouter>,
  );
}

async function submit() {
  fireEvent.click(await screen.findByRole('checkbox'));
  fireEvent.click(screen.getByRole('button', { name: /place order|proceed|free access/i }));
}

describe('Checkout routes to the payment result page', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchBySlug.mockResolvedValue({ data: COURSE });
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'] } });
  });

  it('goes to the result page after a manual order (201 without redirect)', async () => {
    mocks.checkout.mockResolvedValue({ data: { order: ORDER, checkout: { provider: 'manual', redirect_url: null } } });
    renderPage();
    await submit();
    await screen.findByTestId('result-page');
    expect(mocks.checkout).toHaveBeenCalledWith({ item_type: 'course', item_id: 7 });
  });

  it('goes to the result page for a free grant', async () => {
    mocks.checkout.mockResolvedValue({ data: { order: { ...ORDER, status: 'paid' }, checkout: { free: true } } });
    renderPage();
    await submit();
    await screen.findByTestId('result-page');
  });

  it('goes to the result page when the provider answers 501 with the recorded order', async () => {
    mocks.checkout.mockRejectedValue({ response: { status: 501, data: { order: ORDER } } });
    renderPage();
    await submit();
    await screen.findByTestId('result-page');
  });

  it('stays on checkout and shows the error when the server refuses (no order)', async () => {
    mocks.checkout.mockRejectedValue({ response: { status: 409, data: { detail: 'You already have access to this item.' } } });
    renderPage();
    await submit();
    await screen.findByText('You already have access to this item.');
    await waitFor(() => expect(screen.queryByTestId('result-page')).toBeNull());
  });
});
