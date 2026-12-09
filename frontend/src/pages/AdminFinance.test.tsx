import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';

const approveRefund = vi.fn().mockResolvedValue({});
const rejectRefund = vi.fn().mockResolvedValue({});
const refunds = [{ id: 7, reference: 'R7', order_reference: 'O7', amount_minor: 1000, currency: 'EGP', status: 'requested', reason: '', created_at: '' }];

vi.mock('@/api/admin', () => ({
  default: {
    finance: {
      overview: vi.fn().mockResolvedValue({ data: null }),
      transactions: vi.fn().mockResolvedValue({ data: [] }),
      refunds: vi.fn().mockImplementation(() => Promise.resolve({ data: refunds })),
      approveRefund: (...a: unknown[]) => approveRefund(...a),
      rejectRefund: (...a: unknown[]) => rejectRefund(...a),
    },
  },
}));
vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }) }));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/PaymentFunnelPanel', () => ({ default: () => null }));

import AdminFinance from './AdminFinance';

describe('AdminFinance refund reason', () => {
  beforeEach(() => { approveRefund.mockClear(); rejectRefund.mockClear(); });

  it('requires a reason before approving and sends it', async () => {
    render(<AdminFinance />);
    fireEvent.click(await screen.findByText('adminFinance.tabs.refunds'));
    fireEvent.click(await screen.findByText('adminFinance.approve'));
    const submit = screen.getByText('adminFinance.reasonSubmit') as HTMLButtonElement;
    expect(submit.closest('button')!.disabled).toBe(true);
    fireEvent.change(screen.getByLabelText('adminFinance.reasonLabel'), { target: { value: ' duplicate ' } });
    fireEvent.click(submit);
    await waitFor(() => expect(approveRefund).toHaveBeenCalledWith(7, 'duplicate'));
  });

  it('sends the reason on reject', async () => {
    render(<AdminFinance />);
    fireEvent.click(await screen.findByText('adminFinance.tabs.refunds'));
    fireEvent.click(await screen.findByText('adminFinance.reject'));
    fireEvent.change(screen.getByLabelText('adminFinance.reasonLabel'), { target: { value: 'fraud' } });
    fireEvent.click(screen.getByText('adminFinance.reasonSubmit'));
    await waitFor(() => expect(rejectRefund).toHaveBeenCalledWith(7, 'fraud'));
  });
});
