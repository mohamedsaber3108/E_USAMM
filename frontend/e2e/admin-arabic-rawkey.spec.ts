import { test, isAdminRole } from './fixtures';
import { expectArabicPage } from './helpers/arabicCheck';

/**
 * Raw-key smoke for the admin area in Arabic (AR1). Needs E2E_SUPER_ADMIN_EMAIL / _PASSWORD.
 * CLOSE-n extends ADMIN_ROUTES with the routes of its wave. Not run in AR1 (spec file only).
 */
export const ADMIN_ROUTES = ['/admin', '/admin/users', '/admin/courses', '/admin/audit-log'];

for (const route of ADMIN_ROUTES) {
  test(`admin ${route} shows no raw key and no English in Arabic`, async ({ page, loginAs }) => {
    test.skip(!isAdminRole('SUPER_ADMIN') || !process.env.E2E_SUPER_ADMIN_EMAIL, 'no admin credentials in env');
    await loginAs('SUPER_ADMIN');
    await expectArabicPage(page, route);
  });
}
