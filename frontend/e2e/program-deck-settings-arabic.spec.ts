import { test, expect, creds, open } from './fixtures';
// Exists only after AR1 merges (e2e/helpers/arabicCheck.ts). Written, not run, in the E1 build.
import { expectArabicPage } from './helpers/arabicCheck';

// E1: the program deck settings page in Arabic: right to left, no raw i18n key, no English run.
// Needs a super admin (E2E_SUPER_ADMIN_*) and a program id (E2E_PROGRAM_ID). Skips otherwise.
const programId = process.env.E2E_PROGRAM_ID;

test.describe('E1 program deck settings (Arabic)', () => {
  test.skip(!creds('SUPER_ADMIN') || !programId, 'needs E2E_SUPER_ADMIN_* and E2E_PROGRAM_ID');

  test('page is Arabic and right to left', async ({ page, loginAs }) => {
    await loginAs('SUPER_ADMIN');
    await open(page, `/admin/programs/${programId}/deck-settings`, 'ar');
    await expect(page.getByTestId('e1-page')).toHaveAttribute('dir', 'rtl');
    await expectArabicPage(page);
  });
});
