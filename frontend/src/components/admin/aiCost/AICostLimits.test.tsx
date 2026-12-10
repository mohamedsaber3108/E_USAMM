import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent, within } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import client from '@/api/client';
import AdminAIControl from '@/pages/AdminAIControl';
import LimitsTab from './LimitsTab';
import UserAILimitPanel from './UserAILimitPanel';
import BulkOverrideBar from './BulkOverrideBar';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;
let mfaFresh = true;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/api', () => ({
  staffMfaApi: {
    status: vi.fn(async () => ({
      data: { enrolled: true, verified_recently: mfaFresh, window_minutes: 10, recovery_codes_left: 10, required: true },
    })),
    verify: vi.fn(),
  },
  aiControlApi: { credentials: vi.fn(async () => ({ data: { results: [] } })) },
}));
vi.mock('@/api/client', () => ({
  default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() },
}));

const floor = {
  source: 'env', read_only: true, AI_DAILY_CALL_MAX: 1500, AI_USER_DAILY_CALL_MAX: 50,
  today: {
    day: '2026-12-10',
    daily: { env: 'AI_DAILY_CALL_MAX', cap: 1500, used_today: 300, pct: 20 },
    user: { env: 'AI_USER_DAILY_CALL_MAX', cap: 50, highest_used_today: 10, highest_user_id: 3, pct: 20 },
    alert_pct: 80,
  },
};
const limitRow = {
  id: 5, level: 'feature', target: 'tutor', feature_group: '', metric: 'cost_usd', amount: '20', period: 'month',
  period_start: null, period_end: null, thresholds: [50, 80], action_at_100: 'hard_stop', active_from: null,
  active_to: null, override_type: '', enabled: true, updated_at: '2026-12-10T00:00:00Z',
};
const group = { id: 1, key: 'tutor', name_en: 'Tutor', name_ar: 'المعلم', patterns: ['tutor*'], enabled: true, sort_order: 1 };
const limitsOk = { results: [limitRow], needs_global_cap: false, system_floor: floor, paused: false, show_egp: true, groups: [group] };
const money = { usd: 1.5, egp: '75.00', tokens: 100, calls: 4 };
const summary = {
  as_of: 'x', today: money, month: money, egp_available: true, needs_global_cap: false, env_floor: floor.today,
  caps: [{ limit_id: 5, level: 'feature', target: 'tutor', feature_group: '', metric: 'cost_usd', period: 'month', amount: '20',
    action_at_100: 'hard_stop', override_type: '', thresholds: [50], per_user: false, used: 15, pct: 75, state: 'alert', period_key: 'm' }],
};
const breakdown = {
  from: 'a', to: 'b', totals: money,
  breakdown: { feature: { rows: [{ key: 'tutor', label: 'Tutor', usd: 1.5, egp: '75.00', tokens: 1, calls: 1, limit_ids: [5] }], truncated: false } },
};
const projection = {
  low_confidence: false, elapsed_days: 10, days_in_month: 31, month_to_date: money, projected_month_end: money,
  against_global_month_caps: [],
};

let limitsData: unknown = limitsOk;
const get = vi.mocked(client.get);

function wire() {
  get.mockImplementation((async (url: string) => {
    if (url.endsWith('/limits/')) return { data: limitsData };
    if (url.endsWith('/reports/summary/')) return { data: summary };
    if (url.endsWith('/reports/breakdown/')) return { data: breakdown };
    if (url.endsWith('/reports/projection/')) return { data: projection };
    if (url.endsWith('/reports/alerts/')) return { data: { results: [], truncated: false } };
    if (url.endsWith('/reports/breakdown.csv')) return { data: new Blob(['a']) };
    throw new Error(`unexpected ${url}`);
  }) as never);
}

