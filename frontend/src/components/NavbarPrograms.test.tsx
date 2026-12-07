import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, within, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navbar } from './Navbar';
import { programsApi } from '@/api';

// Uses the real useProgramsEnabled hook. The 404-hidden case is in pages/Programs.test.tsx.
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
  return { ...actual, programsApi: { list: vi.fn() } };
});

const list = programsApi.list as unknown as ReturnType<typeof vi.fn>;

describe('Navbar with the real programs hook', () => {
  beforeEach(() => list.mockReset());

  it('shows /programs, /certificates and /pricing when the API answers', async () => {
    list.mockResolvedValue({ data: { results: [] } });
    render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <MemoryRouter initialEntries={['/dashboard']}><Navbar /></MemoryRouter>
      </QueryClientProvider>,
    );
    const link = await waitFor(() => within(screen.getByRole('menubar')).getByText('programs.nav'));
    expect(link.closest('a')).toHaveAttribute('href', '/programs');
    expect(screen.getByRole('link', { name: 'nav.certificates' })).toHaveAttribute('href', '/certificates');
    expect(screen.getByRole('link', { name: 'nav.pricing' })).toHaveAttribute('href', '/pricing');
  });
});
