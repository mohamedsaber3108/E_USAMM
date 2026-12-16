import { test, isAdminRole } from './fixtures';
import { expectArabicPage } from './helpers/arabicCheck';

/**
 * Raw-key smoke for the admin area in Arabic (AR1). Needs E2E_SUPER_ADMIN_EMAIL / _PASSWORD.
 * CLOSE-n extends ADMIN_ROUTES with the routes of its wave. Not run in AR1 (spec file only).
 * CLOSE-1 adds the W1 admin routes (programs, certificates, cohorts, masar, notifications, bundles).
 * Routes with :id need a seeded row, so the cohort and deck-settings pages are covered by their own specs.
 */
export const ADMIN_ROUTES = [
  '/admin', '/admin/users', '/admin/courses', '/admin/audit-log',
  '/admin/programs', '/admin/programs/certificates', '/admin/programs/certificates/overview',
  '/admin/programs/masar', '/admin/programs/cohorts', '/admin/notifications', '/admin/bundles',
];

for (const route of ADMIN_ROUTES) {
  test(`admin ${route} shows no raw key and no English in Arabic`, async ({ page, loginAs }) => {
    test.skip(!isAdminRole('SUPER_ADMIN') || !process.env.E2E_SUPER_ADMIN_EMAIL, 'no admin credentials in env');
    await loginAs('SUPER_ADMIN');
    await expectArabicPage(page, route);
  });
}
