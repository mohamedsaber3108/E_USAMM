import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

const mocks = vi.hoisted(() => ({
  revoke: vi.fn(),
  assign: vi.fn(),
  toastError: vi.fn(),
  stubApi: () => new Proxy({}, { get: () => () => Promise.resolve({ data: [] }) }),
}));


vi.mock('@/api', () => ({
  authApi: new Proxy({ revokeAllSessions: mocks.revoke }, {
    get: (target, key) => (key in target ? (target as Record<string, unknown>)[key as string] : () => Promise.resolve({ data: {} })),
  }),
  analyticsApi: mocks.stubApi(),
  certificatesApi: mocks.stubApi(),
  badgesApi: mocks.stubApi(),
  bundlesApi: mocks.stubApi(),
}));
vi.mock('@/api/client', () => ({ default: { get: () => Promise.resolve({ data: {} }), post: () => Promise.resolve({ data: {} }), patch: () => Promise.resolve({ data: {} }) } }));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('sonner', () => ({ toast: Object.assign(vi.fn(), { error: mocks.toastError, success: vi.fn(), info: vi.fn() }) }));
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
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], en);
      return typeof v === 'string' ? v : key;
    },
    i18n: { language: 'en', changeLanguage: vi.fn() },
  }),
}));

import Profile from './Profile';

beforeEach(() => {
  mocks.revoke.mockReset().mockResolvedValue({ data: { detail: 'ok', revoked: 2 } });
  mocks.assign.mockReset();
  mocks.toastError.mockReset();
  Object.defineProperty(window, 'location', { value: { ...window.location, assign: mocks.assign }, writable: true });
});

function renderProfile() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><Profile /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Profile: sign out on every device (EDU-SEC-10)', () => {
  it('asks first, then ends every session and goes to sign-in', async () => {
    renderProfile();
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.button }));
    expect(mocks.revoke).not.toHaveBeenCalled();
    expect(await screen.findByText(en.profile.signOutEverywhere.confirmTitle)).toBeTruthy();
    fireEvent.click(screen.getByRole('button', { name: en.profile.signOutEverywhere.confirm }));
    await waitFor(() => expect(mocks.revoke).toHaveBeenCalledTimes(1));
    await waitFor(() => expect(mocks.assign).toHaveBeenCalledWith('/login'));
  });

  it('a server error shows a toast and stays on the page', async () => {
    mocks.revoke.mockRejectedValue({ response: { status: 500 } });
    renderProfile();
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.button }));
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.confirm }));
    await waitFor(() => expect(mocks.toastError).toHaveBeenCalledWith(en.profile.signOutEverywhere.failed));
    expect(mocks.assign).not.toHaveBeenCalled();
  });

  it('an already-ended session (401) goes to sign-in instead of an error', async () => {
    mocks.revoke.mockRejectedValue({ response: { status: 401 } });
    renderProfile();
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.button }));
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.confirm }));
    await waitFor(() => expect(mocks.assign).toHaveBeenCalledWith('/login'));
    expect(mocks.toastError).not.toHaveBeenCalled();
  });

  it('cancel does nothing', async () => {
    renderProfile();
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.button }));
    fireEvent.click(await screen.findByRole('button', { name: en.profile.signOutEverywhere.cancel }));
    expect(mocks.revoke).not.toHaveBeenCalled();
  });

  it('has the same strings in Arabic', () => {
    expect(Object.keys(ar.profile.signOutEverywhere).sort()).toEqual(Object.keys(en.profile.signOutEverywhere).sort());
  });
});
