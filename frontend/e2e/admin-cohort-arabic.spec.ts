import { test, isAdminRole } from './fixtures';
import { expectArabicPage } from './helpers/arabicCheck';

/**
 * Arabic check for the cohort admin page (B3, wire 8): RTL, no raw key, no English default.
 * Needs E2E_SUPER_ADMIN_EMAIL / _PASSWORD and a cohort. E2E_COHORT_PATH defaults to program 1, cohort 1.
 * Written in B3, not run there.
 */
const COHORT_PATH = process.env.E2E_COHORT_PATH || '/admin/programs/1/cohorts/1';

test('admin cohort page shows no raw key and no English in Arabic', async ({ page, loginAs }) => {
  test.skip(!isAdminRole('SUPER_ADMIN') || !process.env.E2E_SUPER_ADMIN_EMAIL, 'no admin credentials in env');
  await loginAs('SUPER_ADMIN');
  await expectArabicPage(page, COHORT_PATH);
});
