import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { HelmetProvider } from 'react-helmet-async';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';

import CourseCatalog from './CourseCatalog';
import { categoriesApi, coursesApi } from '@/api';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: false, user: null, isLoading: false }),
}));
vi.mock('react-i18next', async (orig) => ({
  ...((await orig()) as object),
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));

describe('course catalogue when the server refuses', () => {
  it('shows an error with a retry, not an empty catalogue', async () => {
    vi.spyOn(categoriesApi, 'fetchAll').mockResolvedValue({ data: [] } as never);
    const fetchAll = vi.spyOn(coursesApi, 'fetchAll').mockRejectedValue({ response: { status: 429 } });
    const client = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    render(
      <HelmetProvider>
        <QueryClientProvider client={client}>
          <MemoryRouter>
            <CourseCatalog />
          </MemoryRouter>
        </QueryClientProvider>
      </HelmetProvider>,
    );
    expect(await screen.findByTestId('catalog-error')).toBeTruthy();
    const before = fetchAll.mock.calls.length;
    fireEvent.click(screen.getByRole('button', { name: 'catalogRetry.button' }));
    await waitFor(() => expect(fetchAll.mock.calls.length).toBeGreaterThan(before));
  });
});
