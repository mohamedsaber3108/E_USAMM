# E2E role matrix (Playwright)

Read-only checks of the live site for five roles and two languages (EN, AR).

Install once: `npm --prefix frontend install` then `npx playwright install chromium`.

Run: `npm --prefix frontend run e2e`

## Env vars

- `E2E_BASE_URL` (default `https://edu.usamif.com`)
- For each role in FREE, PLUS, PRO, ORG, SUPER_ADMIN: `E2E_<ROLE>_EMAIL` and `E2E_<ROLE>_PASSWORD`

A role with unset vars is skipped. Never commit these values.

## Files

- `public.spec.ts`: anonymous visitor, EN and AR, pages load, dir is right, protected pages go to login, admin API is refused.
- `roles.spec.ts`: per role, signed-in pages, `/learn`, certificate verify, admin pages (open for SUPER_ADMIN, Access Denied for the rest), admin API (200 vs 401/403).
- `fixtures.ts`: env credentials, login through the form, language helper.

## Notes

- The app picks its language from localStorage (`i18nextLng`), not from `?lang=`. The helper sets both.
- Tests only load pages and send GET requests. Nothing is created, posted or published.
- Vitest ignores this folder.
