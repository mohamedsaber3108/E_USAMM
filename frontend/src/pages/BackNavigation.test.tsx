import { describe, it, expect, vi } from 'vitest';
import { render, screen, fireEvent, act } from '@testing-library/react';
import { createMemoryRouter, RouterProvider, useLocation } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import CourseCatalog from './CourseCatalog';
import { ProtectedRoute } from '@/components/ProtectedRoute';

vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => ({ isAuthenticated: false, isLoading: false }) }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en' } }),
}));
vi.mock('@/components/SEO', () => ({ default: () => null, SEO: () => null }));
vi.mock('@/api', () => ({
  coursesApi: { fetchAll: vi.fn().mockResolvedValue({ data: { results: [] } }) },
  categoriesApi: { fetchAll: vi.fn().mockResolvedValue({ data: [] }) },
}));

const Where = () => { const l = useLocation(); return <div data-testid="loc">{l.pathname + l.search}</div>; };
const wrap = (el: JSX.Element) => <QueryClientProvider client={new QueryClient()}>{el}</QueryClientProvider>;

describe('Back navigation', () => {
  it('typing in the catalogue search adds ONE history entry at most, and Back leaves the page', async () => {
    const router = createMemoryRouter(
      [{ path: '*', element: <><Where /><CourseCatalog /></> }],
      { initialEntries: ['/categories', '/courses?category=1'], initialIndex: 1 },
    );
    render(wrap(<RouterProvider router={router} />));
    const box = screen.getByPlaceholderText('courses.search');
    for (const v of ['a', 'ab', 'abc']) fireEvent.change(box, { target: { value: v } });
    expect(screen.getByTestId('loc').textContent).toContain('search=abc');
    await act(async () => { await router.navigate(-1); });
    expect(router.state.location.pathname).toBe('/categories');
  });

  it('search box shows the URL value after Back', async () => {
    const router = createMemoryRouter(
      [{ path: '*', element: <CourseCatalog /> }],
      { initialEntries: ['/courses?category=1&search=a', '/courses?category=1&search=ab'], initialIndex: 1 },
    );
    render(wrap(<RouterProvider router={router} />));
    await act(async () => { await router.navigate(-1); });
    expect(await screen.findByDisplayValue('a')).toBeInTheDocument();
  });

  it('protected redirect replaces, so Back skips the guard', async () => {
    const router = createMemoryRouter(
      [
        { path: '/home', element: <Where /> },
        { path: '/my-learning', element: <ProtectedRoute><div /></ProtectedRoute> },
        { path: '/login', element: <Where /> },
      ],
      { initialEntries: ['/home', '/my-learning'], initialIndex: 1 },
    );
    render(wrap(<RouterProvider router={router} />));
    await act(async () => { await router.navigate(-1); });
    expect(router.state.location.pathname).toBe('/home');
  });
});
