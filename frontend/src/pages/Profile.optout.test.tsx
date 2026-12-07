import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

const mocks = vi.hoisted(() => {
  const optOut = { value: false };
  return {
    setOptOut: vi.fn(),
    optOut,
    lang: { current: 'en' },
    stubApi: () => new Proxy({}, { get: () => () => Promise.resolve({ data: [] }) }),
    userRecord: () => Promise.resolve({ data: { profile: { leaderboard_opt_out: optOut.value } } }),
  };
});

vi.mock('@/api', () => ({
  authApi: { getUser: mocks.userRecord, setLeaderboardOptOut: mocks.setOptOut, revokeAllSessions: vi.fn() },
  analyticsApi: mocks.stubApi(),
  certificatesApi: mocks.stubApi(),
  badgesApi: mocks.stubApi(),
  bundlesApi: mocks.stubApi(),
}));
vi.mock('@/api/client', () => ({ default: { get: mocks.userRecord, post: () => Promise.resolve({ data: {} }), patch: () => Promise.resolve({ data: {} }) } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: Object.assign(vi.fn(), { error: vi.fn(), success: vi.fn(), info: vi.fn() }) }));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light', setTheme: () => {}, toggleTheme: () => {} }) }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({
    user: { id: 1, email: 'a@b.c', first_name: 'Ann', last_name: 'B', profile: {} },
    isAuthenticated: true, isLoading: false, logout: vi.fn(), refreshUser: vi.fn(),
  }),
}));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string) => {
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], mocks.lang.current === 'ar' ? ar : en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: mocks.lang.current, changeLanguage: vi.fn() },
  }),
}));

import Profile from './Profile';

beforeEach(() => {
  vi.clearAllMocks();
  mocks.optOut.value = false;
  mocks.lang.current = 'en';
  mocks.setOptOut.mockResolvedValue({ data: {} });
});

function renderProfile() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><Profile /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Profile privacy: leaderboard switch', () => {
  it('shows the switch on, and turning it off hides me (opt out = true)', async () => {
    renderProfile();
    const sw = await screen.findByRole('switch', { name: en.leaderboard.optOut.label });
    await waitFor(() => expect(sw.getAttribute('aria-checked')).toBe('true'));
    fireEvent.click(sw);
    await waitFor(() => expect(mocks.setOptOut).toHaveBeenCalledWith(true));
  });

  it('shows the switch off for a learner who is hidden, and turning it on shows me', async () => {
    mocks.optOut.value = true;
    renderProfile();
    const sw = await screen.findByRole('switch', { name: en.leaderboard.optOut.label });
    await waitFor(() => expect(sw.getAttribute('aria-checked')).toBe('false'));
    fireEvent.click(sw);
    await waitFor(() => expect(mocks.setOptOut).toHaveBeenCalledWith(false));
  });

  it('renders the Arabic label under the Arabic privacy heading', async () => {
    mocks.lang.current = 'ar';
    renderProfile();
    expect(await screen.findByRole('switch', { name: ar.leaderboard.optOut.label })).toBeTruthy();
    expect(screen.getByText(ar.profile.privacy)).toBeTruthy();
  });

  it('has matching EN and AR keys', () => {
    expect(Object.keys(ar.leaderboard.optOut).sort()).toEqual(Object.keys(en.leaderboard.optOut).sort());
    expect(typeof ar.profile.privacy).toBe('string');
  });
});
