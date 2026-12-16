// WT-14: CourseCatalog live regions, flag on (error and empty) and flag unset.
import { describe, it, expect, vi, afterEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import CourseCatalog from '@/pages/CourseCatalog';
import { coursesApi } from '@/api';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: false, user: null, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null, SEO: () => null }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => <span>price</span> }));
vi.mock('@/api', () => ({
  coursesApi: { fetchAll: vi.fn() },
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [] }) },
}));

function renderCatalog() {
  const router = createMemoryRouter([{ path: '*', element: <CourseCatalog /> }], { initialEntries: ['/courses?category=1'] });
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

afterEach(() => {
  vi.unstubAllEnvs();
});

describe('WT-14 CourseCatalog live regions', () => {
  it('flag on: a failed load fills the alert region and leaves the status region empty', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    vi.mocked(coursesApi.fetchAll).mockRejectedValue(new Error('down'));
    renderCatalog();
    expect(screen.getByTestId('status-region-alert').textContent).toBe('');
    await waitFor(() => expect(screen.getByTestId('status-region-alert').textContent).toBe('wt14.catalogError'));
    expect(screen.getByTestId('status-region').textContent).toBe('');
  });

  it('flag on: an empty result fills the status region and leaves the alert region empty', async () => {
    vi.stubEnv('VITE_WT_LIVE_REGIONS', 'true');
    vi.mocked(coursesApi.fetchAll).mockResolvedValue({ data: { results: [] } } as never);
    renderCatalog();
    await waitFor(() => expect(screen.getByTestId('status-region').textContent).toBe('wt14.catalogEmpty'));
    expect(screen.getByTestId('status-region-alert').textContent).toBe('');
  });

  it('flag unset: no live region on error', async () => {
    vi.mocked(coursesApi.fetchAll).mockRejectedValue(new Error('down'));
    renderCatalog();
    await waitFor(() => expect(coursesApi.fetchAll).toHaveBeenCalled());
    expect(screen.queryByTestId('status-region')).toBeNull();
    expect(screen.queryByTestId('status-region-alert')).toBeNull();
  });
});
