import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminUserInsights from './AdminUserInsights';
import { eventLabel, insightError, iso } from './adminUserInsightsText';
import { adminApi } from '@/api/admin';

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, o?: Record<string, unknown>) => (o && Object.keys(o).length ? `${key}|${JSON.stringify(o)}` : key),
    i18n: { language: 'en' },
  }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    users: {
      access: vi.fn(), timeline: vi.fn(), notes: vi.fn(), grants: vi.fn(),
      addNote: vi.fn(), addGrant: vi.fn(), revokeGrant: vi.fn(),
    },
  },
}));

const api = adminApi.users as unknown as Record<string, ReturnType<typeof vi.fn>>;
const tt = (key: string) => key;

function renderIt(canGrant = false) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AdminUserInsights userId={7} canGrant={canGrant} />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  api.access.mockResolvedValue({ data: {
    user_id: 7, is_active: false, is_staff: false, is_superuser: false, groups: ['Mentors'],
    reasons: [{ code: 'suspended' }, { code: 'group', name: 'Mentors' }],
    modules: [{ key: 'ai_coach', on_for_everyone: true, granted_until: null }], grants_enforced: false,
  } });
  api.timeline.mockResolvedValue({ data: { user_id: 7, limit: 100, events: [
    { at: '2026-12-01T10:00:00Z', kind: 'admin_note_added', by: 'staff@t.com' },
    { at: '2026-11-01T10:00:00Z', kind: 'joined' },
  ] } });
  api.notes.mockResolvedValue({ data: { results: [] } });
  api.grants.mockResolvedValue({ data: { results: [] } });
});

