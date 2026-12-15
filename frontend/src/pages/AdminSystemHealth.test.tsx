import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminSystemHealth from './AdminSystemHealth';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
type Any = any;

const mocks = vi.hoisted(() => ({ health: vi.fn() }));

const fakeT = (key: string, params?: Record<string, unknown>) => {
  let text: Any = en;
  const plural = typeof params?.count === 'number' ? (params.count === 1 ? '_one' : '_other') : '';
  for (const part of `${key}${plural}`.split('.')) text = text?.[part];
  if (typeof text !== 'string') return key;
  return text.replace(/\{\{(\w+)\}\}/g, (_m, name) => String(params?.[name] ?? ''));
};

vi.mock('react-i18next', () => ({ useTranslation: () => ({ t: fakeT, i18n: { language: 'en' } }) }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true }, isLoading: false, isAuthenticated: true }),
}));
vi.mock('@/api/admin', () => ({ adminApi: { systemHealth: mocks.health } }));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminSystemHealth />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => mocks.health.mockReset());

describe('AdminSystemHealth', () => {
  it('has the same keys in en and ar', () => {
    const keys = (o: object) => Object.keys(o).sort();
    expect(keys((ar as Any).adminSystemHealth)).toEqual(keys((en as Any).adminSystemHealth));
    expect(keys((ar as Any).adminSystemHealth.state)).toEqual(keys((en as Any).adminSystemHealth.state));
  });

  it('renders the real API shape', async () => {
    mocks.health.mockResolvedValue({
      data: {
        status: 'degraded',
        timestamp: '2026-12-05T10:00:00Z',
        database: { status: 'connected' },
        cache: { status: 'error', detail: 'cache unavailable' },
        queue: { status: 'ok', queued_jobs: 2, failed_jobs: 1, workers: 3 },
        ai_probe: { status: 'never_run' },
      },
    });
    renderPage();
    expect(await screen.findByText('degraded')).toBeTruthy();
    expect(screen.getByText('connected')).toBeTruthy();
    expect(screen.getByText('error')).toBeTruthy();
    expect(screen.getByText('never run')).toBeTruthy();
    expect(screen.getByText('3')).toBeTruthy();
  });

  it('renders a partial payload without throwing', async () => {
    mocks.health.mockResolvedValue({ data: { status: 'healthy', database: { status: 'connected' } } });
    renderPage();
    expect(await screen.findByText('healthy')).toBeTruthy();
    expect(screen.getAllByText('unknown').length).toBe(3);
  });

  it('renders an empty payload without throwing', async () => {
    mocks.health.mockResolvedValue({ data: {} });
    renderPage();
    expect((await screen.findByText('Overall status')).textContent).toBe('Overall status');
    expect(screen.getAllByText('unknown').length).toBe(5);
  });

  it('has the same modelGaps keys in en and ar', () => {
    const keys = (o: object) => Object.keys(o).sort();
    expect(keys((ar as Any).adminSystemHealth.modelGaps)).toEqual(keys((en as Any).adminSystemHealth.modelGaps));
  });

  it('shows the model gaps card with gaps', async () => {
    mocks.health.mockResolvedValue({
      data: { status: 'healthy', model_gaps: { status: 'gaps', gaps: { chat: ['old.model-v1:0', 'other.model'] } } },
    });
    renderPage();
    const card = await screen.findByTestId('model-gaps-card');
    expect(card.textContent).toContain('chat');
    expect(card.textContent).toContain('old.model-v1:0, other.model');
    expect(card.textContent).not.toContain('Not checked');
  });

  it('shows the model gaps card with no gaps', async () => {
    mocks.health.mockResolvedValue({ data: { model_gaps: { status: 'ok', gaps: {} } } });
    renderPage();
    const card = await screen.findByTestId('model-gaps-card');
    expect(card.textContent).toContain('Every model in the routing chains is available.');
  });

  it('shows not checked when the status says so or the field is missing', async () => {
    mocks.health.mockResolvedValue({ data: { model_gaps: { status: 'not_checked', gaps: {} } } });
    const first = renderPage();
    expect((await screen.findByTestId('model-gaps-card')).textContent).toContain('Not checked');
    first.unmount();
    mocks.health.mockResolvedValue({ data: { status: 'healthy' } });
    renderPage();
    expect((await screen.findByTestId('model-gaps-card')).textContent).toContain('Not checked');
  });

  it('has the same host keys in en and ar', () => {
    const keys = (o: object) => Object.keys(o).sort();
    expect(keys((ar as Any).adminSystemHealth.host)).toEqual(keys((en as Any).adminSystemHealth.host));
  });

  it('shows each server check', async () => {
    mocks.health.mockResolvedValue({
      data: {
        status: 'healthy',
        host: {
          status: 'enabled',
          cpu: { status: 'ok', load_1m: 0.4, cores: 4 },
          disk: { status: 'degraded', used_percent: 85, free_gb: 12 },
          slow_queries: { status: 'ok', count: 0, running_over_seconds: 5 },
          tls: { status: 'not_checked' },
          cron: { status: 'ok', minutes_since_last_run: 12 },
          backup_age: { status: 'error', days_since_ok: 9 },
        },
      },
    });
    renderPage();
    const card = await screen.findByTestId('host-health-card');
    expect(card.textContent).toContain('0.4 on 4 cores');
    expect(card.textContent).toContain('85% used, 12 GB free');
    expect(card.textContent).toContain('last run 12 min ago');
    expect(card.textContent).toContain('last good backup 9 days ago');
    expect(screen.getByTestId('host-tls').textContent).toContain('not checked');
  });

  it('shows the switched-off text when the kill switch is on', async () => {
    mocks.health.mockResolvedValue({ data: { host: { status: 'disabled' } } });
    renderPage();
    expect((await screen.findByTestId('host-health-card')).textContent).toContain('switched off');
  });

  it('has Arabic plural forms and the same synthetic keys', () => {
    const enS = (en as Any).adminSystemHealth.synthetic;
    const arS = (ar as Any).adminSystemHealth.synthetic;
    for (const k of Object.keys(enS)) expect(arS[k]).toBeTruthy();
    for (const f of ['zero', 'one', 'two', 'few', 'many', 'other']) expect(arS[`failing_${f}`]).toBeTruthy();
    expect((ar as Any).adminSystemHealth.workersZero).toBeTruthy();
  });

  it('shows the failing checks with what to do', async () => {
    mocks.health.mockResolvedValue({
      data: { synthetic: { last_run_at: new Date().toISOString(), failing: ['course_detail', 'legal_pages'] } },
    });
    renderPage();
    const box = await screen.findByTestId('synthetic-failing');
    expect(box.textContent).toContain('2 checks failed in the last run:');
    expect(box.textContent).toContain('course_detail');
    expect(box.textContent).toContain('legal_pages');
    expect(box.textContent).toContain('What to do');
    expect(screen.queryByTestId('synthetic-stale')).toBeNull();
  });

  it('uses the singular for one failing check', async () => {
    mocks.health.mockResolvedValue({ data: { synthetic: { last_run_at: new Date().toISOString(), failing: ['health'] } } });
    renderPage();
    expect((await screen.findByTestId('synthetic-failing')).textContent).toContain('1 check failed in the last run:');
  });

  it('shows all passed when nothing fails', async () => {
    mocks.health.mockResolvedValue({ data: { synthetic: { last_run_at: new Date().toISOString(), failing: [] } } });
    renderPage();
    expect((await screen.findByTestId('synthetic-card')).textContent).toContain('All checks passed in the last run.');
  });

  it('shows the empty state when no run exists, or the field is missing', async () => {
    mocks.health.mockResolvedValue({ data: { synthetic: { last_run_at: null, failing: [] } } });
    const first = renderPage();
    expect((await screen.findByTestId('synthetic-card')).textContent).toContain('No check has run yet.');
    first.unmount();
    mocks.health.mockResolvedValue({ data: { status: 'healthy' } });
    renderPage();
    expect((await screen.findByTestId('synthetic-card')).textContent).toContain('No check has run yet.');
  });

  it('warns when the last run is old', async () => {
    mocks.health.mockResolvedValue({
      data: { synthetic: { last_run_at: new Date(Date.now() - 2 * 3600 * 1000).toISOString(), failing: [] } },
    });
    renderPage();
    expect((await screen.findByTestId('synthetic-stale')).textContent).toContain('more than 30 minutes ago');
  });

  it('says the status is unavailable when the server reports a detail', async () => {
    mocks.health.mockResolvedValue({
      data: { synthetic: { last_run_at: null, failing: [], detail: 'synthetic status unavailable' } },
    });
    renderPage();
    expect((await screen.findByTestId('synthetic-card')).textContent).toContain('could not be read');
  });

  it('warns in plain words when the worker count is 0, and not otherwise', async () => {
    mocks.health.mockResolvedValue({ data: { queue: { status: 'ok', queued_jobs: 4, failed_jobs: 0, workers: 0 } } });
    const first = renderPage();
    expect((await screen.findByTestId('workers-zero')).textContent).toContain('No workers are running');
    first.unmount();
    mocks.health.mockResolvedValue({ data: { queue: { status: 'ok', queued_jobs: 4, failed_jobs: 0, workers: 2 } } });
    renderPage();
    await screen.findByTestId('synthetic-card');
    expect(screen.queryByTestId('workers-zero')).toBeNull();
  });

  it('shows the failure text when there is no body', async () => {
    mocks.health.mockResolvedValue({ data: null });
    renderPage();
    expect(await screen.findByText('Failed to load system health data')).toBeTruthy();
  });
});
