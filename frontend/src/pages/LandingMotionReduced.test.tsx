import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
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

// prefers-reduced-motion: reduce
window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: query.includes('prefers-reduced-motion'),
  media: query,
  onchange: null,
  addListener: vi.fn(),
  removeListener: vi.fn(),
  addEventListener: vi.fn(),
  removeEventListener: vi.fn(),
  dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

const orb = () => document.querySelector('[class*="from-teal-500/[0.07]"]') as HTMLElement;
const wait = (ms: number) => new Promise((r) => setTimeout(r, ms));

describe('Landing loops, reduced motion (T-26)', () => {
  it('orbs stay still and no pause button is shown', async () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <Landing />
        </MemoryRouter>
      </QueryClientProvider>,
    );
    await wait(500);
    expect(['', 'none']).toContain(orb().style.transform);
    expect(screen.queryByRole('button', { name: 'landing.howItWorks.pauseMotion' })).toBeNull();
  });
});
