import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import appSource from '@/App.tsx?raw';
import AdminNav from '@/components/admin/AdminNav';
import { ADMIN_NAV_GROUPS, isNavItemVisible } from './navConfig';
import { ADMIN_ICONS } from './icons';
import { NAV_STATE_KEY } from './useCollapsedGroups';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false }),
}));
const flagState = vi.hoisted(() => ({ on: [] as string[] }));
vi.mock('@/api/admin', () => ({
  adminApi: {
    modules: () => Promise.resolve({ data: { modules: [] } }),
    featureFlags: {
      list: () =>
        Promise.resolve({ data: { modules: flagState.on.map((key) => ({ key, enabled: true })), note: '' } }),
    },
  },
}));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

// Param routes (with ':') are detail pages reached from their parent page, not nav entries.
const APP_ADMIN_ROUTES = [...appSource.matchAll(/path="(\/admin[^"]*)"/g)].map((m) => m[1]).filter((p) => !p.includes(':'));
// Items that can be rendered (not flag-gated, or flag-gated with a route). The rest wait for a later PR.
const paths = ADMIN_NAV_GROUPS.flatMap((g) => g.items.filter((i) => isNavItemVisible(i, () => true)).map((i) => i.path));

function renderNav(path = '/admin/courses') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AdminNav />
    </MemoryRouter>,
  );
}

describe('admin nav config', () => {
  it('has the eight groups in order', () => {
    expect(ADMIN_NAV_GROUPS.map((g) => g.key)).toEqual([
      'overview', 'learningContent', 'usersAccess', 'learnerOps', 'commerce', 'ai', 'operations', 'settings',
    ]);
  });

  it('lists every /admin route of App.tsx (the Learner Ops approvals entry reuses /admin/approvals)', () => {
    expect(APP_ADMIN_ROUTES.length).toBeGreaterThanOrEqual(20);
    expect([...new Set(paths)].sort()).toEqual([...APP_ADMIN_ROUTES].sort());
    expect(paths.length - new Set(paths).size).toBe(1);
  });

  it('gives every Learner Ops entry its own flag, and only entries with a route are ready', () => {
    const ops = ADMIN_NAV_GROUPS.find((g) => g.key === 'learnerOps')!;
    expect(ops.items.map((i) => i.labelKey)).toEqual([
      'opsLive', 'opsLearner360', 'opsSegments', 'opsMailboxes', 'opsAutomations', 'opsInbox', 'opsApprovals', 'opsPeopleImport', 'opsCampaigns', 'opsFunnels',
    ]);
    const flags = ops.items.map((i) => i.flag);
    expect(flags.every(Boolean)).toBe(true);
    // Funnels (WG-6) reads the same C2 endpoints as Segments, so the two share OPS_SEGMENTS_ENABLED. No other flag repeats.
    expect(new Set(flags).size).toBe(flags.length - 1);
    expect(flags.filter((f) => f === 'OPS_SEGMENTS_ENABLED')).toHaveLength(2);
    for (const i of ops.items) {
      expect(Boolean(i.routeReady)).toBe(APP_ADMIN_ROUTES.includes(i.path));
    }
  });

  it('has an icon for every item', () => {
    for (const g of ADMIN_NAV_GROUPS) for (const i of g.items) expect(ADMIN_ICONS[i.icon]).toBeTruthy();
  });

  it('has the same new keys in English and Arabic', () => {
    const enNav = en.adminNav as unknown as Record<string, Record<string, string>>;
    const arNav = ar.adminNav as unknown as Record<string, Record<string, string>>;
    expect(Object.keys(arNav.groups).sort()).toEqual(Object.keys(enNav.groups).sort());
    expect(Object.keys(arNav.items).sort()).toEqual(Object.keys(enNav.items).sort());
    for (const g of ADMIN_NAV_GROUPS) {
      expect(enNav.groups[g.key]).toBeTruthy();
      expect(arNav.groups[g.key]).toBeTruthy();
    }
  });
});

describe('grouped sidebar', () => {
  beforeEach(() => {
    window.localStorage.clear();
    flagState.on = [];
  });

  it('hides Learner Ops entries while their flags are off', async () => {
    renderNav();
    await new Promise((r) => setTimeout(r, 0));
    const nav = screen.getByRole('navigation');
    expect(within(nav).queryByRole('link', { name: 'adminNav.items.opsLive' })).toBeNull();
    expect(within(nav).queryByRole('link', { name: 'adminNav.items.opsPeopleImport' })).toBeNull();
    expect(screen.queryByRole('button', { name: 'adminNav.groups.learnerOps' })).toBeNull();
  });

  it('shows only the Learner Ops entries whose flag is on', async () => {
    flagState.on = ['ops_approvals_enabled', 'OPS_LIVE_TRACKING_ENABLED'];
    renderNav();
    const nav = screen.getByRole('navigation');
    expect(await within(nav).findByRole('link', { name: 'adminNav.items.opsApprovals' })).toBeTruthy();
    // Live now has a page (RQ-001) and its flag is on, so it shows. Entries without a page stay hidden.
    expect(within(nav).getByRole('link', { name: 'adminNav.items.opsLive' }).getAttribute('href')).toBe('/admin/ops/live');
    expect(within(nav).queryByRole('link', { name: 'adminNav.items.opsSegments' })).toBeNull();
  });

  it('shows the Campaigns link when ops_campaigns_enabled is in the flag list', async () => {
    flagState.on = ['ops_campaigns_enabled'];
    renderNav();
    const nav = screen.getByRole('navigation');
    expect((await within(nav).findByRole('link', { name: 'adminNav.items.opsCampaigns' })).getAttribute('href')).toBe('/admin/ops/campaigns');
  });

  it('hides the Campaigns link when the flag is absent from the list', async () => {
    flagState.on = ['ops_approvals_enabled'];
    renderNav();
    const nav = screen.getByRole('navigation');
    await within(nav).findByRole('link', { name: 'adminNav.items.opsApprovals' });
    expect(within(nav).queryByRole('link', { name: 'adminNav.items.opsCampaigns' })).toBeNull();
  });

  it('renders every group and marks the active item', () => {
    renderNav('/admin/courses');
    for (const g of ADMIN_NAV_GROUPS.filter((x) => x.key !== 'learnerOps')) {
      expect(screen.getByRole('button', { name: `adminNav.groups.${g.key}` })).toBeTruthy();
    }
    const current = screen.getAllByRole('link').filter((l) => l.getAttribute('aria-current') === 'page');
    expect(current.map((l) => l.getAttribute('href'))).toEqual(['/admin/courses']);
  });

  it('collapses a group and remembers it in localStorage', () => {
    const { unmount } = renderNav();
    const btn = screen.getByRole('button', { name: 'adminNav.groups.commerce' });
    expect(btn.getAttribute('aria-expanded')).toBe('true');
    fireEvent.click(btn);
    expect(btn.getAttribute('aria-expanded')).toBe('false');
    expect(JSON.parse(window.localStorage.getItem(NAV_STATE_KEY) || '[]')).toEqual(['commerce']);
    unmount();
    renderNav();
    expect(screen.getByRole('button', { name: 'adminNav.groups.commerce' }).getAttribute('aria-expanded')).toBe('false');
    const nav = screen.getByRole('navigation');
    expect(within(nav).queryByRole('link', { name: 'adminNav.items.finance' })).toBeNull();
  });
});
