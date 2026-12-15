import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { renderHook, act, waitFor } from '@testing-library/react';
import type { ReactNode } from 'react';
import { AuthProvider, useAuth } from './AuthContext';

const api = vi.hoisted(() => ({ logout: vi.fn(), getUser: vi.fn() }));
vi.mock('@/api', () => ({ authApi: api }));
vi.mock('@/api/client', () => ({ default: { defaults: { baseURL: '/api/v1' } } }));

const names = new Set<string>();
const fakeCaches = {
  keys: async () => [...names],
  delete: async (n: string) => names.delete(n),
};
const wrapper = ({ children }: { children: ReactNode }) => <AuthProvider>{children}</AuthProvider>;

beforeEach(() => {
  names.clear();
  ['eusam-api-v3', 'eusam-deck-offline-v1', 'eusam-static-v3'].forEach(n => names.add(n));
  api.getUser.mockResolvedValue({ data: { id: 1, email: 'a@b.c', first_name: 'A', last_name: 'B' } });
  api.logout.mockReset();
  vi.stubGlobal('caches', fakeCaches);
});
afterEach(() => {
  vi.unstubAllEnvs();
  vi.unstubAllGlobals();
});

describe('logout clears learner caches', () => {
  it('clears the old eusam-api-v3 cache and saved decks with the deck flag OFF', async () => {
    vi.stubEnv('VITE_DECK_OFFLINE', 'false');
    api.logout.mockResolvedValue({});
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    await act(async () => { await result.current.logout(); });
    expect([...names]).toEqual(['eusam-static-v3']);
  });

  it('still clears them when the logout request throws', async () => {
    api.logout.mockRejectedValue(new Error('network down'));
    const { result } = renderHook(() => useAuth(), { wrapper });
    await waitFor(() => expect(result.current.isLoading).toBe(false));
    await act(async () => { await expect(result.current.logout()).rejects.toThrow('network down'); });
    expect(names.has('eusam-api-v3')).toBe(false);
    expect(names.has('eusam-deck-offline-v1')).toBe(false);
  });
});
