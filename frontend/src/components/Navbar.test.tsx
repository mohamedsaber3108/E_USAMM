import { describe, it, expect, vi } from 'vitest';
import { render, screen, within, fireEvent } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Navbar } from './Navbar';

let authed = true;
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { email: 'a@b.c' }, isAuthenticated: authed, isLoading: false, logout: vi.fn() }),
}));
vi.mock('@/contexts/ThemeContext', () => ({ useTheme: () => ({ theme: 'light', toggleTheme: vi.fn() }) }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string, d?: string) => d ?? k, i18n: { language: 'en', changeLanguage: vi.fn() } }),
}));
vi.mock('@/hooks/useProgramsEnabled', () => ({ useProgramsEnabled: () => false }));
vi.mock('@/components/GlobalSearch', () => ({ default: () => null }));
vi.mock('@/components/CurrencySelector', () => ({ default: () => null }));
vi.mock('@/components/MasarIcon', () => ({ MasarIconCompact: () => null }));

const renderNav = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter initialEntries={['/dashboard']}><Navbar /></MemoryRouter>
    </QueryClientProvider>,
  );

describe('Navbar', () => {
  // Checks the active state and links. The old pill jump is visual and needs a browser check.
  it('after clicking Simulations only that link is current and neighbours keep their href', async () => {
    authed = true;
    renderNav();
    const bar = screen.getByRole('menubar');
    fireEvent.click(within(bar).getByText('nav.simulations'));
    const current = within(bar).getAllByRole('menuitem').filter(l => l.getAttribute('aria-current') === 'page');
    expect(current).toHaveLength(1);
    expect(current[0]).toHaveAttribute('href', '/simulations');
    expect(within(bar).getByText('nav.practice').closest('a')).toHaveAttribute('href', '/practice');
    expect(within(bar).getByText('nav.myLearning').closest('a')).toHaveAttribute('href', '/my-learning');
  });

  // jsdom has no layout, so this guards the stacking classes only; it cannot show a real overlap.
  it('guard: nav uses z-[60] and the Solutions panel z-[100]', async () => {
    authed = false;
    renderNav();
    expect(screen.getByRole('navigation', { name: 'Main navigation' }).className).toContain('z-[60]');
    fireEvent.click(screen.getByRole('button', { name: /nav.solutions/ }));
    expect(screen.getAllByRole('menu')[0].className).toContain('z-[100]');
  });
});
