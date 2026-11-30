import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor, fireEvent } from '@testing-library/react';
import { createMemoryRouter, RouterProvider } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import CourseCatalog from './CourseCatalog';
import { coursesApi } from '@/api';

let mockUser: { is_staff: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: !!mockUser, user: mockUser, isLoading: false }),
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null, SEO: () => null }));
vi.mock('@/components/CoursePrice', () => ({ CoursePrice: () => <span>price</span> }));
vi.mock('@/api', () => ({
  coursesApi: { fetchAll: vi.fn().mockResolvedValue({ data: { results: [] } }) },
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [] }) },
}));

function renderAt(url: string) {
  const router = createMemoryRouter([{ path: '*', element: <CourseCatalog /> }], { initialEntries: [url] });
  return render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <RouterProvider router={router} />
    </QueryClientProvider>,
  );
}

const lastParams = () => {
  const calls = vi.mocked(coursesApi.fetchAll).mock.calls;
  return (calls[calls.length - 1]?.[0] ?? {}) as Record<string, string>;
};

describe('Explore sort', () => {
  beforeEach(() => {
    mockUser = null;
    vi.mocked(coursesApi.fetchAll).mockClear();
  });

  it('asks the API for -created_at only when sort=newest', async () => {
    renderAt('/courses?category=1&sort=newest');
    await waitFor(() => expect(coursesApi.fetchAll).toHaveBeenCalled());
    expect(lastParams().ordering).toBe('-created_at');
  });

  it('sends no ordering for the default sort', async () => {
    renderAt('/courses?category=1');
    await waitFor(() => expect(coursesApi.fetchAll).toHaveBeenCalled());
    expect(lastParams().ordering).toBeUndefined();
  });

  it('offers Most popular to staff only (enrollment_count is staff-only data)', async () => {
    renderAt('/courses?category=1');
    let options = (screen.getByRole('combobox', { name: /sort.label/ }) as HTMLSelectElement).options;
    expect(Array.from(options).map((o) => o.value)).toEqual(['recommended', 'newest']);
    fireEvent.change(screen.getByRole('combobox', { name: /sort.label/ }), { target: { value: 'newest' } });
    options = (screen.getByRole('combobox', { name: /sort.label/ }) as HTMLSelectElement).options;
    expect(options.length).toBe(2);
  });

  it('a staff user sees Most popular', async () => {
    mockUser = { is_staff: true };
    renderAt('/courses?category=1');
    const options = (screen.getByRole('combobox', { name: /sort.label/ }) as HTMLSelectElement).options;
    expect(Array.from(options).map((o) => o.value)).toContain('popular');
  });
});
