import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import { AdminRoute } from '@/components/ProtectedRoute';
import appSource from '@/App.tsx?raw';

// CLOSE-1: /admin/programs/cohorts is behind AdminRoute (anonymous, learner, staff).
type Auth = { user: { is_staff: boolean; is_superuser: boolean } | null; isAuthenticated: boolean; isLoading: boolean };
let auth: Auth = { user: null, isAuthenticated: false, isLoading: false };

vi.mock('react-i18next', () => ({
  initReactI18next: { type: '3rdParty', init: () => {} },
  useTranslation: () => ({ t: (k: string) => k, i18n: { language: 'en', dir: () => 'ltr' } }),
}));
vi.mock('@/components/LoadingSpinner', () => ({ default: () => <p>spinner</p> }));
vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => auth }));

function show() {
  return render(
    <MemoryRouter initialEntries={['/admin/programs/cohorts']}>
      <Routes>
        <Route path="/admin/programs/cohorts" element={<AdminRoute><p>cohort dashboard</p></AdminRoute>} />
        <Route path="/login" element={<p>login page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe('/admin/programs/cohorts role gate', () => {
  it('sends an anonymous visitor to login', () => {
    auth = { user: null, isAuthenticated: false, isLoading: false };
    show();
    expect(screen.getByText('login page')).toBeTruthy();
    expect(screen.queryByText('cohort dashboard')).toBeNull();
  });

  it('shows access denied to a signed-in learner', () => {
    auth = { user: { is_staff: false, is_superuser: false }, isAuthenticated: true, isLoading: false };
    show();
    expect(screen.getByText('common.accessDenied')).toBeTruthy();
    expect(screen.queryByText('cohort dashboard')).toBeNull();
  });

  it('lets staff in', () => {
    auth = { user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false };
    show();
    expect(screen.getByText('cohort dashboard')).toBeTruthy();
  });

  it('wraps the route in AdminRoute in App.tsx, not ProtectedRoute', () => {
    const line = appSource.split('\n').find((l) => l.includes('path="/admin/programs/cohorts"')) ?? '';
    expect(line).toContain('<AdminRoute><AdminCohortDashboard />');
    expect(line).not.toContain('ProtectedRoute');
  });
});
