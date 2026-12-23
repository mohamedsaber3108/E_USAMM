import { describe, it, expect, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import AdminNav from './AdminNav';
import { ADMIN_NAV_GROUPS, resolveAdminEnv } from './adminConfig';
import appSource from '@/App.tsx?raw';
import { isNavItemVisible } from '@/admin/design/navConfig';
import { NAV_ITEM_KEYS } from '@/admin/design/navKeys';
import { loadModules } from '@/i18n/modules';

// Item labels may live in a side file (i18n/modules/*.json), as they do at run time.
const merged = loadModules(en as Record<string, unknown>, ar as Record<string, unknown>);

let mockUser: { is_staff: boolean; is_superuser: boolean } | null = null;

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: mockUser, isLoading: false }),
}));

vi.mock('@/api/admin', async () => {
  const { ADMIN_NAV_GROUPS: groups } = await import('./adminConfig');
  const keys = groups.flatMap((g) => g.items.map((i) => i.flag)).filter(Boolean);
  return {
    adminApi: {
      modules: () => Promise.resolve({ data: { modules: [] } }),
      featureFlags: { list: () => Promise.resolve({ data: { modules: keys.map((key) => ({ key, enabled: true })) } }) },
    },
  };
});
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

// Read the /admin routes straight from App.tsx, so a new route without a menu entry fails here.
const APP_ADMIN_ROUTES = [...appSource.matchAll(/path="(\/admin[^"]*)"/g)].map((m) => m[1]);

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
  it('shows every page to staff (no page is superuser-only to read)', async () => {
    mockUser = { is_staff: true, is_superuser: false };
    renderNav();
    expect(superItems).toHaveLength(0);
    await screen.findByRole('link', { name: 'adminNav.items.opsApprovals' }); // flag-gated entries appear once flags load
    expect(screen.getByRole('link', { name: 'adminNav.items.opsLive' })).toBeTruthy(); // flag on and the page exists (RQ-001)
    expect(screen.getByRole('link', { name: 'adminNav.items.opsSegments' })).toBeTruthy(); // flag on and the page exists (WG-2)
    expect(screen.getByRole('link', { name: 'adminNav.items.opsAutomations' })).toBeTruthy(); // flag on and the page exists (WG-3)
    expect(screen.getByRole('link', { name: 'adminNav.items.opsPeopleImport' }).getAttribute('href')).toBe('/admin/people-import'); // WG-4
    expect(screen.getByRole('link', { name: 'adminNav.items.opsCampaigns' }).getAttribute('href')).toBe('/admin/ops/campaigns'); // WG-5
    expect(screen.getByRole('link', { name: 'adminNav.items.opsFunnels' }).getAttribute('href')).toBe('/admin/ops/funnels'); // WG-6
    for (const i of allItems.filter((x) => isNavItemVisible(x, () => true))) {
      expect(screen.getByRole('link', { name: NAV_ITEM_KEYS[i.labelKey] })).toBeTruthy();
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
    expect(APP_ADMIN_ROUTES.length).toBeGreaterThanOrEqual(20);
    const paths = allItems.filter((i) => isNavItemVisible(i, () => true)).map((i) => i.path);
    // Only the Learner Ops approvals entry may share a path (it reuses /admin/approvals).
    expect(paths.length - new Set(paths).size).toBe(1);
    for (const p of paths) expect(APP_ADMIN_ROUTES).toContain(p);
    // and every route is in the menu. Routes with a :param (a cohort, a program's deck settings) are
    // reached from their list page, not from the menu, so they are skipped.
    for (const r of APP_ADMIN_ROUTES.filter((x) => !x.includes(':'))) expect(paths).toContain(r);
  });

  it('has English and Arabic text for every key', () => {
    const keys = [
      'label', 'menu', 'product', 'environment', 'loading', 'error', 'retry',
      'env.production', 'env.staging', 'env.development',
      ...ADMIN_NAV_GROUPS.map((g) => `groups.${g.key}`),
    ];
    for (const k of keys) {
      expect(typeof lookup(en, `adminNav.${k}`), `en ${k}`).toBe('string');
      expect(typeof lookup(ar, `adminNav.${k}`), `ar ${k}`).toBe('string');
    }
    for (const i of allItems) {
      expect(typeof lookup(merged.en, NAV_ITEM_KEYS[i.labelKey]), `en item ${i.labelKey}`).toBe('string');
      expect(typeof lookup(merged.ar, NAV_ITEM_KEYS[i.labelKey]), `ar item ${i.labelKey}`).toBe('string');
    }
  });
});

describe('resolveAdminEnv', () => {
  it('prefers VITE_APP_ENV and falls back to mode', () => {
    expect(resolveAdminEnv('staging', 'production')).toBe('staging');
    expect(resolveAdminEnv(undefined, 'production')).toBe('production');
    expect(resolveAdminEnv(undefined, 'test')).toBe('development');
    expect(resolveAdminEnv(undefined, 'preview')).toBe('production');
  });
});