function wrap(ui: React.ReactNode) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/ai-control']}>
        <Routes>
          <Route path="/admin/ai-control" element={ui} />
          <Route path="/" element={<div>home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

beforeEach(() => {
  mockUser = { is_staff: true, is_superuser: true };
  mfaFresh = true;
  limitsData = limitsOk;
  vi.mocked(client.post).mockReset();
  vi.mocked(client.patch).mockReset();
  vi.mocked(client.delete).mockReset();
  get.mockReset();
  wire();
});

describe('AI cost: Budgets & Limits tab', () => {
  it('shows the tab to a Super Admin only', async () => {
    wrap(<AdminAIControl />);
    expect(await screen.findByText('adminAIControl.tabs.limits')).toBeDefined();
  });

  it('hides the tab from other staff', async () => {
    mockUser = { is_staff: true, is_superuser: false };
    wrap(<AdminAIControl />);
    await screen.findByText('adminAIControl.tabs.budgets');
    expect(screen.queryByText('adminAIControl.tabs.limits')).toBeNull();
  });

  it('first visit: a blocking card replaces everything until the cap is saved, and nothing is pre-filled', async () => {
    limitsData = { ...limitsOk, needs_global_cap: true, results: [] };
    wrap(<LimitsTab />);
    const card = await screen.findByTestId('aic-first-cap');
    expect(screen.queryByTestId('aic-features')).toBeNull();
    expect(screen.queryByTestId('aic-limits')).toBeNull();
    expect(screen.queryByTestId('aic-pause-btn')).toBeNull();
    expect((within(card).getByLabelText('aiCost.amount') as HTMLInputElement).value).toBe('');
    expect((within(card).getByLabelText('aiCost.thresholds') as HTMLInputElement).value).toBe('');
    expect((within(card).getByLabelText('aiCost.metric') as HTMLSelectElement).value).toBe('');
    expect((within(card).getByLabelText('aiCost.actionAt100') as HTMLSelectElement).value).toBe('');

    // an empty form is refused before any dialog or call
    fireEvent.click(screen.getByText('aiCost.firstCapSave'));
    expect(screen.queryByTestId('aic-guard')).toBeNull();
    expect(client.post).not.toHaveBeenCalled();
  });

  it('saving asks for the step-up code and a reason, then sends the global cap', async () => {
    limitsData = { ...limitsOk, needs_global_cap: true, results: [] };
    vi.mocked(client.post).mockResolvedValue({ data: {} } as never);
    wrap(<LimitsTab />);
    await screen.findByTestId('aic-first-cap');
    fireEvent.change(screen.getByLabelText('aiCost.metric'), { target: { value: 'cost_usd' } });
    fireEvent.change(screen.getByLabelText('aiCost.amount'), { target: { value: '100' } });
    fireEvent.change(screen.getByLabelText('aiCost.period'), { target: { value: 'month' } });
    fireEvent.change(screen.getByLabelText('aiCost.thresholds'), { target: { value: '50, 80' } });
    fireEvent.change(screen.getByLabelText('aiCost.actionAt100'), { target: { value: 'hard_stop' } });
    fireEvent.click(screen.getByText('aiCost.firstCapSave'));
    await screen.findByTestId('aic-guard');
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    expect(confirm.disabled).toBe(true); // no reason yet
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'launch cap' } });
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    await waitFor(() => expect(client.post).toHaveBeenCalled());
    const [url, body] = vi.mocked(client.post).mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/admin/ai-control/limits/');
    expect(body).toMatchObject({
      level: 'global', target: '', metric: 'cost_usd', amount: '100', period: 'month',
      thresholds: [50, 80], action_at_100: 'hard_stop', reason: 'launch cap',
    });
  });

  it('shows the step-up form and blocks the save when the code is not fresh', async () => {
    mfaFresh = false;
    wrap(<LimitsTab />);
    await screen.findByTestId('aic-limits-tab');
    fireEvent.click(within(screen.getByTestId('aic-limit-5')).getByText('aiCost.disable'));
    await screen.findByTestId('aic-guard');
    expect(await screen.findByTestId('stepup-form')).toBeDefined();
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'because' } });
    expect((screen.getByTestId('aic-guard-confirm') as HTMLButtonElement).disabled).toBe(true);
    expect(client.patch).not.toHaveBeenCalled();
  });

  it('shows the API error text in the dialog', async () => {
    vi.mocked(client.patch).mockRejectedValue({ response: { status: 403, data: { detail: 'Recent MFA check required.' } } });
    wrap(<LimitsTab />);
    await screen.findByTestId('aic-limits-tab');
    fireEvent.click(within(screen.getByTestId('aic-limit-5')).getByText('aiCost.disable'));
    await screen.findByTestId('aic-guard');
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'because' } });
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    expect((await screen.findByTestId('aic-guard-error')).textContent).toBe('Recent MFA check required.');
  });

  it('renders the API rows, the org placeholder, the floor card and the raise text', async () => {
    wrap(<LimitsTab />);
    const row = await screen.findByTestId('aic-limit-5');
    expect(row.textContent).toContain('tutor');
    expect(row.textContent).toContain('20');
    expect(row.textContent).toContain('50, 80%');
    expect(screen.getByTestId('aic-level-org').textContent).toContain('aiCost.comingLater');
    expect(screen.getByTestId('aic-floor-raise').textContent).toBe('aiCost.floorRaise');
    expect(en.aiCost.floorRaise).toBe('Raise it in the server settings (see OWNER_ACTIONS)');
    expect(screen.getByTestId('aic-floor').textContent).toContain('300 / 1500');
    expect(screen.getByTestId('aic-group-tutor')).toBeDefined();
  });

  it('shows a clear banner when AI is paused', async () => {
    limitsData = { ...limitsOk, paused: true };
    wrap(<LimitsTab />);
    expect((await screen.findByTestId('aic-paused-banner')).textContent).toBe('aiCost.pausedBanner');
    expect(screen.getByTestId('aic-pause-btn').textContent).toBe('aiCost.resume');
  });

  it('shows no banner when AI is running', async () => {
    wrap(<LimitsTab />);
    await screen.findByTestId('aic-limits-tab');
    expect(screen.queryByTestId('aic-paused-banner')).toBeNull();
  });

  it('shows live spend with USD and EGP and links each row to its limit', async () => {
    wrap(<LimitsTab />);
    const cap = await screen.findByTestId('aic-cap-5');
    expect(cap.textContent).toContain('75%');
    expect(cap.querySelector('a')?.getAttribute('href')).toBe('#aic-limit-5');
    expect((await screen.findByTestId('aic-today')).textContent).toContain('$1.50 / 75.00 EGP');
    const dim = await screen.findByTestId('aic-dim-feature');
    expect(dim.querySelector('a[href="#aic-limit-5"]')).not.toBeNull();
    expect((await screen.findByTestId('aic-alerts-empty'))).toBeDefined();
  });

  it('the CSV button calls the CSV endpoint with the chosen dimension', async () => {
    wrap(<LimitsTab />);
    fireEvent.click(await screen.findByTestId('aic-csv'));
    await waitFor(() =>
      expect(get).toHaveBeenCalledWith(
        '/admin/ai-control/reports/breakdown.csv',
        expect.objectContaining({ params: { by: 'feature' }, responseType: 'blob' }),
      ),
    );
  });
});

