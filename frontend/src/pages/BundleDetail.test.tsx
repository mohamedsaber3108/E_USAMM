import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import BundleDetail from './BundleDetail';
import { bundlesApi } from '@/api';

let mockIsAuthenticated = false;

// jsdom has no IntersectionObserver; framer-motion whileInView needs one.
vi.stubGlobal('IntersectionObserver', class {
  observe() {}
  unobserve() {}
  disconnect() {}
});

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ isAuthenticated: mockIsAuthenticated }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string) => key,
    i18n: { language: 'en' },
  }),
}));

vi.mock('@/components/ui/use-toast', () => ({
  useToast: () => ({ toast: vi.fn() }),
}));

vi.mock('@/components/SEO', () => ({
  default: () => null,
}));

vi.mock('@/api', () => ({
  bundlesApi: {
    fetchById: vi.fn().mockResolvedValue({ data: null }),
    enroll: vi.fn(),
  },
  CourseBundle: {},
}));

function renderBundleDetail() {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={queryClient}>
      <MemoryRouter initialEntries={['/bundles/1']}>
        <Routes>
          <Route path="/bundles/:id" element={<BundleDetail />} />
          <Route path="/login" element={<div data-testid="login-page">Login</div>} />
        </Routes>
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe('BundleDetail', () => {
  beforeEach(() => {
    mockIsAuthenticated = false;
  });

  it('does not crash with React hooks error when auth state is false', () => {
    mockIsAuthenticated = false;
    expect(() => renderBundleDetail()).not.toThrow();
  });

  it('redirects to login when not authenticated', () => {
    mockIsAuthenticated = false;
    renderBundleDetail();
    expect(screen.getByTestId('login-page')).toBeDefined();
  });

  it('does not crash when auth state transitions from false to true', () => {
    mockIsAuthenticated = false;
    const { rerender } = render(
      <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
        <MemoryRouter initialEntries={['/bundles/1']}>
          <Routes>
            <Route path="/bundles/:id" element={<BundleDetail />} />
            <Route path="/login" element={<div data-testid="login-page">Login</div>} />
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    // Simulate auth state flip (the scenario that caused the crash)
    mockIsAuthenticated = true;
    expect(() => {
      rerender(
        <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
          <MemoryRouter initialEntries={['/bundles/1']}>
            <Routes>
              <Route path="/bundles/:id" element={<BundleDetail />} />
              <Route path="/login" element={<div data-testid="login-page">Login</div>} />
            </Routes>
          </MemoryRouter>
        </QueryClientProvider>
      );
    }).not.toThrow();
  });

  it('renders loading state when authenticated', () => {
    mockIsAuthenticated = true;
    renderBundleDetail();
    // Should not redirect - should show loading or content
    expect(screen.queryByTestId('login-page')).toBeNull();
  });

  const course = (id: number, slug: string, is_paid: boolean) => ({
    id, title: `Course ${slug}`, slug, thumbnail: null, difficulty: 'beginner',
    duration_hours: 1, total_cards: 1, is_enrolled: false, is_paid,
  });
  const bundle = (is_paid: boolean) => ({
    data: {
      id: 1, title: 'B', title_ar: 'ب', description: 'd', description_ar: 'د',
      courses: [course(1, 'free-one', false), course(2, 'paid-one', is_paid)],
      course_count: 2, enrolled_count: 0, skill_level: 'beginner', learning_goal: '',
      is_active: true, is_enrolled: false, is_paid,
    },
  });

  it('paid bundle shows paid line and Buy links, no Enrol button', async () => {
    mockIsAuthenticated = true;
    vi.mocked(bundlesApi.fetchById).mockResolvedValue(bundle(true) as any);
    renderBundleDetail();
    expect(await screen.findByText('bundles.paidBundle')).toBeDefined();
    const buy = screen.getByRole('link', { name: /Course paid-one/ });
    expect(buy.getAttribute('href')).toBe('/courses/paid-one');
    expect(screen.queryByText('bundles.enrollBundle')).toBeNull();
  });

  it('free bundle shows Enrol button', async () => {
    mockIsAuthenticated = true;
    vi.mocked(bundlesApi.fetchById).mockResolvedValue(bundle(false) as any);
    renderBundleDetail();
    await waitFor(() => expect(screen.getByText('bundles.enrollBundle')).toBeDefined());
    expect(screen.queryByText('bundles.paidBundle')).toBeNull();
  });
});