describe('AdminUserInsights (EDU-ADM-22 part 2)', () => {
  it('every key it uses exists in English and Arabic', () => {
    const e = (en as Record<string, unknown>).adminUserInsights as Record<string, unknown>;
    const a = (ar as Record<string, unknown>).adminUserInsights as Record<string, unknown>;
    const flat = (o: Record<string, unknown>, p = ''): string[] =>
      Object.entries(o).flatMap(([k, v]) => (v && typeof v === 'object' ? flat(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`]));
    expect(flat(a).sort()).toEqual(flat(e).sort());
    for (const code of ['suspended', 'superuser', 'staff', 'group', 'grant', 'none']) expect(flat(e)).toContain(`reason.${code}`);
    for (const code of ['invalid_text', 'invalid_key', 'invalid_reason', 'invalid_days', 'self_grant', 'grant_exists', 'forbidden'])
      expect(flat(e)).toContain(`error.${code}`);
  });

  it('shows why access with a translated reason per code', async () => {
    renderIt();
    const list = await screen.findByTestId('access-reasons');
    expect(list.textContent).toContain('adminUserInsights.reason.suspended');
    expect(list.textContent).toContain('adminUserInsights.reason.group');
    expect(list.textContent).toContain('Mentors');
    expect(screen.getByText('adminUserInsights.notEnforced')).toBeTruthy();
  });

  it('maps timeline kinds, unknown admin actions included', () => {
    const t = tt as never;
    expect(eventLabel({ at: '', kind: 'joined' }, t)).toBe('adminUserInsights.event.joined');
    expect(eventLabel({ at: '', kind: 'admin_bulk_action' }, t)).toBe('adminUserInsights.event.admin_other');
  });

  it('maps API error codes and 403 to messages', () => {
    const t = tt as never;
    expect(insightError({ response: { status: 409, data: { code: 'grant_exists' } } }, t)).toBe('adminUserInsights.error.grant_exists');
    expect(insightError({ response: { status: 403, data: {} } }, t)).toBe('adminUserInsights.error.forbidden');
    expect(insightError(new Error('x'), t)).toBe('adminUserInsights.error.generic');
  });

  it('staff without superuser see no grant form', async () => {
    renderIt(false);
    fireEvent.mouseDown(screen.getByRole('tab', { name: 'adminUserInsights.tabs.grants' }));
    expect(await screen.findByText('adminUserInsights.superuserOnly')).toBeTruthy();
    expect(screen.queryByTestId('grant-form')).toBeNull();
  });

  it('adds a trimmed note', async () => {
    api.addNote.mockResolvedValue({ data: { id: 1 } });
    renderIt();
    fireEvent.mouseDown(screen.getByRole('tab', { name: 'adminUserInsights.tabs.notes' }));
    const box = await screen.findByPlaceholderText('adminUserInsights.notePlaceholder');
    fireEvent.change(box, { target: { value: '  called about invoice  ' } });
    fireEvent.click(screen.getByRole('button', { name: 'adminUserInsights.noteAdd' }));
    await waitFor(() => expect(api.addNote).toHaveBeenCalledWith(7, 'called about invoice'));
  });

  it('a superuser sends a grant with module, days and reason, and can end an active one', async () => {
    api.grants.mockResolvedValue({ data: { results: [{ id: 3, key: 'ai_coach', reason: 'pilot', expires_at: '2026-12-09T00:00:00Z',
      created_at: '2026-12-02T00:00:00Z', granted_by: 'root@t.com', revoked_at: null, active: true }] } });
    api.addGrant.mockResolvedValue({ data: {} });
    api.revokeGrant.mockResolvedValue({ data: {} });
    renderIt(true);
    fireEvent.mouseDown(screen.getByRole('tab', { name: 'adminUserInsights.tabs.grants' }));
    const form = await screen.findByTestId('grant-form');
    await screen.findByRole('option', { name: 'adminUserInsights.modules.ai_coach|{"defaultValue":"ai_coach"}' });
    fireEvent.change(form.querySelector('select')!, { target: { value: 'ai_coach' } });
    const inputs = form.querySelectorAll('input');
    fireEvent.change(inputs[0], { target: { value: '14' } });
    fireEvent.change(inputs[1], { target: { value: ' pilot class ' } });
    fireEvent.click(screen.getByRole('button', { name: 'adminUserInsights.grantAdd' }));
    await waitFor(() => expect(api.addGrant).toHaveBeenCalledWith(7, { key: 'ai_coach', days: 14, reason: 'pilot class' }));
    const confirm = vi.spyOn(window, 'confirm').mockReturnValueOnce(false).mockReturnValueOnce(true);
    const end = await screen.findByRole('button', { name: /adminUserInsights\.revokeLabel/ });
    fireEvent.click(end);
    expect(api.revokeGrant).not.toHaveBeenCalled();
    fireEvent.click(end);
    await waitFor(() => expect(api.revokeGrant).toHaveBeenCalledWith(7, 3));
    expect(confirm).toHaveBeenCalledTimes(2);
  });

  it('isolates data values so English inside Arabic keeps its order, and maps order status', () => {
    const t = ((k: string, o?: Record<string, unknown>) => (o ? `${k}|${JSON.stringify(o)}` : k)) as never;
    expect(iso('a@b.c')).toBe('\u2068a@b.c\u2069');
    expect(iso('')).toBe('');
    const label = eventLabel({ at: '', kind: 'order', status: 'paid' }, t);
    expect(label).toContain('adminUserInsights.orderStatus.paid');
    expect(label).not.toContain('"status":"paid"');
    expect(eventLabel({ at: '', kind: 'enrolled', course: 'Python' }, t)).toContain('\u2068Python\u2069');
  });

  it('renders note text as text, never as HTML', async () => {
    api.notes.mockResolvedValue({ data: { results: [
      { id: 1, text: '<img src=x onerror="alert(1)">', author: 's@t.com', created_at: '2026-12-02T00:00:00Z' },
    ] } });
    renderIt();
    fireEvent.mouseDown(screen.getByRole('tab', { name: 'adminUserInsights.tabs.notes' }));
    const list = await screen.findByTestId('notes');
    await waitFor(() => expect(list.textContent).toContain('<img src=x onerror="alert(1)">'));
    expect(list.querySelector('img')).toBeNull();
    expect(list.getAttribute('tabindex')).toBe('0');
  });

  it('the grant button waits for a module, and an access error shows in the form', async () => {
    api.access.mockRejectedValue({ response: { status: 500 } });
    renderIt(true);
    fireEvent.mouseDown(screen.getByRole('tab', { name: 'adminUserInsights.tabs.grants' }));
    const button = await screen.findByRole('button', { name: 'adminUserInsights.grantAdd' });
    expect((button as HTMLButtonElement).disabled).toBe(true);
    const form = screen.getByTestId('grant-form');
    await waitFor(() => expect(form.textContent).toContain('adminUserInsights.loadFailed'));
  });
});
