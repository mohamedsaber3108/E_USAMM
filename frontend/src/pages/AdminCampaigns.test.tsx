import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import i18n from '@/i18n';

const get = vi.fn();
const post = vi.fn();
const patch = vi.fn();
const boxes = vi.fn();
vi.mock('@/api/client', () => ({
  default: { get: (...a: unknown[]) => get(...a), post: (...a: unknown[]) => post(...a), patch: (...a: unknown[]) => patch(...a) },
}));
vi.mock('@/api', () => ({ mailboxApi: { list: (...a: unknown[]) => boxes(...a) } }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: { id: 1, is_staff: true, is_superuser: false } }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
const toast = { error: vi.fn(), success: vi.fn() };
vi.mock('sonner', () => ({ toast: { error: (...a: unknown[]) => toast.error(...a), success: (...a: unknown[]) => toast.success(...a) } }));

import AdminCampaigns from './AdminCampaigns';

const camp = (over: Record<string, unknown> = {}) => ({
  id: 5, name: 'Spring push', segment: 2, template_key: 'inactive_7d', category: 'marketing', mailbox: null,
  send_mode: 'approve_batch', status: 'draft', created_by: 1, approved_by: null, approved_at: null, started_at: null,
  send_at: null, timezone: 'Africa/Cairo', quiet_hours_enabled: true, created_at: '2098-01-01T10:00:00Z', ...over,
});
const report = { campaign: 5, status: 'sending', total: 40, sent: 30, failed: 1, bounced: 2, unsubscribed: 3, queued: 4, pending: 0, suppressed: 1, skipped: 1, blocked: 0 };

function serve(rows: unknown[], over: Record<string, unknown> = {}) {
  get.mockImplementation(async (url: string) => {
    if (url in over) {
      const v = over[url];
      if (v instanceof Error) throw v;
      return { data: v };
    }
    if (url === '/notifications/admin/campaigns/') return { data: { results: rows } };
    if (url === '/analytics/admin/segments/') return { data: { results: [{ id: 2, name: 'Quiet learners', invalid: false }] } };
    if (url.endsWith('/report/')) return { data: report };
    if (url.endsWith('/preview/')) return { data: { recipients: 12 } };
    throw new Error(`unexpected ${url}`);
  });
}
const httpErr = (status: number) => Object.assign(new Error('x'), { response: { status } });

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <MemoryRouter>
      <QueryClientProvider client={qc}>
        <AdminCampaigns />
      </QueryClientProvider>
    </MemoryRouter>,
  );
}
const open = async (name = 'Spring push') => fireEvent.click(await screen.findByRole('button', { name: `Open ${name}` }));

