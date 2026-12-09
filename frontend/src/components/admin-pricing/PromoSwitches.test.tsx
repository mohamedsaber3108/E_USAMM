import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { RatesTab } from './RatesTab';
import { CoursesTab } from './CoursesTab';
import type { AdminPricingCourse, AdminPricingRates } from '@/api/admin';
import { EMPTY_FILTERS } from './shared';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (_k: string, def?: unknown) => (typeof def === 'string' ? def : _k),
    i18n: { language: 'en' },
  }),
}));

const rates = (over: Partial<AdminPricingRates> = {}): AdminPricingRates => ({
  base_currency: 'EGP', provider: 'manual', stale_after_hours: 48, rates: [], ladder_preview: [],
  usd_surcharge: '0.00', usd_surcharge_updated_at: null, rounding: 'ceiling', price_decimals: {},
  rate_sync_enabled: false, rate_sync_source: '',
  enforce_price_points: false, promo_field_visible: true, promo_field_overrides: [],
  ...over,
});

function renderRates(r: AdminPricingRates, h: { sw?: any; ov?: any } = {}) {
  const sw = h.sw ?? vi.fn();
  const ov = h.ov ?? vi.fn();
  render(
    <RatesTab rates={r} draft={{}} setDraft={() => {}} onSave={() => {}} onSaveSurcharge={() => {}}
      onSync={() => {}} busy={null} lang="en" onSaveSwitch={sw} onSaveOverride={ov} />,
  );
  return { sw, ov };
}

describe('promo field switch in admin pricing', () => {
  it('turns the global promo field off', () => {
    const { sw } = renderRates(rates());
    const toggle = screen.getByRole('switch', { name: 'Show the promo code field at checkout' });
    expect(toggle.getAttribute('aria-checked')).toBe('true');
    fireEvent.click(toggle);
    expect(sw).toHaveBeenCalledWith({ promo_field_visible: false });
  });

  it('turns the enforce switch on', () => {
    const { sw } = renderRates(rates());
    fireEvent.click(screen.getByRole('switch', { name: 'Only allow the approved price ladder' }));
    expect(sw).toHaveBeenCalledWith({ enforce_price_points: true });
  });

  it('saves a per-item override and removes one', () => {
    const { ov } = renderRates(rates({ promo_field_overrides: [{ item_type: 'bundle', item_id: 4, visible: true }] }));
    fireEvent.change(screen.getByLabelText('Item number'), { target: { value: '7' } });
    fireEvent.change(screen.getByLabelText('Promo field'), { target: { value: 'hide' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save rule' }));
    expect(ov).toHaveBeenCalledWith('course', 7, false);
    fireEvent.click(screen.getByRole('button', { name: 'Remove rule' }));
    expect(ov).toHaveBeenCalledWith('bundle', 4, null);
  });

  it('keeps Save rule disabled without an item number', () => {
    renderRates(rates());
    expect((screen.getByRole('button', { name: 'Save rule' }) as HTMLButtonElement).disabled).toBe(true);
  });

  it('has the same new adminPricing keys in en.json and ar.json', () => {
    const e = Object.keys(en.adminPricing).sort();
    const a = Object.keys(ar.adminPricing).sort();
    expect(a).toEqual(e);
    expect(Object.keys(ar.adminPricing.tab)).toEqual(Object.keys(en.adminPricing.tab));
  });
});

describe('price warnings and free-form input', () => {
  const row = {
    id: 3, slug: 's', title: 'Course S', category_id: 1, category_name: 'C', status: 'published',
    pricing_type: 'one_time', price: '275.00', base_price_egp: 275, currency: 'EGP', is_free: false,
    is_valid: true, issues: [], price_quotes: {}, enrollment_count: 0, updated_at: '',
    warnings: [{ code: 'off_ladder', message: 'Outside the suggested ladder.' }],
  } as unknown as AdminPricingCourse;

  const tab = (freeForm: boolean, onChangePrice = vi.fn()) => {
    render(
      <CoursesTab
        list={{ count: 1, page: 1, page_size: 100, approved_price_points: [250, 300], results: [row] }}
        points={[250, 300]} filters={EMPTY_FILTERS} setFilter={() => {}} categories={[]}
        selected={new Set()} toggleRow={() => {}} toggleAll={() => {}} onChangePrice={onChangePrice}
        busy={null} bulkPrice="" setBulkPrice={() => {}} onApplyBulk={() => {}} quoteCurrencies={[]}
        lang="en" page={1} setPage={() => {}} freeForm={freeForm}
      />,
    );
    return onChangePrice;
  };

  it('shows the server warning under the price', () => {
    tab(true);
    expect(screen.getByText('Outside the suggested ladder.')).toBeTruthy();
  });

  it('lets the admin type an off-ladder price when the enforce switch is off', () => {
    const onChange = tab(true);
    const input = screen.getByLabelText('Base price: Course S');
    fireEvent.change(input, { target: { value: '275' } });
    fireEvent.change(input, { target: { value: '280' } });
    fireEvent.click(screen.getByRole('button', { name: 'Save' }));
    expect(onChange).toHaveBeenCalledWith(row, '280');
  });

  it('shows only the ladder select when the enforce switch is on', () => {
    tab(false);
    expect(screen.getByLabelText('Base price: Course S').tagName).toBe('SELECT');
  });
});
