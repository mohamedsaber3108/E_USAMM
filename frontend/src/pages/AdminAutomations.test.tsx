import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';

const get = vi.fn();
const patch = vi.fn();
vi.mock('@/api/client', () => ({
  default: { get: (...a: unknown[]) => get(...a), patch: (...a: unknown[]) => patch(...a) },
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));

import AdminAutomations from './AdminAutomations';

const row = (over: Record<string, unknown> = {}) => ({
  key: 'inactive_7d', name: 'Inactive 7 days', trigger: 'inactive_7d', category: 'engagement',
  enabled: false, send_mode: 'draft', effective_mode: 'draft', frequency_cap_days: 7,
  trigger_known: true, outbox: { draft: 3, sent: 1 }, ...over,
});
const data = (rows = [row()], on = true) => ({
  platform_switch_on: on, modes: ['off', 'draft', 'approve_each', 'approve_batch'], results: rows,
});

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter>
      <QueryClientProvider client={qc}>
        <AdminAutomations />
      </QueryClientProvider>
    </MemoryRouter>,
  );
}

describe('AdminAutomations', () => {
  beforeEach(async () => {
    get.mockReset();
    patch.mockReset();
    await i18n.changeLanguage('en');
  });

  it('shows rows, stored mail counts and an approvals link, with no auto mode and no send button', async () => {
    get.mockResolvedValue({ data: data() });
    renderPage();
    expect(await screen.findByText('Inactive 7 days')).toBeTruthy();
    expect(screen.getByText('draft: 3')).toBeTruthy();
    expect(screen.getByText('sent: 1')).toBeTruthy();
    expect(screen.getByRole('link', { name: 'Open approvals' }).getAttribute('href')).toBe('/admin/approvals');
    expect(screen.queryByRole('option', { name: 'Automatic' })).toBeNull();
    expect(screen.queryByRole('button')).toBeNull();
    expect(get).toHaveBeenCalledWith('/notifications/admin/automations/');
  });

  it('warns when the platform switch is off', async () => {
    get.mockResolvedValue({ data: data([row()], false) });
    renderPage();
    expect(await screen.findByText(/platform switch for automated mail is off/)).toBeTruthy();
  });

  it('turns an automation on and changes its mode through PATCH', async () => {
    get.mockResolvedValue({ data: data() });
    patch.mockResolvedValue({ data: data([row({ enabled: true })]) });
    renderPage();
    fireEvent.click(await screen.findByRole('checkbox', { name: 'Turn Inactive 7 days on' }));
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/notifications/admin/automations/', { key: 'inactive_7d', enabled: true }));
    await waitFor(() => expect((screen.getByRole('checkbox') as HTMLInputElement).checked).toBe(true));
    fireEvent.change(screen.getByRole('combobox'), { target: { value: 'approve_each' } });
    await waitFor(() => expect(patch).toHaveBeenCalledWith('/notifications/admin/automations/', { key: 'inactive_7d', send_mode: 'approve_each' }));
  });

  it('says it is off on 404 and staff only on 403', async () => {
    get.mockRejectedValue(Object.assign(new Error('off'), { response: { status: 404 } }));
    const first = renderPage();
    expect(await screen.findByText('Mail automations are not turned on yet.')).toBeTruthy();
    first.unmount();
    get.mockRejectedValue(Object.assign(new Error('no'), { response: { status: 403 } }));
    renderPage();
    expect(await screen.findByText('This page is for staff only.')).toBeTruthy();
  });

  it('renders Arabic labels and rtl', async () => {
    await i18n.changeLanguage('ar');
    get.mockResolvedValue({ data: data() });
    const { container } = renderPage();
    expect(await screen.findByText('أتمتة البريد')).toBeTruthy();
    expect(container.querySelector('[dir]')?.getAttribute('dir')).toBe('rtl');
  });
});