describe('AdminCampaigns', () => {
  beforeEach(async () => {
    get.mockReset();
    post.mockReset();
    patch.mockReset();
    boxes.mockReset();
    toast.error.mockReset();
    toast.success.mockReset();
    boxes.mockResolvedValue({ data: { results: [{ id: 9, name: 'm', display_name: 'Support box', is_active: true }], max_mailboxes: 3 } });
    await i18n.changeLanguage('en');
  });

  it('says it is off on 404 and staff only on 403, with no form', async () => {
    serve([], { '/notifications/admin/campaigns/': httpErr(404) });
    const first = renderPage();
    expect(await screen.findByText('Email campaigns are not turned on yet.')).toBeTruthy();
    expect(screen.queryByRole('form')).toBeNull();
    first.unmount();
    serve([], { '/notifications/admin/campaigns/': httpErr(403) });
    renderPage();
    expect(await screen.findByText('Only staff with campaign access can use this page.')).toBeTruthy();
  });

  it('creates a draft with the typed fields and offers no send control', async () => {
    serve([]);
    post.mockResolvedValue({ data: camp() });
    renderPage();
    expect(await screen.findByText('No campaigns yet.')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: ' Spring push ' } });
    fireEvent.change(screen.getByLabelText(/Template key/), { target: { value: 'inactive_7d' } });
    await screen.findByRole('option', { name: 'Quiet learners' });
    fireEvent.change(screen.getByLabelText(/^Segment/), { target: { value: '2' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));
    await waitFor(() => expect(post).toHaveBeenCalledTimes(1));
    const [url, body] = post.mock.calls[0];
    expect(url).toBe('/notifications/admin/campaigns/');
    expect(body).toMatchObject({ name: 'Spring push', template_key: 'inactive_7d', segment_id: '2', send_mode: 'draft', send_at: null, timezone: 'Africa/Cairo', quiet_hours_enabled: true });
    expect(screen.queryByRole('option', { name: /Auto/ })).toBeNull();
    expect(screen.queryByRole('button', { name: /Start send|Set send time/ })).toBeNull();
  });

  it('shows notes for no segment and no mailbox, and the form resets by counter after create', async () => {
    serve([]);
    post.mockResolvedValue({ data: camp({ id: 7 }) });
    renderPage();
    expect(await screen.findByText('With no segment, nobody gets this campaign. The server refuses to send it.')).toBeTruthy();
    expect(screen.getByText('With no mailbox, the platform default sender is used.')).toBeTruthy();
    expect((screen.getByLabelText(/Template key/) as HTMLInputElement).getAttribute('aria-describedby')).toBeTruthy();
    fireEvent.change(screen.getByLabelText('Name'), { target: { value: 'One' } });
    fireEvent.change(screen.getByLabelText(/Template key/), { target: { value: 'k' } });
    fireEvent.click(screen.getByRole('button', { name: 'Create draft' }));
    await waitFor(() => expect(post).toHaveBeenCalledTimes(1));
    await waitFor(() => expect((screen.getByLabelText('Name') as HTMLInputElement).value).toBe(''));
  });

  it('opening a campaign moves focus to its heading', async () => {
    serve([camp()]);
    renderPage();
    await open();
    const h = await screen.findByRole('heading', { name: 'Spring push' });
    await waitFor(() => expect(document.activeElement).toBe(h));
  });

  it('disables Send for approval when the campaign has no segment', async () => {
    serve([camp({ segment: null })]);
    renderPage();
    await open();
    expect((await screen.findByRole('button', { name: 'Send for approval' })).hasAttribute('disabled')).toBe(true);
  });

  it('shows the raw status when it is unknown, and a note for paused', async () => {
    serve([camp({ status: 'weird_state' }), camp({ id: 6, name: 'Paused one', status: 'paused', approved_by: 2 })]);
    renderPage();
    await open();
    expect((await screen.findByTestId('campaign-status')).textContent).toBe('weird_state');
    await open('Paused one');
    expect(await screen.findByTestId('paused-note')).toBeTruthy();
  });

  it('hides a recipient count under 5', async () => {
    serve([camp()], { '/notifications/admin/campaigns/5/preview/': { recipients: 3 } });
    renderPage();
    await open();
    fireEvent.click(await screen.findByRole('button', { name: 'Count recipients' }));
    expect(await screen.findByText('Fewer than 5 recipients. The number is hidden to protect privacy.')).toBeTruthy();
    expect(screen.queryByText(/3 recipients/)).toBeNull();
  });

  it('shows a short wait message on 429', async () => {
    serve([camp({ status: 'pending_approval', created_by: 2 })]);
    post.mockRejectedValue(httpErr(429));
    renderPage();
    await open();
    fireEvent.click(await screen.findByRole('button', { name: 'Approve this campaign' }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('Too many requests. Wait a little and try again.'));
  });

  it('draft: counts recipients, submits for approval, shows no approve or send', async () => {
    serve([camp()]);
    post.mockResolvedValue({ data: camp({ status: 'pending_approval' }) });
    renderPage();
    await open();
    fireEvent.click(await screen.findByRole('button', { name: 'Count recipients' }));
    expect(await screen.findByText('12 recipients now')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Approve this campaign' })).toBeNull();
    expect(screen.queryByRole('button', { name: /Start send/ })).toBeNull();
    fireEvent.click(screen.getByRole('button', { name: 'Send for approval' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/notifications/admin/campaigns/5/submit/'));
  });

  it('hides approve for the author and shows it for another user', async () => {
    serve([camp({ status: 'pending_approval', created_by: 1 }), camp({ id: 6, name: 'Other', status: 'pending_approval', created_by: 2 })]);
    post.mockResolvedValue({ data: {} });
    renderPage();
    await open();
    expect(await screen.findByTestId('self-approval-note')).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Approve this campaign' })).toBeNull();
    await open('Other');
    fireEvent.click(await screen.findByRole('button', { name: 'Approve this campaign' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/notifications/admin/campaigns/6/approve/'));
  });

  it('approved: draft mode cannot start; approved by someone else can start with the schedule', async () => {
    serve([camp({ status: 'approved', send_mode: 'draft', approved_by: 2 })]);
    const first = renderPage();
    await open();
    expect(await screen.findByTestId('draft-mode-blocked')).toBeTruthy();
    expect(screen.queryByRole('button', { name: /Start send|Set send time/ })).toBeNull();
    first.unmount();

    serve([camp({ status: 'approved', approved_by: 2, approved_at: '2098-01-02T10:00:00Z' })]);
    post.mockResolvedValue({ data: {} });
    renderPage();
    await open();
    fireEvent.click(await screen.findByRole('button', { name: 'Start send' }));
    expect(post).not.toHaveBeenCalled();
    const group = await screen.findByRole('group', { name: /Start sending this campaign/ });
    expect(document.activeElement).toBe(group);
    fireEvent.click(screen.getByRole('button', { name: 'Yes, start the send' }));
    await waitFor(() => expect(post).toHaveBeenCalledTimes(1));
    expect(post.mock.calls[0][0]).toBe('/notifications/admin/campaigns/5/send/');
    expect(post.mock.calls[0][1]).toEqual({ send_at: null, timezone: 'Africa/Cairo', quiet_hours_enabled: true });
  });

  it('sending: shows the report counts and the next batch step; cancel asks first', async () => {
    serve([camp({ status: 'sending', approved_by: 2 })]);
    post.mockResolvedValue({ data: {} });
    renderPage();
    await open();
    expect((await screen.findByTestId('report-sent')).textContent).toBe('30');
    expect(screen.getByTestId('report-bounced').textContent).toBe('2');
    fireEvent.click(screen.getByRole('button', { name: 'Send next batch' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/notifications/admin/campaigns/5/send-next-batch/'));
    fireEvent.click(screen.getByRole('button', { name: 'Cancel campaign' }));
    expect(post).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole('button', { name: 'Yes, cancel it' }));
    await waitFor(() => expect(post).toHaveBeenCalledWith('/notifications/admin/campaigns/5/cancel/'));
  });

  it('scheduled in the future: shows the time and no batch button; empty report says so', async () => {
    serve([camp({ status: 'scheduled', approved_by: 2, send_at: '2098-06-01T10:00:00Z' })], {
      '/notifications/admin/campaigns/5/report/': { ...report, total: 0 },
    });
    renderPage();
    await open();
    expect(await screen.findByText(/Scheduled for/)).toBeTruthy();
    expect(screen.getByText(/Nothing sends by itself at this time/)).toBeTruthy();
    expect(screen.queryByRole('button', { name: 'Send next batch' })).toBeNull();
    expect(await screen.findByText('No recipients stored yet.')).toBeTruthy();
  });

  it('shows the server message when a step is refused', async () => {
    serve([camp({ status: 'pending_approval', created_by: 2 })]);
    post.mockRejectedValue(Object.assign(new Error('x'), { response: { status: 403, data: { detail_en: 'You cannot approve your own campaign.', detail_ar: 'x' } } }));
    renderPage();
    await open();
    fireEvent.click(await screen.findByRole('button', { name: 'Approve this campaign' }));
    await waitFor(() => expect(toast.error).toHaveBeenCalledWith('You cannot approve your own campaign.'));
  });

  it('renders Arabic text and rtl', async () => {
    await i18n.changeLanguage('ar');
    serve([]);
    const { container } = renderPage();
    expect(await screen.findByText('لا توجد حملات بعد.')).toBeTruthy();
    expect(container.querySelector('[dir]')?.getAttribute('dir')).toBe('rtl');
  });
});
