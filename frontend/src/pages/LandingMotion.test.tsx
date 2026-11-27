// Framer caches the reduced-motion media query once per module, so the
// "reduce" case lives in its own file: LandingMotionReduced.test.tsx.
import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import Landing from './Landing';

vi.stubGlobal('IntersectionObserver', class {
  observe() {}
  unobserve() {}
  disconnect() {}
});

vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ user: null, isAuthenticated: false }) }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({
  default: () => null,
  buildOrganizationJsonLd: () => ({}),
  buildWebSiteJsonLd: () => ({}),
}));
vi.mock('@/components/BundlesSection', () => ({ default: () => null }));
vi.mock('@/components/ExploreCoursesModal', () => ({ ExploreCoursesModal: () => null }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => null }));
vi.mock('@/api', () => ({
  coursesApi: { fetchAll: vi.fn().mockResolvedValue({ data: { results: [] } }) },
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [] }) },
}));

window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: false,
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

// First decorative orb (20 s infinite loop in FloatingOrbs).
const orb = () => document.querySelector('[class*="from-teal-500/[0.07]"]') as HTMLElement;
const isStill = (el: HTMLElement) => ['', 'none'].includes(el.style.transform);

describe('Landing loops, normal motion (T-26)', () => {
  it('pause button stops the orbs, play restarts them', async () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Landing />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    const btn = screen.getByRole('button', { name: 'landing.howItWorks.pauseMotion' });
    expect(btn).toHaveAttribute('aria-pressed', 'false');
    await waitFor(() => expect(isStill(orb())).toBe(false), { timeout: 3000 });

    fireEvent.click(btn);
    expect(btn).toHaveAttribute('aria-pressed', 'true');
    expect(btn).toHaveTextContent('landing.howItWorks.playMotion');
    await waitFor(() => expect(isStill(orb())).toBe(true), { timeout: 3000 });

    fireEvent.click(btn);
    expect(btn).toHaveAttribute('aria-pressed', 'false');
    await waitFor(() => expect(isStill(orb())).toBe(false), { timeout: 3000 });
  });
});
