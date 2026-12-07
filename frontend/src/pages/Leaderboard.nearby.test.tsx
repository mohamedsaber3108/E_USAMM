import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';

const lang = vi.hoisted(() => ({ current: 'en' }));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({
    t: (key: string, fallback?: string) => {
      const dict = lang.current === 'ar' ? ar : en;
      const v = key.split('.').reduce<unknown>((o, k) => (o as Record<string, unknown>)?.[k], dict);
      return typeof v === 'string' ? v : typeof fallback === 'string' ? fallback : key;
    },
    i18n: { language: lang.current },
  }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { first_name: 'Sam' }, isAuthenticated: true, isLoading: false }),
}));

const api = vi.hoisted(() => ({
  gamificationApi: { fetchLeaderboard: vi.fn(), fetchLeaderboardNearby: vi.fn(), fetchGlobalChallenges: vi.fn(), joinChallenge: vi.fn() },
  authApi: { getUser: vi.fn(), setLeaderboardOptOut: vi.fn() },
  domainsApi: { fetchAll: vi.fn() },
}));
vi.mock('@/api', () => api);

import Leaderboard from './Leaderboard';

const mainRow = (rank: number, name: string, xp: number, self = false) => ({
  rank, user: { display_name: name }, is_self: self, total_xp: xp, current_level: 1, level_title: 'Level 1', badges_count: 0, courses_completed: 0,
});
const main = { leaderboard: [mainRow(1, 'Top One', 900), mainRow(2, 'Top Two', 800)], user_rank: undefined };
const nearbyData = {
  leaderboard: [
    { rank: 7, user: { display_name: 'Above Ann' }, total_xp: 500, current_level: 5, level_title: 'Level 5' },
    { rank: 8, user: { display_name: 'Sam Me' }, total_xp: 450, current_level: 4, level_title: 'Level 4', is_self: true },
    { rank: 9, user: { display_name: 'Below Bob' }, total_xp: 400, current_level: 4, level_title: 'Level 4' },
  ],
  user_rank: { rank: 8, total_xp: 450, current_level: 4 },
  period: 'all_time',
};

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter><Leaderboard /></MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  vi.clearAllMocks();
  lang.current = 'en';
  api.gamificationApi.fetchLeaderboard.mockResolvedValue({ data: main });
  api.gamificationApi.fetchLeaderboardNearby.mockResolvedValue({ data: nearbyData });
  api.gamificationApi.fetchGlobalChallenges.mockResolvedValue({ data: [] });
  api.domainsApi.fetchAll.mockResolvedValue({ data: [] });
  api.authApi.getUser.mockResolvedValue({ data: { profile: { leaderboard_opt_out: false } } });
  api.authApi.setLeaderboardOptOut.mockResolvedValue({ data: {} });
});

describe('Leaderboard "Around you"', () => {
  it('shows the tab and, when picked, rank, name and XP with the caller highlighted', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.leaderboard.viewNearby }));
    const board = await screen.findByTestId('nearby-board');
    expect(board.textContent).toContain('Above Ann');
    expect(board.textContent).toContain('Below Bob');
    const rows = board.querySelectorAll('li');
    expect(rows).toHaveLength(3);
    expect(rows[1].getAttribute('aria-current')).toBe('true');
    expect(rows[1].textContent).toContain('Sam Me');
    expect(rows[1].textContent).toContain(en.leaderboard.you);
    expect(rows[1].textContent).toContain('450');
    expect(rows[0].getAttribute('aria-current')).toBeNull();
    expect(screen.queryByText('Top One')).toBeNull();
    expect(api.gamificationApi.fetchLeaderboardNearby).toHaveBeenCalledWith('all_time');
  });

  it('the visibility switch writes the opt-out and Around you then shows the hidden notice', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.leaderboard.viewNearby }));
    await screen.findByTestId('nearby-board');
    const sw = await screen.findByRole('switch', { name: en.leaderboard.optOut.label });
    await waitFor(() => expect(sw.getAttribute('aria-checked')).toBe('true'));
    // the server now answers hidden for this learner
    api.gamificationApi.fetchLeaderboardNearby.mockResolvedValue({ data: { leaderboard: [], period: 'all_time', hidden: true } });
    api.authApi.getUser.mockResolvedValue({ data: { profile: { leaderboard_opt_out: true } } });
    fireEvent.click(sw);
    await waitFor(() => expect(api.authApi.setLeaderboardOptOut).toHaveBeenCalledWith(true));
    expect(await screen.findByText(en.leaderboard.hiddenFromBoard)).toBeTruthy();
    await waitFor(() => expect(screen.getByRole('switch', { name: en.leaderboard.optOut.label }).getAttribute('aria-checked')).toBe('false'));
  });

  it('goes back to Everyone', async () => {
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.leaderboard.viewNearby }));
    await screen.findByTestId('nearby-board');
    fireEvent.click(screen.getByRole('button', { name: en.leaderboard.viewEveryone }));
    expect((await screen.findAllByText('Top One')).length).toBeGreaterThan(0);
    expect(screen.queryByTestId('nearby-board')).toBeNull();
  });

  it('shows the hidden notice when the response says hidden', async () => {
    api.gamificationApi.fetchLeaderboardNearby.mockResolvedValue({ data: { leaderboard: [], period: 'all_time', hidden: true } });
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: en.leaderboard.viewNearby }));
    expect(await screen.findByText(en.leaderboard.hiddenFromBoard)).toBeTruthy();
    expect(screen.queryByTestId('nearby-board')).toBeNull();
  });

  it('hides the tab when the endpoint answers 404 (flag off)', async () => {
    api.gamificationApi.fetchLeaderboardNearby.mockRejectedValue({ response: { status: 404 } });
    renderPage();
    expect((await screen.findAllByText('Top One')).length).toBeGreaterThan(0);
    await waitFor(() => expect(screen.queryByRole('button', { name: en.leaderboard.viewNearby })).toBeNull());
    expect(screen.queryByRole('button', { name: en.leaderboard.viewEveryone })).toBeNull();
  });

  it('renders in Arabic with the Arabic labels and the logical start-side badge spacing', async () => {
    lang.current = 'ar';
    renderPage();
    fireEvent.click(await screen.findByRole('button', { name: ar.leaderboard.viewNearby }));
    const board = await screen.findByTestId('nearby-board');
    expect(screen.getByRole('group', { name: ar.leaderboard.viewLabel })).toBeTruthy();
    const me = board.querySelectorAll('li')[1];
    expect(me.textContent).toContain(ar.leaderboard.you);
    expect(me.innerHTML).toContain('ms-2'); // logical margin, flips under dir=rtl
    expect(me.innerHTML).not.toMatch(/\bml-|\bmr-/);
  });

  it('has the same new keys in Arabic', () => {
    for (const k of ['viewLabel', 'viewEveryone', 'viewNearby', 'nearbyFailed', 'hiddenFromBoard'] as const) {
      expect(typeof en.leaderboard[k]).toBe('string');
      expect(typeof ar.leaderboard[k]).toBe('string');
    }
  });
});
