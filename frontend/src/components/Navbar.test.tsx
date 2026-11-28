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

  it('keeps the dropdown above page content (nav z-60, panel z-100)', async () => {
    authed = false;
    renderNav();
    expect(screen.getByRole('navigation', { name: 'Main navigation' }).className).toContain('z-[60]');
    fireEvent.click(screen.getByRole('button', { name: /nav.solutions/ }));
    expect(screen.getAllByRole('menu')[0].className).toContain('z-[100]');
  });
});
