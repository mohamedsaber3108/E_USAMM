// P07-S2-T08: Landing reads section order and visibility from the registry, with a static fallback.
import { describe, it, expect, vi } from 'vitest';
import { render, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import Landing from './Landing';

vi.stubGlobal('IntersectionObserver', class {
  observe() {}
  unobserve() {}
  disconnect() {}
});

const fetchSections = vi.hoisted(() => vi.fn());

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
  landingSectionsApi: { fetch: fetchSections },
}));

window.matchMedia = vi.fn().mockImplementation((query: string) => ({
  matches: false, media: query, onchange: null,
  addListener: vi.fn(), removeListener: vi.fn(), addEventListener: vi.fn(), removeEventListener: vi.fn(), dispatchEvent: vi.fn(),
})) as unknown as typeof window.matchMedia;

const orders = () =>
  Array.from(document.querySelectorAll<HTMLElement>('div.flex.flex-col > div[style*="order"]')).map((d) => d.style.order);

function renderLanding() {
  sessionStorage.setItem('usam-landing-intro-seen', '1');
  const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter>
        <Landing />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

describe('Landing sections registry', () => {
  it('keeps all 8 sections in the default order when the API fails', async () => {
    fetchSections.mockRejectedValue(new Error('down'));
    renderLanding();
    await waitFor(() => expect(fetchSections).toHaveBeenCalled());
    expect(orders()).toEqual(['10', '20', '30', '40', '50', '60', '70', '80']);
  });

  it('hides a section and moves another when the API says so', async () => {
    fetchSections.mockResolvedValue({
      data: {
        sections: [
          { key: 'stats', visible: false },
          { key: 'final_cta', position: 5, visible: true, title_en: '', title_ar: '', cta_url: '' },
        ],
      },
    });
    renderLanding();
    await waitFor(() => expect(orders()).toHaveLength(7));
    // final_cta is the only slotted section: the hero stays first, the others follow in default order
    expect(orders()).toEqual(['4', '6', '7', '8', '9', '10', '5']);
  });
});
