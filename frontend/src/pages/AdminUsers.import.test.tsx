import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { MemoryRouter } from 'react-router-dom';
import AdminUsers from './AdminUsers';

const flags = vi.hoisted(() => ({ on: false }));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string, d?: unknown) => (typeof d === 'string' ? d : key), i18n: { language: 'en' } }),
}));
vi.mock('sonner', () => ({ toast: { success: vi.fn(), error: vi.fn() } }));
vi.mock('framer-motion', () => ({
  motion: new Proxy({}, { get: () => ({ children, ...p }: { children?: unknown }) => <div {...(p as object)}>{children as never}</div> }),
  AnimatePresence: ({ children }: { children?: unknown }) => <>{children as never}</>,
}));
vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { id: 1, is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false }),
}));
vi.mock('@/admin/design/useEnabledFlags', () => ({
  useEnabledFlags: () => ({ loaded: true, isOn: (k?: string) => !k || (k === 'PEOPLE_IMPORT_ENABLED' && flags.on) }),
}));
vi.mock('@/api/admin', () => ({
  adminApi: {
    users: {
      stats: vi.fn().mockResolvedValue({ data: { total_users: 0, active_today: 0, new_this_week: 0, staff_count: 0 } }),
      list: vi.fn().mockResolvedValue({ data: { results: [], count: 0 } }),
    },
  },
}));
vi.mock('@/components/SEO', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminUserInsights', () => ({ default: () => null }));
vi.mock('@/components/admin/AdminUserPackages', () => ({ default: () => null }));
vi.mock('@/components/admin/aiCost/UserAILimitPanel', () => ({ default: () => null }));
vi.mock('@/components/admin/aiCost/BulkOverrideBar', () => ({ default: () => null }));
vi.mock('@/components/admin/PeopleImport', () => ({
  default: ({ canGrant, onClose }: { canGrant: boolean; onClose: () => void }) => (
    <div data-testid="people-import" data-can-grant={String(canGrant)}>
      <button onClick={onClose}>close</button>
    </div>
  ),
}));

function renderPage() {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <AdminUsers />
      </MemoryRouter>
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  flags.on = false;
});

describe('AdminUsers people import mount', () => {
  it('shows nothing while the flag is off (default)', () => {
    renderPage();
    expect(screen.queryByText('peopleImport.open')).toBeNull();
    expect(screen.queryByTestId('people-import')).toBeNull();
  });

  it('opens and closes the import when the flag is on, and a plain staff member cannot grant', () => {
    flags.on = true;
    renderPage();
    fireEvent.click(screen.getByText('peopleImport.open'));
    expect(screen.getByTestId('people-import').getAttribute('data-can-grant')).toBe('false');
    fireEvent.click(screen.getByText('close'));
    expect(screen.getByText('peopleImport.open')).toBeTruthy();
  });
});
