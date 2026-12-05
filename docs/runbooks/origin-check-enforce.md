# Runbook: origin check (log to enforce)

Code: `backend/middleware/origin_check.py`. Tests: `backend/api/core/tests_origin_check.py`. Finding: F-12 (cookie writes with no CSRF check).

## 0. Take a backup first

This change touches no data, but production is the only stage, so take a database dump first ([BACKUP_RESTORE_DRILL](../ops/BACKUP_RESTORE_DRILL.md)). Also copy the current env file to a dated safe place. Do not paste its content.

Rollback: set `ORIGIN_CHECK_MODE=off` (or back to `log`) in the env file and restart `eusam-backend`. It takes effect on restart. No migration, no data change.

## 1. What it does

- Modes: `log` (default), `enforce`, `off`. Any other value means `log` (`backend/config/settings/base.py`).
- It looks at writes only: POST, PUT, PATCH, DELETE.
- It looks only at requests that carry an auth cookie (the access cookie, the refresh cookie, or the session cookie).
- Allowed origins come from `CSRF_TRUSTED_ORIGINS`. The match is exact. Wildcards are not supported.
- Order of checks: `Origin` header, then `Referer`, then `Sec-Fetch-Site` (`same-origin` or `none` is allowed). A request with none of the three is refused in `enforce`.
- The payment webhook path `/api/v1/payments/webhook/` is exempt. It is signed.
- In `log` mode it writes a warning to the logger `security.origin_check`. The line has the method, the path (no query string), and the origin host, but no cookie.
- In `enforce` mode it also answers 403 with `{"code": "cross_site_refused"}`.

## 2. Before you switch

1. Production is the only stage. Owner to fill: whether a staging copy exists now. The plan's default (staging first) cannot apply without one.
2. Count `security.origin_check` warnings in the backend logs over at least 7 days of normal traffic. Journal: `journalctl -u eusam-backend`. Compose: the logs of `eusam-backend`.
3. Read each distinct `origin_host`. Every host that should work must appear in `CSRF_TRUSTED_ORIGINS`. Add exact origins (scheme and host) and restart.
4. Expected hosts: the site's own origin and any frontend origin the owner names. Owner to fill: the list.
5. Look for `origin_host=absent`. Those are writes with no `Origin`, `Referer` or `Sec-Fetch-Site`. Old browsers, some API clients and the Career server-to-server call may do this. Owner to fill: which non-browser clients send cookie writes.
6. Go ahead only if the warnings are zero, or each one is a known bad request or is fixed.

## 3. Switch

1. Pick a quiet hour. Owner to fill: the window.
2. Set `ORIGIN_CHECK_MODE=enforce` in the env file. Compose model: `.env.production`.
3. Restart `eusam-backend` only.
4. Run `scripts/verify_production.sh`. Its login check posts with no cookie, so it will not trigger the check.
5. By hand in a browser, signed in: save a profile field, enroll in a course, sign out, sign in. Each must work, in English and in Arabic.
6. Watch the logs for 30 minutes. Any `mode=enforce` warning for a real user is a refused write. Roll back (below) if real users are refused.

## 4. Roll back

Set `ORIGIN_CHECK_MODE=log` (watch only) or `off` (fully off). Restart `eusam-backend`. Run `scripts/verify_production.sh`. Write down the log lines that caused it.

## 5. Close

Write down: date, the mode before and after, the warning counts, who approved. The owner makes the switch. This runbook does not give the helper the right to do it.
