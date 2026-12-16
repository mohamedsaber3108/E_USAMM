import { describe, it, expect, vi, beforeEach, afterEach } from 'vitest';
import { render, screen } from '@testing-library/react';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import i18n from '@/i18n';
import AdminLayout from './AdminLayout';
import { ADMIN_NAV_GROUPS } from '@/admin/design/navConfig';
import { NAV_GROUP_KEYS, NAV_ITEM_KEYS, ENV_HELP_KEYS, ENV_LABEL_KEYS } from '@/admin/design/navKeys';
import sideEn from '@/i18n/modules/ar4.en.json';
import sideAr from '@/i18n/modules/ar4.ar.json';

let mockAuth: { user: { is_staff: boolean; is_superuser: boolean } | null; isAuthenticated: boolean; isLoading: boolean };

vi.mock('@/contexts/AuthContext', () => ({ useAuth: () => mockAuth }));
vi.mock('@/api/client', () => ({ default: { patch: () => Promise.resolve({}) } }));
vi.mock('@/api/admin', () => ({ adminApi: { modules: () => Promise.resolve({ data: { modules: [] } }) } }));

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <Routes>
        <Route element={<AdminLayout />}>
          <Route path="/admin" element={<p>page</p>} />
        </Route>
      </Routes>
    </MemoryRouter>,
  );
}

const leafKeys = (o: Record<string, unknown>, p = ''): string[] =>
  Object.entries(o).flatMap(([k, v]) =>
    v && typeof v === 'object' ? leafKeys(v as Record<string, unknown>, `${p}${k}.`) : [`${p}${k}`],
  );

beforeEach(() => {
  mockAuth = { user: { is_staff: true, is_superuser: false }, isAuthenticated: true, isLoading: false };
});
afterEach(async () => {
  await i18n.changeLanguage('en');
});

describe('AR4 admin shell', () => {
  it('renders in Arabic with dir=rtl, translated labels and no raw keys', async () => {
    await i18n.changeLanguage('ar');
    const { container } = renderAt('/admin');
    expect(document.documentElement.dir).toBe('rtl');
    expect(screen.getByRole('navigation', { name: 'قائمة الإدارة' })).toBeTruthy();
    expect(screen.getByRole('link', { name: 'لوحة التحكم' })).toBeTruthy();
    expect(screen.getByRole('region', { name: 'البيئة' })).toBeTruthy();
    expect(screen.queryByText('Dashboard')).toBeNull();
    expect(container.textContent).not.toMatch(/adminNav\.|adminShell\.|adminPalette\./);
  });

  it('renders in English with dir=ltr and no raw keys', async () => {
    await i18n.changeLanguage('en');
    const { container } = renderAt('/admin');
    expect(document.documentElement.dir).toBe('ltr');
    expect(screen.getByRole('link', { name: 'Dashboard' })).toBeTruthy();
    expect(container.textContent).not.toMatch(/adminNav\.|adminShell\.|adminPalette\./);
  });

  it('shows the environment help in the current language', async () => {
    await i18n.changeLanguage('ar');
    renderAt('/admin');
    const env = screen.getByRole('region', { name: 'البيئة' });
    expect(env.getAttribute('title')).toMatch(/[\u0600-\u06FF]/);
  });

  it('flips the back arrow of the access denied screen in Arabic only', async () => {
    mockAuth = { user: { is_staff: false, is_superuser: false }, isAuthenticated: true, isLoading: false };
    await i18n.changeLanguage('ar');
    const ar = renderAt('/admin');
    expect(screen.getByText('الوصول مرفوض')).toBeTruthy();
    expect(ar.container.querySelector('a[href="/dashboard"] svg')!.getAttribute('class')).toContain('-scale-x-100');
    ar.unmount();
    await i18n.changeLanguage('en');
    const en = renderAt('/admin');
    expect(en.container.querySelector('a[href="/dashboard"] svg')!.getAttribute('class')).not.toContain('-scale-x-100');
  });

  it('has a static key for every nav group, item and environment, in EN and AR', () => {
    const keys = [
      ...ADMIN_NAV_GROUPS.map((g) => NAV_GROUP_KEYS[g.key]),
      ...ADMIN_NAV_GROUPS.flatMap((g) => g.items.map((i) => NAV_ITEM_KEYS[i.labelKey])),
      ...Object.values(ENV_LABEL_KEYS),
      ...Object.values(ENV_HELP_KEYS),
    ];
    for (const k of keys) {
      expect(k, 'missing static key').toBeTruthy();
      expect(i18n.exists(k, { lng: 'en' }), `en ${k}`).toBe(true);
      expect(i18n.exists(k, { lng: 'ar' }), `ar ${k}`).toBe(true);
    }
  });

  it('side files have the same keys and the Arabic has Arabic letters', () => {
    const en = leafKeys(sideEn).sort();
    expect(leafKeys(sideAr).sort()).toEqual(en);
    const flat = JSON.stringify(sideAr);
    expect(flat).toMatch(/[\u0600-\u06FF]/);
    expect(en.length).toBeGreaterThan(0);
  });
});
