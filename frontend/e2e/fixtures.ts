import { test as base, expect, type Page } from '@playwright/test';

export const ROLES = ['FREE', 'PLUS', 'PRO', 'ORG', 'SUPER_ADMIN'] as const;
export type Role = (typeof ROLES)[number];
export const LANGS = ['en', 'ar'] as const;
export type Lang = (typeof LANGS)[number];

/** Credentials come only from env vars E2E_<ROLE>_EMAIL / E2E_<ROLE>_PASSWORD. Never hard-code. */
export function creds(role: Role): { email: string; password: string } | null {
  const email = process.env[`E2E_${role}_EMAIL`];
  const password = process.env[`E2E_${role}_PASSWORD`];
  return email && password ? { email, password } : null;
}

export function isAdminRole(role: Role): boolean {
  return role === 'SUPER_ADMIN';
}

/** The app reads its language from localStorage (i18next). It does not read ?lang=. */
export async function setLang(page: Page, lang: Lang) {
  await page.addInitScript((l) => {
    window.localStorage.setItem('i18nextLng', l);
  }, lang);
}

/** Open a path in a language; adds ?lang= too, so it works if the app starts to read it. */
export async function open(page: Page, path: string, lang: Lang) {
  await setLang(page, lang);
  const sep = path.includes('?') ? '&' : '?';
  const res = await page.goto(lang === 'ar' ? `${path}${sep}lang=ar` : path);
  await page.waitForLoadState('domcontentloaded');
  return res;
}

export async function expectDir(page: Page, lang: Lang) {
  await expect(page.locator('html')).toHaveAttribute('dir', lang === 'ar' ? 'rtl' : 'ltr');
}

/** Log in through the real login form (cookie auth). Read-only: it creates a session, nothing else. */
export async function login(page: Page, role: Role) {
  const c = creds(role);
  if (!c) throw new Error(`E2E_${role}_EMAIL / E2E_${role}_PASSWORD not set`);
  await page.goto('/login');
  await page.locator('#email').fill(c.email);
  await page.locator('#password').fill(c.password);
  await page.locator('button[type="submit"]').click();
  await expect(page).not.toHaveURL(/\/login(\?|$)/, { timeout: 20_000 });
}

/** Fixture: `asRole` is a page already logged in. Specs call test.skip when the role has no env vars. */
export const test = base.extend<{ loginAs: (role: Role) => Promise<Page> }>({
  loginAs: async ({ page }, use) => {
    await use(async (role: Role) => {
      await login(page, role);
      return page;
    });
  },
});

export { expect };
