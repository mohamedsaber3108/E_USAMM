import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import Checkout from './Checkout';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({
  fetchBySlug: vi.fn(), getProviders: vi.fn(), previewPromo: vi.fn(), checkout: vi.fn(),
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
    getProviders: mocks.getProviders, previewPromo: mocks.previewPromo, checkout: mocks.checkout,
    reportPricingViewed: vi.fn().mockResolvedValue({}),
  },
}));

const COURSE = { id: 7, title: 'Course', price: '300.00', pricing_type: 'one_time', slug: 'c' };

function renderAt(url: string) {
  return render(
    <MemoryRouter initialEntries={[url]}>
      <Routes><Route path="/checkout/:slug" element={<Checkout />} /></Routes>
    </MemoryRouter>,
  );
}

describe('Checkout ?promo=CODE link (P24-A4-T4)', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.fetchBySlug.mockResolvedValue({ data: COURSE });
  });

  it('prices the code from the link once, through the server preview', async () => {
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled: true } });
    mocks.previewPromo.mockResolvedValue({ data: { currency: 'EGP', original: '300.00', discount: '30.00', final: '270.00' } });
    renderAt('/checkout/c?promo=SAVE');
    await screen.findByText(en.checkout.promoFinal);
    expect(mocks.previewPromo).toHaveBeenCalledTimes(1);
    expect(mocks.previewPromo).toHaveBeenCalledWith({ item_type: 'course', item_id: 7, promo_code: 'SAVE' });
  });

  it('shows the one generic message when the server refuses the linked code', async () => {
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled: true } });
    mocks.previewPromo.mockRejectedValue({ response: { status: 400 } });
    renderAt('/checkout/c?promo=NOPE');
    await screen.findByText(en.checkout.promoInvalid);
  });

  it('does nothing when the promo field is hidden', async () => {
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled: true, promo_field_visible: false } });
    renderAt('/checkout/c?promo=SAVE');
    await screen.findByText('Course');
    await waitFor(() => expect(mocks.previewPromo).not.toHaveBeenCalled());
  });
});