describe('AI cost: user panel', () => {
  it('is not rendered for a non Super Admin', () => {
    mockUser = { is_staff: true, is_superuser: false };
    wrap(<UserAILimitPanel userId={9} isStaff />);
    expect(screen.queryByTestId('aic-user-panel')).toBeNull();
  });

  it('offers unlimited for staff users only', async () => {
    wrap(<UserAILimitPanel userId={9} isStaff={false} />);
    await screen.findByTestId('aic-user-none');
    expect(screen.queryByText('aiCost.overrides.unlimited')).toBeNull();
  });
});

describe('AI cost: bulk bar', () => {
  it('hides Unlimited when the selection has a non-staff user or an unknown one', async () => {
    wrap(<BulkOverrideBar userIds={[1, 2]} staffIds={[1]} onClear={() => {}} />);
    fireEvent.click(screen.getByText('aiCost.bulkSet'));
    await screen.findByTestId('aic-bulk-form');
    expect(screen.queryByText('aiCost.overrides.unlimited')).toBeNull();
    expect(screen.getByText('aiCost.overrides.block')).toBeDefined();
  });

  it('shows Unlimited when every selected user is staff', async () => {
    wrap(<BulkOverrideBar userIds={[1, 2]} staffIds={[1, 2, 3]} onClear={() => {}} />);
    fireEvent.click(screen.getByText('aiCost.bulkSet'));
    await screen.findByTestId('aic-bulk-form');
    expect(screen.getByText('aiCost.overrides.unlimited')).toBeDefined();
  });

  it('sends a custom period with its dates', async () => {
    vi.mocked(client.post).mockResolvedValue({ data: {} } as never);
    wrap(<BulkOverrideBar userIds={[1, 2]} staffIds={[]} onClear={() => {}} />);
    fireEvent.click(screen.getByText('aiCost.bulkSet'));
    await screen.findByTestId('aic-bulk-form');
    fireEvent.change(screen.getByLabelText('aiCost.overrideType'), { target: { value: 'raise' } });
    fireEvent.change(screen.getByLabelText('aiCost.metric'), { target: { value: 'messages' } });
    fireEvent.change(screen.getByLabelText('aiCost.amount'), { target: { value: '9' } });
    fireEvent.change(screen.getByLabelText('aiCost.period'), { target: { value: 'custom' } });
    fireEvent.change(screen.getByLabelText('aiCost.periodStart'), { target: { value: '2026-12-01T00:00' } });
    fireEvent.change(screen.getByLabelText('aiCost.periodEnd'), { target: { value: '2026-12-31T00:00' } });
    fireEvent.change(screen.getByLabelText('aiCost.actionAt100'), { target: { value: 'hard_stop' } });
    fireEvent.click(screen.getByText('aiCost.setOverride'));
    await screen.findByTestId('aic-guard');
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'event' } });
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    await waitFor(() => expect(client.post).toHaveBeenCalled());
    const [url, body] = vi.mocked(client.post).mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/admin/ai-control/limits/user-overrides/');
    expect(body).toMatchObject({ user_ids: [1, 2], period: 'custom', reason: 'event' });
    expect(typeof body.period_start).toBe('string');
    expect(typeof body.period_end).toBe('string');
  });
});

