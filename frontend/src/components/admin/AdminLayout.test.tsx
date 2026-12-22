import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import AdminLayout from './AdminLayout';

let mockAuth: { user: { is_staff: boolean; is_superuser: boolean; admin_language_enabled?: boolean } | null; isAuthenticated: boolean; isLoading: boolean };

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => mockAuth,
}));

vi.mock('@/api/client', () => ({ default: { patch: () => Promise.resolve({}) } }));
vi.mock('@/api/admin', () => ({ adminApi: { modules: () => Promise.resolve({ data: { modules: [] } }) } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en', dir: () => 'ltr' } }),
}));

function Boom(): JSX.Element {
  throw new Error('page failed');
}

let shouldFail = true;
function FlakyPage() {
  if (shouldFail) throw new Error('page fails until fixed');
  return <p>page ok</p>;
}

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route element={<AdminLayout />}>
          <Route path="/admin" element={<p>dashboard page</p>} />
          <Route path="/admin/boom" element={<Boom />} />
          <Route path="/admin/flaky" element={<FlakyPage />} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

describe('AdminLayout', () => {
  beforeEach(() => {
    mockAuth = { user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false };
    vi.spyOn(console, 'error').mockImplementation(() => {});
  });

  it('shows Access Denied and no menu to a signed-in non-admin', () => {
    mockAuth = { user: { is_staff: false, is_superuser: false }, isAuthenticated: true, isLoading: false };
    renderAt('/admin');
    expect(screen.queryByRole('navigation', { name: 'adminNav.label' })).toBeNull();
    expect(screen.queryByText('dashboard page')).toBeNull();
  });

  it('shows the environment bar, the menu and the page to staff', () => {
    renderAt('/admin');
    expect(screen.getByRole('region', { name: 'adminNav.environment' })).toBeTruthy();
    expect(screen.getByRole('navigation', { name: 'adminNav.label' })).toBeTruthy();
    expect(screen.getByText('dashboard page')).toBeTruthy();
  });

  it('shows the language switch in the admin frame when the server flag is on', () => {
    mockAuth = { user: { is_staff: true, is_superuser: false, admin_language_enabled: true }, isAuthenticated: true, isLoading: false };
    renderAt('/admin');
    expect(screen.getByRole('button', { name: 'ar3.switchToAr' })).toBeTruthy();
  });

  it('hides the language switch when the server flag is off', () => {
    renderAt('/admin');
    expect(screen.queryByRole('button', { name: 'ar3.switchToAr' })).toBeNull();
  });

  it('menu button toggles aria-expanded and Escape closes it', () => {
    renderAt('/admin');
    const button = screen.getByRole('button', { name: 'adminNav.menu' });
    expect(button.getAttribute('aria-expanded')).toBe('false');
    fireEvent.click(button);
    expect(button.getAttribute('aria-expanded')).toBe('true');
    fireEvent.keyDown(document, { key: 'Escape' });
    expect(button.getAttribute('aria-expanded')).toBe('false');
    expect(document.activeElement).toBe(button);
  });

  it('a failing page shows an alert inside the frame and the menu stays', () => {
    renderAt('/admin/boom');
    expect(screen.getByRole('alert').textContent).toContain('adminNav.error');
    expect(screen.getByRole('navigation', { name: 'adminNav.label' })).toBeTruthy();
  });

  it('Try again renders the page again', () => {
    shouldFail = true;
    renderAt('/admin/flaky');
    expect(screen.getByRole('alert')).toBeTruthy();
    shouldFail = false;
    fireEvent.click(screen.getByRole('button', { name: 'adminNav.retry' }));
    expect(screen.getByText('page ok')).toBeTruthy();
  });
});
