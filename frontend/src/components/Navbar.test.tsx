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
let programsOn = false;
vi.mock('@/hooks/useProgramsEnabled', () => ({ useProgramsEnabled: () => programsOn }));
vi.mock('@/hooks/useLeague', () => ({ useLeaguesEnabled: () => false }));
let skillTreeOn = false;
vi.mock('@/hooks/useSkillTree', () => ({ useSkillTreeEnabled: () => skillTreeOn }));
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

  it('signed in: has links to /certificates and /pricing, and /programs only when the API answers', async () => {
    authed = true;
    programsOn = false;
    const { unmount } = renderNav();
    expect(screen.getByRole('link', { name: 'nav.certificates' })).toHaveAttribute('href', '/certificates');
    expect(screen.getByRole('link', { name: 'nav.pricing' })).toHaveAttribute('href', '/pricing');
    expect(within(screen.getByRole('menubar')).queryByText('programs.nav')).toBeNull();
    unmount();
    programsOn = true;
    renderNav();
    expect(within(screen.getByRole('menubar')).getByText('programs.nav').closest('a')).toHaveAttribute('href', '/programs');
    programsOn = false;
  });

  it('signed in: /skill-tree link only when the skill tree flag is on', async () => {
    authed = true;
    skillTreeOn = false;
    const { unmount } = renderNav();
    expect(within(screen.getByRole('menubar')).queryByText('skillTree.nav')).toBeNull();
    unmount();
    skillTreeOn = true;
    renderNav();
    expect(within(screen.getByRole('menubar')).getByText('skillTree.nav').closest('a')).toHaveAttribute('href', '/skill-tree');
    skillTreeOn = false;
  });

  it('signed out: Pricing is in the main bar', async () => {
    authed = false;
    renderNav();
    expect(within(screen.getByRole('menubar')).getByText('nav.pricing').closest('a')).toHaveAttribute('href', '/pricing');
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
