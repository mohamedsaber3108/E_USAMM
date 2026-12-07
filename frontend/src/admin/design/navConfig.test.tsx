import { describe, it, expect, vi, beforeEach } from 'vitest';
import { render, screen, fireEvent, within } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import en from '@/i18n/en.json';
import ar from '@/i18n/ar.json';
import appSource from '@/App.tsx?raw';
import AdminNav from '@/components/admin/AdminNav';
import { ADMIN_NAV_GROUPS } from './navConfig';
import { ADMIN_ICONS } from './icons';
import { NAV_STATE_KEY } from './useCollapsedGroups';

vi.mock('@/contexts/AuthContext', () => ({
  useAuth: () => ({ user: { is_staff: true, is_superuser: false }, isLoading: false }),
}));
vi.mock('@/api/admin', () => ({ adminApi: { modules: () => Promise.resolve({ data: { modules: [] } }) } }));
vi.mock('react-i18next', () => ({
  useTranslation: () => ({ t: (key: string) => key, i18n: { language: 'en' } }),
}));

const APP_ADMIN_ROUTES = [...appSource.matchAll(/path="(\/admin[^"]*)"/g)].map((m) => m[1]);
const paths = ADMIN_NAV_GROUPS.flatMap((g) => g.items.map((i) => i.path));

function renderNav(path = '/admin/courses') {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AdminNav />
    </MemoryRouter>,
  );
}

describe('admin nav config', () => {
  it('has the seven groups in order', () => {
    expect(ADMIN_NAV_GROUPS.map((g) => g.key)).toEqual([
      'overview', 'learningContent', 'usersAccess', 'commerce', 'ai', 'operations', 'settings',
    ]);
  });

  it('lists every /admin route of App.tsx exactly once', () => {
    expect(APP_ADMIN_ROUTES.length).toBeGreaterThanOrEqual(20);
    expect([...paths].sort()).toEqual([...APP_ADMIN_ROUTES].sort());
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
  beforeEach(() => window.localStorage.clear());

  it('renders every group and marks the active item', () => {
    renderNav('/admin/courses');
    for (const g of ADMIN_NAV_GROUPS) {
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
