import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, within, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navbar } from './Navbar';
import { gamificationApi, programsApi } from '@/api';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { email: 'a@b.c' }, isAuthenticated: true, isLoading: false, logout: vi.fn() }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light', toggleTheme: vi.fn() }) }));
vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string, d?: string) => d ?? k, i18n: { language: 'en', changeLanguage: vi.fn() } }),
}));
vi.mock('@/components/GlobalSearch', () => ({ default: () => null }));
vi.mock('@/components/CurrencySelector', () => ({ default: () => null }));
vi.mock('@/components/MasarIcon', () => ({ MasarIconCompact: () => null }));
vi.mock('@/api', async (orig) => {
  const actual = await orig<typeof import('@/api')>();
  return {
    ...actual,
    programsApi: { list: vi.fn() },
    gamificationApi: { ...actual.gamificationApi, fetchMyLeague: vi.fn() },
  };
});

const fetchMyLeague = gamificationApi.fetchMyLeague as unknown as ReturnType<typeof vi.fn>;
const list = programsApi.list as unknown as ReturnType<typeof vi.fn>;

function show() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter initialEntries={['/dashboard']}><Navbar /></MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Navbar leagues link', () => {
  beforeEach(() => {
    fetchMyLeague.mockReset();
    list.mockReset();
    list.mockRejectedValue({ response: { status: 404 } });
  });

  it('shows /leagues when the API answers (flag on)', async () => {
    fetchMyLeague.mockResolvedValue({ data: { tier: 1, standings: [] } });
    show();
    const link = await waitFor(() => within(screen.getByRole('menubar')).getByText('leagues.nav'));
    expect(link.closest('a')).toHaveAttribute('href', '/leagues');
  });

  it('hides /leagues when the API answers 404 (flag off)', async () => {
    fetchMyLeague.mockRejectedValue({ response: { status: 404 } });
    show();
    await waitFor(() => expect(fetchMyLeague).toHaveBeenCalled());
    await new Promise((r) => setTimeout(r, 50));
    expect(screen.queryByText('leagues.nav')).toBeNull();
  });
});
