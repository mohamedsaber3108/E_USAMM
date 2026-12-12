import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import Checkout from './Checkout';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({
  lang: 'en',
  fetchBySlug: vi.fn(),
  getProviders: vi.fn(),
  previewPromo: vi.fn(),
  checkout: vi.fn(),
}));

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
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: true }) }));
vi.mock('@/contexts/CurrencyContext', () => ({
  useCurrency: () => ({ isDisplayOnly: false, displayCurrency: 'EGP' }),
}));
vi.mock('@/api', () => ({
  coursesApi: { fetchBySlug: mocks.fetchBySlug },
  paymentsApi: {
    getProviders: mocks.getProviders,
    previewPromo: mocks.previewPromo,
    checkout: mocks.checkout,
  },
}));

const COURSE = { id: 7, title: 'Course', price: '300.00', pricing_type: 'one_time', slug: 'c' };

function renderPage() {
  return render(
    <MemoryRouter initialEntries={['/checkout/c']}>
      <Routes>
        <Route path="/checkout/:slug" element={<Checkout />} />
      </Routes>
    </MemoryRouter>,
  );
}

function providers(promo_enabled: boolean | undefined) {
  mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled } });
}

describe('Checkout promo field', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.lang = 'en';
    mocks.fetchBySlug.mockResolvedValue({ data: COURSE });
  });

  it('is hidden when the flag is off', async () => {
    providers(false);
    renderPage();
    await screen.findByText('Course');
    expect(screen.queryByLabelText(en.checkout.promoLabel)).toBeNull();
  });

  it('is hidden when the admin switch hides it, and asks per item', async () => {
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled: true, promo_field_visible: false } });
    renderPage();
    await screen.findByText('Course');
    expect(screen.queryByLabelText(en.checkout.promoLabel)).toBeNull();
    expect(mocks.getProviders).toHaveBeenCalledWith({ item_type: 'course', item_id: 7 });
  });

  it('stays visible when the server sends promo_field_visible true', async () => {
    mocks.getProviders.mockResolvedValue({ data: { providers: ['manual'], promo_enabled: true, promo_field_visible: true } });
    renderPage();
    expect(await screen.findByLabelText(en.checkout.promoLabel)).toBeTruthy();
  });

  it('is hidden when the server does not send the flag', async () => {
    providers(undefined);
    renderPage();
    await screen.findByText('Course');
    expect(screen.queryByLabelText(en.checkout.promoLabel)).toBeNull();
  });

  it('shows original, discount and final price for a valid code, and sends the code on order', async () => {
    providers(true);
    mocks.previewPromo.mockResolvedValue({
      data: { currency: 'EGP', original: '300.00', discount: '30.00', final: '270.00' },
    });
    mocks.checkout.mockResolvedValue({ data: { checkout: {} } });
    renderPage();
    fireEvent.change(await screen.findByLabelText(en.checkout.promoLabel), { target: { value: 'SAVE' } });
    fireEvent.click(screen.getByRole('button', { name: en.checkout.promoApply }));
    await screen.findByText(en.checkout.promoFinal);
    expect(screen.getByText(en.checkout.promoOriginal)).toBeTruthy();
    expect(screen.getByText(en.checkout.promoDiscount)).toBeTruthy();
    expect(screen.getByText(/270/)).toBeTruthy();
    expect(screen.getByText(/−\s*.*30/)).toBeTruthy();
    expect(mocks.previewPromo).toHaveBeenCalledWith({ item_type: 'course', item_id: 7, promo_code: 'SAVE' });

    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: en.checkout.placeOrder }));
    await waitFor(() => expect(mocks.checkout).toHaveBeenCalled());
    // Only the code goes up; the server prices the order.
    expect(mocks.checkout).toHaveBeenCalledWith({ item_type: 'course', item_id: 7, promo_code: 'SAVE' });
  });

  it('shows ONE generic message for an invalid code and keeps the plain price', async () => {
    providers(true);
    mocks.previewPromo.mockRejectedValue({
      response: { status: 400, data: { detail: 'This promotion code cannot be used.' } },
    });
    renderPage();
    fireEvent.change(await screen.findByLabelText(en.checkout.promoLabel), { target: { value: 'NOPE' } });
    fireEvent.click(screen.getByRole('button', { name: en.checkout.promoApply }));
    expect((await screen.findByRole('alert')).textContent).toBe(en.checkout.promoInvalid);
    expect(screen.queryByText(en.checkout.promoFinal)).toBeNull();
    expect(screen.getByText(en.checkout.total)).toBeTruthy();
  });

  it('hides the field if the server answers 404 (flag switched off meanwhile)', async () => {
    providers(true);
    mocks.previewPromo.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    fireEvent.change(await screen.findByLabelText(en.checkout.promoLabel), { target: { value: 'X' } });
    fireEvent.click(screen.getByRole('button', { name: en.checkout.promoApply }));
    await waitFor(() => expect(screen.queryByLabelText(en.checkout.promoLabel)).toBeNull());
  });

  it('renders Arabic text for the field and the error', async () => {
    mocks.lang = 'ar';
    providers(true);
    mocks.previewPromo.mockRejectedValue({ response: { status: 400 } });
    renderPage();
    fireEvent.change(await screen.findByLabelText(ar.checkout.promoLabel), { target: { value: 'NOPE' } });
    fireEvent.click(screen.getByRole('button', { name: ar.checkout.promoApply }));
    expect((await screen.findByRole('alert')).textContent).toBe(ar.checkout.promoInvalid);
  });

  it('has the same promo keys in en.json and ar.json', () => {
    const keys = (o: Record<string, unknown>) => Object.keys(o).filter((k) => k.startsWith('promo')).sort();
    expect(keys(ar.checkout)).toEqual(keys(en.checkout));
    expect(keys(en.checkout).length).toBe(11);
  });

  // Real Arabic: each refusal code shows its own Arabic sentence, not the English one or the generic one.
  it.each([
    ['promo_expired', 'promoExpired'],
    ['promo_used_up', 'promoUsedUp'],
    ['promo_not_for_item', 'promoNotForItem'],
  ])('shows the separate Arabic and English text for %s', async (serverCode, key) => {
    for (const lang of ['ar', 'en'] as const) {
      mocks.lang = lang;
      providers(true);
      mocks.previewPromo.mockRejectedValue({ response: { status: 400, data: { code: serverCode } } });
      const view = renderPage();
      const pack = lang === 'ar' ? ar : en;
      fireEvent.change(await screen.findByLabelText(pack.checkout.promoLabel), { target: { value: 'X' } });
      fireEvent.click(screen.getByRole('button', { name: pack.checkout.promoApply }));
      const shown = (await screen.findByRole('alert')).textContent;
      expect(shown).toBe((pack.checkout as Any)[key]);
      expect(shown).not.toBe(pack.checkout.promoInvalid);
      if (lang === 'ar') expect(shown).toMatch(/[\u0600-\u06FF]/);
      view.unmount();
    }
    const arTexts = ['promoExpired', 'promoUsedUp', 'promoNotForItem', 'promoInvalid'].map((k) => (ar.checkout as Any)[k]);
    expect(new Set(arTexts).size).toBe(4);
  });
});
