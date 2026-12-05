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

const fakeT = (key: string) => {
  let text: Any = en;
  for (const part of key.split('.')) text = text?.[part];
  return typeof text === 'string' ? text : key;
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

  it('shows the failure text when there is no body', async () => {
    mocks.health.mockResolvedValue({ data: null });
    renderPage();
    expect(await screen.findByText('Failed to load system health data')).toBeTruthy();
  });
});
