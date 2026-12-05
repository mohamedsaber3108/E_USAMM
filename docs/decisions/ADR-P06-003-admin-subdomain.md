# ADR-P06-003: Admin on a separate subdomain?

Status: proposed. Decision for now: keep `/admin/*` on the main host.

## Context
Pack Decision A4: a hidden URL is not security. Today the React admin lives under `/admin/*`
(`frontend/src/App.tsx`) and calls the same API host.

## Options
1. Same host, path prefix. No change to cookies or CORS.
2. Subdomain such as `admin.<domain>`.

## What option 2 would change
- nginx: new server block, TLS cert, separate rate limits and IP allow-list possible.
- Cookies: session and CSRF cookies are host-scoped unless `Domain=` is set. Keep them host-only so
  learner cookies are not sent to admin and the reverse.
- CSRF and CORS: add the admin origin to `CSRF_TRUSTED_ORIGINS` and CORS allow-list.
- Frontend: second build or host-based routing; auth redirects change.
- Benefit: XSS in learner pages cannot read admin cookies; easier network controls.

## Decision
Option 1 now. Revisit after MFA and permissions ship. Make the admin API prefix configurable
by env (pack A4) so a move stays cheap.

## Consequences
Risk stays that a learner-page XSS runs on the admin origin. MFA and step-up limit the damage.
