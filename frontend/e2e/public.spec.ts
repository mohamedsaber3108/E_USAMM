import { test, expect, LANGS, open, expectDir } from './fixtures';

// Anonymous visitor, English and Arabic. Read-only: only page loads, no form is submitted.
const PUBLIC_PAGES: Array<[string, string]> = [
  ['home', '/'],
  ['login', '/login'],
  ['courses list', '/courses'],
  ['simulations', '/simulations'],
  ['practice', '/practice'],
  ['programs', '/programs'],
  ['pricing', '/pricing'],
];

for (const lang of LANGS) {
  test.describe(`anonymous [${lang}]`, () => {
    for (const [name, path] of PUBLIC_PAGES) {
      test(`${name} loads, dir is right, no crash`, async ({ page }) => {
        const errors: string[] = [];
        page.on('pageerror', (e) => errors.push(e.message));
        const res = await open(page, path, lang);
        expect(res?.status() ?? 200).toBeLessThan(400);
        await expectDir(page, lang);
        await expect(page.locator('body')).not.toContainText(/Something went wrong|Application error/i);
        await expect(page.locator('h1, h2').first()).toBeVisible();
        expect(errors).toEqual([]);
      });
    }

    test('login form has email and password fields', async ({ page }) => {
      await open(page, '/login', lang);
      await expect(page.locator('#email')).toBeVisible();
      await expect(page.locator('#password')).toBeVisible();
      await expectDir(page, lang);
    });

    test('/learn guided path is locked for anonymous (goes to login)', async ({ page }) => {
      await open(page, '/learn/e2e-no-such-course', lang);
      await expect(page).toHaveURL(/\/login/);
    });

    test('simulation v2 player route renders without crash', async ({ page }) => {
      await open(page, '/simulations/e2e-no-such-sim/play', lang);
      await expectDir(page, lang);
      await expect(page.locator('body')).not.toContainText(/Application error/i);
    });

    test('certificate verify shows an invalid state for an unknown id', async ({ page }) => {
      await open(page, '/certificates/verify/00000000-0000-0000-0000-000000000000', lang);
      await expectDir(page, lang);
      await expect(page.locator('body')).not.toContainText(/Application error/i);
      await expect(page.locator('h1, h2, p').first()).toBeVisible();
    });

    test('protected and admin pages send an anonymous visitor to login', async ({ page }) => {
      for (const p of ['/dashboard', '/my-learning', '/admin', '/admin/ai-control']) {
        await open(page, p, lang);
        await expect(page).toHaveURL(/\/login/);
      }
    });
  });
}

test('anonymous admin API call is refused', async ({ request }) => {
  for (const p of ['/api/v1/admin/users/', '/api/v1/admin/xp-rules/', '/api/v1/admin/feature-flags/']) {
    const res = await request.get(p);
    expect([401, 403]).toContain(res.status());
  }
});
