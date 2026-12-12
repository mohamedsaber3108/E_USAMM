import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';

const api = vi.hoisted(() => ({ exportRequest: vi.fn(), exportLink: vi.fn() }));
vi.mock('@/api/admin', () => ({ adminApi: { access: api } }));
vi.mock('@/api/aiCost', () => ({ apiErrorText: (_e: unknown, fallback: string) => fallback }));
vi.mock('@/components/admin/AdminShared', () => ({
  useAdminGuard: () => ({ user: { is_staff: true }, isLoading: false, isAdmin: true }),
  AdminPageHeader: ({ title }: { title: string }) => <h1>{title}</h1>,
  AdminLoadingSkeleton: () => <div />,
}));
vi.mock('@/components/admin/aiCost/useGuarded', () => ({
  inputClass: '', btnClass: '', primaryClass: '', dangerClass: '',
  useGuarded: () => ({
    ask: async (c: { run: (r: string) => Promise<unknown>; after?: () => void }) => { await c.run('monthly report'); c.after?.(); },
    dialog: null,
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

import AdminExport from './AdminExport';

describe('AdminExport', () => {
  it('asks for an export with a reason and says who must approve it', async () => {
    api.exportRequest.mockResolvedValue({ data: { approval_required: true, approval_id: 7, approval_status: 'pending' } });
    render(<MemoryRouter><AdminExport /></MemoryRouter>);
    fireEvent.change(screen.getByLabelText('adminExport.search'), { target: { value: 'example.test' } });
    fireEvent.click(screen.getByRole('button', { name: 'adminExport.request' }));
    await waitFor(() => expect(api.exportRequest).toHaveBeenCalledWith({ search: 'example.test', format: 'csv', reason: 'monthly report' }));
    expect(await screen.findByRole('status')).toBeTruthy();
  });

  it('gets the signed link and opens it; a refusal is shown', async () => {
    const assign = vi.fn();
    Object.defineProperty(window, 'location', { value: { assign }, writable: true });
    api.exportLink.mockResolvedValueOnce({ data: { url: '/api/v1/admin/users/bulk/export/7/?t=abc', expires_in: 300 } });
    render(<MemoryRouter><AdminExport /></MemoryRouter>);
    fireEvent.change(screen.getByLabelText('adminExport.approvalId'), { target: { value: '7' } });
    fireEvent.click(screen.getByRole('button', { name: 'adminExport.download' }));
    await waitFor(() => expect(assign).toHaveBeenCalledWith('/api/v1/admin/users/bulk/export/7/?t=abc'));
    api.exportLink.mockRejectedValueOnce(new Error('409'));
    fireEvent.click(screen.getByRole('button', { name: 'adminExport.download' }));
    expect(await screen.findByRole('alert')).toBeTruthy();
  });
});
