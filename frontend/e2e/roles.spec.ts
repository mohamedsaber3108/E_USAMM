import { test, expect, ROLES, LANGS, creds, isAdminRole, login, open, expectDir } from './fixtures';

// Role matrix. One login per role, then EN and AR pages. A role with no env vars is skipped.
// Read-only: GET page loads and GET API calls. No clicks that create orders, posts or publish.
const SIGNED_IN_PAGES = ['/dashboard', '/my-learning', '/courses', '/simulations', '/practice', '/programs', '/pricing'];
const ADMIN_PAGES: Array<[string, string]> = [
  ['AI Control', '/admin/ai-control'],
  ['Packages', '/admin/packages'],
  ['Practice templates', '/admin/practice-templates'],
  ['Approvals', '/admin/approvals'],
  ['XP rules', '/admin/xp-rules'],
];
const ADMIN_API = ['/api/v1/admin/users/', '/api/v1/admin/xp-rules/', '/api/v1/admin/feature-flags/'];

for (const role of ROLES) {
  test.describe(`role ${role}`, () => {
    test.skip(!creds(role), `E2E_${role}_EMAIL / E2E_${role}_PASSWORD not set`);

    test.beforeEach(async ({ page }) => {
      await login(page, role);
    });

    for (const lang of LANGS) {
      test(`[${lang}] signed-in pages open and keep dir`, async ({ page }) => {
        for (const p of SIGNED_IN_PAGES) {
          await open(page, p, lang);
          await expect(page, `${role} ${p}`).not.toHaveURL(/\/login/);
          await expectDir(page, lang);
          await expect(page.locator('body')).not.toContainText(/Application error/i);
        }
      });

      test(`[${lang}] /learn guided path opens for a signed-in user`, async ({ page }) => {
        await open(page, '/learn/e2e-no-such-course', lang);
        await expect(page).not.toHaveURL(/\/login/); // signed in: not bounced to login (a not-found state is fine)
        await expectDir(page, lang);
      });

      test(`[${lang}] certificate verify page opens`, async ({ page }) => {
        await open(page, '/certificates/verify/00000000-0000-0000-0000-000000000000', lang);
        await expectDir(page, lang);
        await expect(page.locator('body')).not.toContainText(/Application error/i);
      });

      if (isAdminRole(role)) {
        test(`[${lang}] admin dashboard lists the nav entries`, async ({ page }) => {
          await open(page, '/admin', lang);
          await expect(page.locator('body')).not.toContainText(/Access Denied/i);
          for (const [name, href] of ADMIN_PAGES) {
            await expect(page.locator(`a[href="${href}"]`).first(), name).toBeAttached();
          }
        });

        for (const [name, href] of ADMIN_PAGES) {
          test(`[${lang}] admin page ${name} opens`, async ({ page }) => {
            await open(page, href, lang);
            await expect(page).toHaveURL(new RegExp(href));
            await expect(page.locator('body')).not.toContainText(/Access Denied/i);
            await expect(page.locator('h1, h2').first()).toBeVisible();
            await expectDir(page, lang);
          });
        }
      } else {
        for (const [name, href] of ADMIN_PAGES) {
          test(`[${lang}] admin page ${name} is locked`, async ({ page }) => {
            await open(page, href, lang);
            await expect(page.locator('body')).toContainText(/Access Denied|لا تملك|غير مصرح|ممنوع/i);
            await expect(page.locator('h1').first()).toBeVisible();
          });
        }
      }
    }

    // API boundary: this is the real security check, the page gate is only a convenience.
    test('admin API answers by role (read-only GET)', async ({ page }) => {
      for (const p of ADMIN_API) {
        const res = await page.request.get(p);
        if (isAdminRole(role)) expect(res.status(), p).toBe(200);
        else expect([401, 403], p).toContain(res.status());
      }
    });
  });
}
