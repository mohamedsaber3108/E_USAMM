import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import BundleDetail from './BundleDetail';

let mockIsAuthenticated = false;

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
});