describe('AI cost: edit an existing user override', () => {
  it('starts from the saved values and saves through the guarded dialog', async () => {
    const userRow = { ...limitRow, id: 8, level: 'user', target: '9', override_type: 'raise', amount: '5', period: 'month', thresholds: [80] };
    limitsData = { ...limitsOk, results: [userRow] };
    vi.mocked(client.post).mockResolvedValue({ data: {} } as never);
    wrap(<UserAILimitPanel userId={9} isStaff={false} />);
    fireEvent.click(await screen.findByText('aiCost.editOverride'));
    const amount = screen.getByLabelText('aiCost.amount') as HTMLInputElement;
    expect(amount.value).toBe('5');
    fireEvent.change(amount, { target: { value: '7' } });
    fireEvent.click(screen.getByText('aiCost.setOverride'));
    await screen.findByTestId('aic-guard');
    expect(client.post).not.toHaveBeenCalled(); // nothing is sent before the reason
    fireEvent.change(screen.getByLabelText('aiCost.reasonLabel'), { target: { value: 'more room' } });
    const confirm = screen.getByTestId('aic-guard-confirm') as HTMLButtonElement;
    await waitFor(() => expect(confirm.disabled).toBe(false));
    fireEvent.click(confirm);
    await waitFor(() => expect(client.post).toHaveBeenCalled());
    const [url, body] = vi.mocked(client.post).mock.calls[0] as [string, Record<string, unknown>];
    expect(url).toBe('/admin/ai-control/limits/user-overrides/');
    expect(body).toMatchObject({ user_ids: [9], override_type: 'raise', amount: '7', metric: 'cost_usd', period: 'month', thresholds: [80], reason: 'more room' });
  });
});

describe('AI cost: strings', () => {
  it('has a translated label for the other group', () => {
    expect(en.aiCost.otherGroup).toBeTruthy();
    expect((ar as { aiCost: { otherGroup: string } }).aiCost.otherGroup).toBeTruthy();
  });

  it('en and ar have the same aiCost keys', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).aiCost).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).aiCost).sort();
    expect(a).toEqual(e);
    expect(e.length).toBeGreaterThan(80);
  });
});
