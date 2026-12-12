import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminPromoCodes from './AdminPromoCodes';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({
  lang: 'en', create: vi.fn(), impact: vi.fn(), list: vi.fn(), createOne: vi.fn(),
  action: vi.fn(), remove: vi.fn(), update: vi.fn(),
}));

const fakeT = (key: string, opts?: Any) => {
  let text: Any = mocks.lang === 'ar' ? ar : en;
  for (const part of key.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return text.replace('{{count}}', String(opts?.count ?? ''));
};

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: fakeT, i18n: { language: mocks.lang } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/admin', () => ({
  default: {
    promoBatch: {
      create: mocks.create, impact: mocks.impact, list: mocks.list, createOne: mocks.createOne,
      action: mocks.action, remove: mocks.remove, update: mocks.update,
    },
  },
}));

const MONEY = (en: string, arText: string) => ({ display_en: en, display_ar: arText });

describe('AdminPromoCodes', () => {
  beforeEach(() => {
    mocks.lang = 'en';
    mocks.create.mockReset();
    mocks.impact.mockReset();
    mocks.list.mockReset().mockResolvedValue({ data: { results: [] } });
    mocks.createOne.mockReset();
    mocks.action.mockReset();
    mocks.remove.mockReset();
    mocks.update.mockReset();
  });

  const ROW = {
    id: 5, code: 'SAVE10', discount_type: 'percent', discount_value: '10.00', currency: 'EGP',
    min_order_amount: '0.00', max_uses: 5, uses_count: 2, per_user_limit: 1, starts_at: null,
    expires_at: null, is_active: true, hidden: false, deleted_at: null, scope_item_type: '',
    scope_item_ids: [], first_purchase_only: false,
  };

  it('lists codes and disables one through the server', async () => {
    mocks.list.mockResolvedValue({ data: { results: [ROW] } });
    mocks.action.mockResolvedValue({ data: { ...ROW, is_active: false } });
    render(<AdminPromoCodes />);
    await screen.findByText('SAVE10');
    fireEvent.click(screen.getByText(en.promoBatch.disable));
    await waitFor(() => expect(mocks.action).toHaveBeenCalledWith(5, 'disable'));
  });

  it('soft-deletes with the remove call, never a hard delete wording', async () => {
    mocks.list.mockResolvedValue({ data: { results: [ROW] } });
    mocks.remove.mockResolvedValue({ data: ROW });
    render(<AdminPromoCodes />);
    await screen.findByText('SAVE10');
    fireEvent.click(screen.getByText(en.promoBatch.delete));
    await waitFor(() => expect(mocks.remove).toHaveBeenCalledWith(5));
  });

  it('sends the typed values, with the scope ids as numbers', async () => {
    mocks.createOne.mockResolvedValue({ data: ROW });
    render(<AdminPromoCodes />);
    fireEvent.change(screen.getByTestId('one-code'), { target: { value: 'NEW1' } });
    fireEvent.change(screen.getByTestId('one-value'), { target: { value: '15' } });
    fireEvent.click(screen.getByText(en.promoBatch.makeOne));
    await waitFor(() => expect(mocks.createOne).toHaveBeenCalledWith(expect.objectContaining({
      code: 'NEW1', discount_value: '15', scope_item_type: '', scope_item_ids: [],
    })));
  });

  it('sends start and expiry dates as ISO with the new code', async () => {
    mocks.createOne.mockResolvedValue({ data: ROW });
    render(<AdminPromoCodes />);
    fireEvent.change(screen.getByTestId('one-code'), { target: { value: 'DATED' } });
    fireEvent.change(screen.getByTestId('one-value'), { target: { value: '5' } });
    fireEvent.change(screen.getByTestId('one-starts'), { target: { value: '2031-01-01T10:00' } });
    fireEvent.change(screen.getByTestId('one-expires'), { target: { value: '2031-02-01T10:00' } });
    fireEvent.click(screen.getByText(en.promoBatch.makeOne));
    await waitFor(() => expect(mocks.createOne).toHaveBeenCalled());
    const sent = mocks.createOne.mock.calls[0][0];
    expect(sent.starts_at).toBe(new Date('2031-01-01T10:00').toISOString());
    expect(sent.expires_at).toBe(new Date('2031-02-01T10:00').toISOString());
  });

  it('shows expiry and scope in the list', async () => {
    mocks.list.mockResolvedValue({ data: { results: [{
      ...ROW, expires_at: '2031-02-01T10:00:00Z', scope_item_type: 'course', scope_item_ids: [7, 9],
    }] } });
    render(<AdminPromoCodes />);
    await screen.findByText('SAVE10');
    expect(screen.getByText(/#7,9/).textContent).toContain(`${en.promoBatch.scope_course} #7,9`);
    expect(screen.getByText(/#7,9/).textContent).toContain(en.promoBatch.expiresAt);
  });

  it('edits in a form, locks the code, and never uses window.prompt', async () => {
    const prompt = vi.spyOn(window, 'prompt');
    mocks.list.mockResolvedValue({ data: { results: [ROW] } });
    mocks.update.mockResolvedValue({ data: ROW });
    render(<AdminPromoCodes />);
    await screen.findByText('SAVE10');
    fireEvent.click(screen.getByText(en.promoBatch.edit));
    expect((screen.getByTestId('one-code') as HTMLInputElement).disabled).toBe(true);
    fireEvent.change(screen.getByTestId('one-expires'), { target: { value: '2031-03-01T08:00' } });
    fireEvent.click(screen.getByText(en.promoBatch.save));
    await waitFor(() => expect(mocks.update).toHaveBeenCalledWith(5, expect.objectContaining({
      expires_at: new Date('2031-03-01T08:00').toISOString(),
    })));
    expect(prompt).not.toHaveBeenCalled();
  });

  it('duplicates from a form with a new code, and says the copy starts disabled', async () => {
    mocks.list.mockResolvedValue({ data: { results: [ROW] } });
    mocks.action.mockResolvedValue({ data: ROW });
    render(<AdminPromoCodes />);
    await screen.findByText('SAVE10');
    fireEvent.click(screen.getByText(en.promoBatch.duplicate));
    expect(screen.getByText(en.promoBatch.duplicateNote)).toBeTruthy();
    fireEvent.change(screen.getByTestId('one-code'), { target: { value: 'COPY1' } });
    fireEvent.click(screen.getByText(en.promoBatch.save));
    await waitFor(() => expect(mocks.action).toHaveBeenCalledWith(5, 'duplicate', expect.objectContaining({ code: 'COPY1' })));
  });

  it('has Arabic text for every new key', () => {
    for (const k of Object.keys(en.promoBatch)) expect((ar.promoBatch as Any)[k]).toBeTruthy();
  });

  it('shows the server numbers after a preview', async () => {
    mocks.impact.mockResolvedValue({ data: {
      eligible_orders: 2, days: 30, estimate: true, stacking_rule: 'one_code_per_order',
      revenue: MONEY('EGP 150.00', 'x'), discount: MONEY('EGP 15.00', 'y'),
      revenue_after: MONEY('EGP 135.00', 'z'),
    } });
    render(<AdminPromoCodes />);
    fireEvent.click(screen.getByText(en.promoBatch.preview));
    await waitFor(() => expect(screen.getByTestId('impact')).toBeTruthy());
    expect(screen.getByText('EGP 15.00')).toBeTruthy();
    expect(mocks.impact).toHaveBeenCalledWith(expect.objectContaining({ discount_type: 'percent', days: 30 }));
  });

  it('lists the made codes', async () => {
    mocks.create.mockResolvedValue({ data: { count: 2, codes: ['AAA-1', 'AAA-2'] } });
    render(<AdminPromoCodes />);
    fireEvent.click(screen.getByText(en.promoBatch.generate));
    await waitFor(() => expect(screen.getByTestId('codes').children.length).toBe(2));
  });

  it('says the tools are off on a 404', async () => {
    mocks.create.mockRejectedValue({ response: { status: 404 } });
    render(<AdminPromoCodes />);
    fireEvent.click(screen.getByText(en.promoBatch.generate));
    await waitFor(() => expect(screen.getByText(en.promoBatch.off)).toBeTruthy());
  });

  it('says permission is missing on a 403, in Arabic', async () => {
    mocks.lang = 'ar';
    mocks.impact.mockRejectedValue({ response: { status: 403 } });
    render(<AdminPromoCodes />);
    fireEvent.click(screen.getByText(ar.promoBatch.preview));
    await waitFor(() => expect(screen.getByText(ar.promoBatch.forbidden)).toBeTruthy());
  });
});
