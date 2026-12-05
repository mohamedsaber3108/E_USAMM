# ADR-P09-005: Rate limiter when Redis is down

Status: proposed (default taken, owner may change). Date: 2026-12-05. Closes P00 F-10 once built.

## Context
`RateLimiter` in `backend/middleware/rate_limit_middleware.py` calls `cache.get`, `cache.set` and `cache.incr` with no error handling. `CACHES` uses Django `RedisCache` (`base.py:764-769`). The middleware covers login, register, password reset, AI, notifications and gamification paths. If Redis is down the cache call raises, so by reading the code those requests return HTTP 500. This was not run.

## Options
1. Fail-open: let the request through, log a warning. Login keeps working; brute-force limits are off while Redis is down.
2. Fail-closed: return 429 or 503. Safe against brute force, but nobody can sign in during a Redis outage.
3. Mixed: fail-open for general limits, fail-closed for a short list (password reset, register).

## Decision
Option 1 for all limiters in slice 1, with one warning per minute and the `cache` status already shown on the health page. The DRF throttles (`api.core.throttles`) share the same cache and need the same check; plan T3 reads them and applies the same rule or records why not.

## Consequences
- During a Redis outage there is no brute-force limit. Password hashing cost and the staff session limits remain.
- A test with the cache patched to raise protects the rule.
- Revisit with option 3 when MFA is enforced for admins.
