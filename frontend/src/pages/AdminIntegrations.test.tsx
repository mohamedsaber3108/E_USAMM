import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminIntegrations from './AdminIntegrations';
import { adminApi } from '@/api/admin';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/SEO', () => ({ default: () => null }));

vi.mock('@/api/admin', () => ({
  adminApi: { integrations: vi.fn() },
}));

const payload = {
  data: {
    integrations: [
      {
        key: 'stripe',
        group: 'payments',
        state: 'partial',
        vars: [
          { name: 'STRIPE_SECRET_KEY', set: true },
          { name: 'STRIPE_WEBHOOK_SECRET', set: false },
        ],
      },
      { key: 'google_oauth', group: 'sign_in', state: 'set', vars: [{ name: 'GOOGLE_OAUTH_CLIENT_ID', set: true }] },
      { key: 'career_api', group: 'api', state: 'not_set', vars: [{ name: 'CAREER_API_KEY', set: false }] },
    ],
  },
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter initialEntries={['/admin/integrations']}>
        <Routes>
          <Route path="/admin/integrations" element={<AdminIntegrations />} />
          <Route path="/" element={<div data-testid="home">Home</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

const keysDeep = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysDeep(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

describe('AdminIntegrations', () => {
  beforeEach(() => {
    mockUser = { is_staff: true, is_superuser: false };
    vi.mocked(adminApi.integrations).mockReset();
  });

  it('has the same keys in en and ar', () => {
    const e = keysDeep((en as Record<string, Record<string, unknown>>).adminIntegrations).sort();
    const a = keysDeep((ar as Record<string, Record<string, unknown>>).adminIntegrations).sort();
    expect(a).toEqual(e);
  });

  it('shows cards by group with state, setting names and the no-values notice', async () => {
    vi.mocked(adminApi.integrations).mockResolvedValue(payload as never);
    renderPage();
    expect(await screen.findByTestId('integration-stripe')).toBeDefined();
    expect(screen.getByTestId('integration-google_oauth')).toBeDefined();
    expect(screen.getByTestId('integration-career_api')).toBeDefined();
    expect(screen.getByText('adminIntegrations.groups.payments')).toBeDefined();
    expect(screen.getByText('adminIntegrations.state.partial')).toBeDefined();
    expect(screen.getByText('STRIPE_WEBHOOK_SECRET')).toBeDefined();
    expect(screen.getAllByText('adminIntegrations.missing').length).toBe(2);
    expect(screen.getByRole('note').textContent).toContain('adminIntegrations.notice');
  });

  it('hides the rotation section when the server sends none (switch off)', async () => {
    vi.mocked(adminApi.integrations).mockResolvedValue(payload as never);
    renderPage();
    await screen.findByTestId('integration-stripe');
    expect(screen.queryByTestId('rotation-section')).toBeNull();
  });

  it('shows rotation status with dates and states, never a value', async () => {
    vi.mocked(adminApi.integrations).mockResolvedValue({
      data: {
        ...payload.data,
        rotation: {
          stale_after_days: 180,
          master_key: { set: true, key_count: 2 },
          mailboxes: [
            { id: 1, name: 'Ops mailbox', provider: 'smtp', has_secret: true, rotated_at: '2026-01-01T00:00:00Z', age_days: 300, state: 'stale' },
            { id: 2, name: 'Empty mailbox', provider: 'smtp', has_secret: false, rotated_at: null, age_days: null, state: 'not_set' },
          ],
          ai_vault: [
            { id: 3, provider: 'openai', label: 'main', version: 2, is_active: true, has_secret: true, rotated_at: '2026-12-01T00:00:00Z', age_days: 9, state: 'ok' },
          ],
        },
      },
    } as never);
    renderPage();
    expect(await screen.findByTestId('rotation-section')).toBeDefined();
    expect(screen.getAllByTestId('rotation-row').length).toBe(3);
    expect(screen.getByText('Ops mailbox')).toBeDefined();
    expect(screen.getByText('openai / main')).toBeDefined();
    expect(screen.getByText('adminIntegrations.rotation.state.stale')).toBeDefined();
    expect(screen.getByText('adminIntegrations.rotation.state.ok')).toBeDefined();
    expect(screen.getByText('adminIntegrations.rotation.masterKeyRotating')).toBeDefined();
  });

  it('shows an error message when the call fails', async () => {
    vi.mocked(adminApi.integrations).mockRejectedValue(new Error('boom'));
    renderPage();
    expect(await screen.findByRole('alert')).toBeDefined();
    expect(screen.getByText('adminIntegrations.loadFailed')).toBeDefined();
  });

  it('sends a non-staff user home and makes no call', () => {
    mockUser = { is_staff: false, is_superuser: false };
    renderPage();
    expect(screen.getByTestId('home')).toBeDefined();
    expect(adminApi.integrations).not.toHaveBeenCalled();
  });
});
