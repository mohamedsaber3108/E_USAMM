import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import Leagues from './Leagues';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import { gamificationApi } from '@/api';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { email: 'a@b.c' }, isAuthenticated: true, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string, d?: string | object) => (typeof d === 'string' ? d : k), i18n: { language: 'en' } }),
}));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return { ...actual, gamificationApi: { ...actual.gamificationApi, fetchMyLeague: vi.fn() } };
});

const fetchMyLeague = gamificationApi.fetchMyLeague as unknown as ReturnType<typeof vi.fn>;
const base = { week_start: '2026-12-07', week_end: '2026-12-14T00:00:00Z', tier: 2, tier_name: 'silver', max_tier: 5, last_result: null };

function show() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/leagues']}><Leagues /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Leagues page', () => {


  it('lists standings and marks the caller (flag on)', async () => {
    fetchMyLeague.mockResolvedValue({ data: { ...base, hidden: false, standings: [
      { rank: 1, display_name: 'Sara', xp: 80, is_self: false },
      { rank: 2, display_name: 'Learner #2', xp: 50, is_self: true },
    ] } });
    show();
    expect(await screen.findByText('Sara')).toBeInTheDocument();
    expect(screen.getByText('Learner #2 (leagues.you)')).toBeInTheDocument();
    expect(screen.getByTestId('league-tier')).toHaveTextContent('leagues.tier_2');
  });

  it('shows the hidden notice for an opted-out learner', async () => {
    fetchMyLeague.mockResolvedValue({ data: { ...base, hidden: true, standings: [] } });
    show();
    expect(await screen.findByTestId('league-hidden')).toBeInTheDocument();
    expect(screen.queryByTestId('league-table')).toBeNull();
  });

  it('shows the not-available text when the flag is off (404)', async () => {
    fetchMyLeague.mockRejectedValue({ response: { status: 404 } });
    show();
    expect(await screen.findByTestId('leagues-off')).toBeInTheDocument();
    expect(screen.queryByTestId('league-table')).toBeNull();
  });

  it('EN and AR have the same leagues keys', () => {
    expect(Object.keys(ar.leagues).sort()).toEqual(Object.keys(en.leagues).sort());
  });
});
