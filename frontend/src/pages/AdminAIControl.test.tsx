import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminAIControl from './AdminAIControl';
import { aiControlApi } from '@/api';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;
let mockLang = 'en';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: mockLang },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

// The Budgets & Limits tab pulls in the shared HTTP client; it is not used in these tests.
vi.mock('@/api/client', () => ({ default: { get: vi.fn(), post: vi.fn(), patch: vi.fn(), delete: vi.fn() } }));

vi.mock('@/api', () => ({
  staffMfaApi: {
    status: vi.fn().mockResolvedValue({
      data: { enrolled: true, verified_recently: true, window_minutes: 10, recovery_codes_left: 10, required: true },
    }),
  },
  aiControlApi: {
    credentials: vi.fn(),
    createCredential: vi.fn(),
    rotateCredential: vi.fn(),
    testCredential: vi.fn(),
    saveRoute: vi.fn(),
    routes: vi.fn(),
    resetRoute: vi.fn(),
    switches: vi.fn(),
    setSwitch: vi.fn(),
    budgets: vi.fn(),
    saveBudget: vi.fn(),
  },
}));

const budgetRow = {
  id: 1, scope: 'global', period: 'daily', max_calls: null, max_tokens: 1000, max_usd: '5.00', alert_pct: 80,
  enabled: true, used: { calls: 3, tokens: 850, usd: 0.5 }, pct: { tokens: 85 }, state: 'alert',
};
const budgetData = {
  results: [budgetRow],
  alerts: [{ scope: 'global', period: 'daily', state: 'alert' }],
  scopes: ['global', 'learning_coach'],
};

const routeRows = [
  { task: 'course_generation', source: 'default', provider: 'bedrock', model_id: 'nova-pro', fallback: ['llama'], enabled: true, default_chain: ['nova-pro', 'llama'] },
  { task: 'learning_coach', source: 'override', provider: 'bedrock', model_id: 'route-1', fallback: [], enabled: true, default_chain: ['nova-lite'] },
];
const switchState = { enabled: true, disabled_tasks: ['evaluation'], tasks: ['course_generation', 'evaluation'] };

