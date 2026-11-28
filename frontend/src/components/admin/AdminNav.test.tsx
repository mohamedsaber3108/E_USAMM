import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminNav from './AdminNav';
import { ADMIN_NAV_GROUPS, resolveAdminEnv } from './adminConfig';

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

// Copied from the /admin routes in App.tsx. Update both together.
const APP_ADMIN_ROUTES = [
  '/admin',
  '/admin/simulations/generate',
  '/admin/challenges',
  '/admin/users',
  '/admin/knowledge',
  '/admin/courses',
  '/admin/bundles',
  '/admin/certificates',
  '/admin/notifications',
  '/admin/learning-paths',
  '/admin/roadmaps',
  '/admin/content-standards',
  '/admin/system-health',
  '/admin/backup',
  '/admin/integrations',
  '/admin/feature-flags',
  '/admin/audit-log',
  '/admin/leaderboard-analytics',
  '/admin/finance',
  '/admin/pricing',
];

const allItems = ADMIN_NAV_GROUPS.flatMap((g) => g.items);
const superItems = allItems.filter((i) => i.superuserOnly);

function renderNav(path = '/admin') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AdminNav />
    </MemoryRouter>,
  );
}

const lookup = (o: unknown, path: string): unknown =>
  path.split('.').reduce<unknown>((acc, k) => (acc && typeof acc === 'object' ? (acc as Record<string, unknown>)[k] : undefined), o);

describe('AdminNav', () => {
  it('shows every page to staff (no page is superuser-only to read)', () => {
    mockUser = { is_staff: true, is_superuser: false };
    renderNav();
    expect(superItems).toHaveLength(0);
    for (const i of allItems) {
      expect(screen.getByRole('link', { name: `adminNav.items.${i.labelKey}` })).toBeTruthy();
    }
  });

  it('marks only the current page', () => {
    mockUser = { is_staff: true, is_superuser: true };
    renderNav('/admin/courses');
    const current = screen.getAllByRole('link').filter((l) => l.getAttribute('aria-current') === 'page');
    expect(current).toHaveLength(1);
    expect(current[0].getAttribute('href')).toBe('/admin/courses');
  });

  it('is a labelled nav landmark', () => {
    mockUser = { is_staff: true, is_superuser: false };
    renderNav();
    expect(screen.getByRole('navigation', { name: 'adminNav.label' })).toBeTruthy();
  });

  it('lists only real routes, with no duplicates', () => {
    const paths = allItems.map((i) => i.path);
    expect(new Set(paths).size).toBe(paths.length);
    for (const p of paths) expect(APP_ADMIN_ROUTES).toContain(p);
    // and every route is in the menu
    for (const r of APP_ADMIN_ROUTES) expect(paths).toContain(r);
  });

  it('has English and Arabic text for every key', () => {
    const keys = [
      'label', 'menu', 'product', 'environment', 'loading', 'error', 'retry',
      'env.production', 'env.staging', 'env.development',
      ...ADMIN_NAV_GROUPS.map((g) => `groups.${g.key}`),
      ...allItems.map((i) => `items.${i.labelKey}`),
    ];
    for (const k of keys) {
      expect(typeof lookup(en, `adminNav.${k}`), `en ${k}`).toBe('string');
      expect(typeof lookup(ar, `adminNav.${k}`), `ar ${k}`).toBe('string');
    }
  });
});

describe('resolveAdminEnv', () => {
  it('prefers VITE_APP_ENV and falls back to mode', () => {
    expect(resolveAdminEnv('staging', 'production')).toBe('staging');
    expect(resolveAdminEnv(undefined, 'production')).toBe('production');
    expect(resolveAdminEnv(undefined, 'test')).toBe('development');
  });
});