const cred = {
  id: 7,
  provider: 'openai',
  label: 'main',
  region: '',
  fingerprint: 'ab12cd34',
  version: 1,
  is_active: true,
  last_tested_at: null,
  last_test_ok: null,
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/ai-control']}>
        <Routes>
          <Route path="/admin/ai-control" element={<AdminAIControl />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

describe('AdminAIControl', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: true };
    mockLang = 'en';
    Object.values(aiControlApi).forEach((f) => vi.mocked(f).mockReset());
  });

  it('has the same keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminAIControl).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminAIControl).sort();
    expect(a).toEqual(e);
  });

  it('renders the credential list with the fingerprint only', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    const card = await screen.findByTestId('cred-7');
    expect(card.textContent).toContain('openai');
    expect(card.textContent).toContain('main');
    expect(card.textContent).toContain('ab12cd34');
  });

  it('shows the empty state', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    expect(await screen.findByTestId('aic-empty')).toBeDefined();
  });

  it('shows an error when the list call fails', async () => {
    vi.mocked(aiControlApi.credentials).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByText('adminAIControl.loadFailed')).toBeDefined();
  });

  it('renders no secret input or secret value until a form is opened', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({
      data: { results: [{ ...cred, secret: 'sk-LEAK-123', encrypted_secret: 'gAAAA-LEAK' }] },
    } as never);
    const { container } = renderPage();
    await screen.findByTestId('cred-7');
    expect(container.querySelector('input[type="password"]')).toBeNull();
    expect(container.innerHTML).not.toContain('LEAK');
  });

  it('shows the API error text when a test is refused', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    vi.mocked(aiControlApi.testCredential).mockRejectedValue({
      response: { status: 403, data: { detail: 'Recent MFA check required.' } },
    });
    renderPage();
    await screen.findByTestId('cred-7');
    fireEvent.change(screen.getByLabelText('adminAIControl.reasonLabel'), { target: { value: 'check' } });
    fireEvent.click(screen.getByText('adminAIControl.test'));
    const alert = await screen.findByRole('alert');
    expect(alert.textContent).toContain('Recent MFA check required.');
    expect(aiControlApi.testCredential).toHaveBeenCalledWith(7, 'check');
  });

  it('needs a reason before it calls a write', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    await screen.findByTestId('cred-7');
    fireEvent.click(screen.getByText('adminAIControl.test'));
    expect(screen.getByText('adminAIControl.reasonRequired')).toBeDefined();
    expect(aiControlApi.testCredential).not.toHaveBeenCalled();
  });

  it('lists the real routes and resets an override with a reason', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.routes).mockResolvedValue({ data: { results: routeRows } } as never);
    vi.mocked(aiControlApi.resetRoute).mockResolvedValue({ data: { task: 'learning_coach', reset: true } } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.routes' }));
    const def = await screen.findByTestId('route-course_generation');
    expect(def.textContent).toContain('nova-pro');
    expect(def.textContent).toContain('adminAIControl.routeSourceDefault');
    expect(def.textContent).not.toContain('adminAIControl.routeReset');
    const over = screen.getByTestId('route-learning_coach');
    expect(over.textContent).toContain('route-1');
    fireEvent.click(screen.getByText('adminAIControl.routeReset'));
    expect(screen.getByText('adminAIControl.routeResetNeedsReason')).toBeDefined();
    expect(aiControlApi.resetRoute).not.toHaveBeenCalled();
    fireEvent.change(screen.getAllByLabelText('adminAIControl.reasonLabel')[0], { target: { value: 'back' } });
    fireEvent.click(screen.getByText('adminAIControl.routeReset'));
    await waitFor(() => expect(aiControlApi.resetRoute).toHaveBeenCalledWith('learning_coach', 'back'));
    expect(await screen.findByText('adminAIControl.routeResetDone')).toBeDefined();
  });

  it('shows the switches, needs a reason, and flips one', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.switches).mockResolvedValue({ data: switchState } as never);
    vi.mocked(aiControlApi.setSwitch).mockResolvedValue({
      data: { ...switchState, enabled: false },
    } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.switches' }));
    const global = await screen.findByTestId('switch-global');
    expect(global.textContent).toContain('adminAIControl.switchOn');
    expect(screen.getByTestId('switch-evaluation').textContent).toContain('adminAIControl.switchOff');
    expect(screen.getByTestId('switch-course_generation').textContent).toContain('adminAIControl.switchOn');

    fireEvent.click(screen.getByText('adminAIControl.switchTurnOff', { selector: '[data-testid="switch-global"] button' }));
    expect(screen.getByText('adminAIControl.reasonRequired')).toBeDefined();
    expect(aiControlApi.setSwitch).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText('adminAIControl.switchReasonLabel'), { target: { value: 'maintenance' } });
    fireEvent.click(screen.getByText('adminAIControl.switchTurnOff', { selector: '[data-testid="switch-global"] button' }));
    await waitFor(() =>
      expect(aiControlApi.setSwitch).toHaveBeenCalledWith({ scope: 'global', enabled: false, reason: 'maintenance' }),
    );
    expect(await screen.findByText('adminAIControl.switchSaved')).toBeDefined();
  });

  it('shows the API error when a switch change is refused', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.switches).mockResolvedValue({ data: switchState } as never);
    vi.mocked(aiControlApi.setSwitch).mockRejectedValue({
      response: { status: 403, data: { detail: 'Recent MFA check required.' } },
    });
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.switches' }));
    await screen.findByTestId('switch-global');
    fireEvent.change(screen.getByLabelText('adminAIControl.switchReasonLabel'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminAIControl.switchTurnOn', { selector: '[data-testid="switch-evaluation"] button' }));
    expect((await screen.findByRole('alert')).textContent).toContain('Recent MFA check required.');
  });

  it('shows spend against the budget with the alert, and says no budget means no limit', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.budgets).mockResolvedValue({ data: budgetData } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.budgets' }));
    const card = await screen.findByTestId('budget-global-daily');
    expect(card.textContent).toContain('adminAIControl.budgetTokens: 850 / 1000');
    expect(card.textContent).toContain('adminAIControl.budgetUsd: 0.5 / 5.00');
    expect(card.textContent).toContain('adminAIControl.budgetCalls: 3 / adminAIControl.budgetNoLimit');
    expect(card.textContent).toContain('adminAIControl.budgetStateAlert');
    expect(screen.getByTestId('budget-alerts').textContent).toContain('adminAIControl.budgetAlertText');
    expect(screen.getByText('adminAIControl.budgetsNote')).toBeDefined();
  });

  it('shows the empty budgets state as unlimited', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.budgets).mockResolvedValue({
      data: { results: [], alerts: [], scopes: ['global'] },
    } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.budgets' }));
    expect((await screen.findByTestId('budgets-empty')).textContent).toBe('adminAIControl.budgetsEmpty');
    expect(screen.queryByTestId('budget-alerts')).toBeNull();
  });

  it('edits a budget: checks input, needs a reason, then sends it', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.budgets).mockResolvedValue({ data: budgetData } as never);
    vi.mocked(aiControlApi.saveBudget).mockResolvedValue({ data: budgetRow } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.budgets' }));
    await screen.findByTestId('budget-global-daily');
    fireEvent.click(screen.getByText('adminAIControl.budgetEdit'));
    expect((screen.getByLabelText('adminAIControl.budgetMaxTokens') as HTMLInputElement).value).toBe('1000');

    fireEvent.change(screen.getByLabelText('adminAIControl.budgetMaxTokens'), { target: { value: '12.5' } });
    fireEvent.click(screen.getByText('adminAIControl.budgetSave'));
    expect(screen.getByText('adminAIControl.budgetInvalid')).toBeDefined();

    fireEvent.change(screen.getByLabelText('adminAIControl.budgetMaxTokens'), { target: { value: '2000' } });
    fireEvent.click(screen.getByText('adminAIControl.budgetSave'));
    expect(screen.getByText('adminAIControl.reasonRequired')).toBeDefined();
    expect(aiControlApi.saveBudget).not.toHaveBeenCalled();

    fireEvent.change(screen.getByLabelText('adminAIControl.budgetReason'), { target: { value: 'raise' } });
    fireEvent.click(screen.getByText('adminAIControl.budgetSave'));
    await waitFor(() =>
      expect(aiControlApi.saveBudget).toHaveBeenCalledWith({
        scope: 'global', period: 'daily', max_calls: null, max_tokens: 2000, max_usd: '5.00', alert_pct: 80,
        enabled: true, reason: 'raise',
      }),
    );
    expect(await screen.findByText('adminAIControl.budgetSaved')).toBeDefined();
  });

  it('shows the API error when a budget save is refused', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.budgets).mockResolvedValue({ data: budgetData } as never);
    vi.mocked(aiControlApi.saveBudget).mockRejectedValue({
      response: { status: 403, data: { detail: 'Recent MFA check required.' } },
    });
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.budgets' }));
    await screen.findByTestId('budget-global-daily');
    fireEvent.change(screen.getByLabelText('adminAIControl.budgetReason'), { target: { value: 'x' } });
    fireEvent.click(screen.getByText('adminAIControl.budgetSave'));
    expect(await screen.findByText('Recent MFA check required.')).toBeDefined();
  });

  it('saves a route from the routes tab and shows the warning', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.routes).mockResolvedValue({ data: { results: [] } } as never);
    vi.mocked(aiControlApi.saveRoute).mockResolvedValue({
      data: { id: 1, task: 'course_generation', provider: 'bedrock', model_id: 'm1', fallback: [], enabled: true, warning: 'not checked' },
    } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.routes' }));
    fireEvent.change(screen.getByLabelText('adminAIControl.modelId'), { target: { value: ' m1 ' } });
    fireEvent.change(screen.getAllByLabelText('adminAIControl.reasonLabel')[0], { target: { value: 'why' } });
    fireEvent.click(screen.getByText('adminAIControl.routeSave'));
    await waitFor(() =>
      expect(aiControlApi.saveRoute).toHaveBeenCalledWith({
        task: 'course_generation', provider: 'bedrock', model_id: 'm1', fallback: [], enabled: true, reason: 'why',
      }),
    );
    expect(await screen.findByText('not checked')).toBeDefined();
  });

  it('links to the launch state on the feature switches page', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    const link = screen.getByTestId('aic-launch-link');
    expect(link.getAttribute('href')).toBe('/admin/feature-flags');
  });

  it('shows the static status note', async () => {
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [] } } as never);
    renderPage();
    fireEvent.click(screen.getByRole('tab', { name: 'adminAIControl.tabs.status' }));
    expect(screen.getByText('adminAIControl.statusNote')).toBeDefined();
  });

  it('renders right to left in Arabic', async () => {
    mockLang = 'ar';
    vi.mocked(aiControlApi.credentials).mockResolvedValue({ data: { results: [cred] } } as never);
    renderPage();
    await screen.findByTestId('cred-7');
    expect(screen.getByTestId('aic-root').getAttribute('dir')).toBe('rtl');
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(aiControlApi.credentials).not.toHaveBeenCalled();
  });
});
