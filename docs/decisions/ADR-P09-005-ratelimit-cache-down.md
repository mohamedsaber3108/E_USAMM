# ADR-P09-005: rate limits when the shared cache (Redis) is down

Status: revised 2026-12-05 after the PR 139 review (Security finding 1 and 2).

## Original decision (option 1)
Every limiter fails OPEN when the cache raises. One warning per minute.

## Reviewer decision (2026-12-05), overrules option 1 for auth and AI routes
| Route class | Cache down |
| --- | --- |
| Login, token refresh, register, resend, forgot and reset password, email verify | Local per-process counter. Login-style routes: 5 per IP and 5 per account in 15 minutes. Routes with no account key: the route's own rate, per IP. |
| MFA verify (and staff login, if it ever gets its own route) | Fail CLOSED: HTTP 503 with Retry-After: 60. |
| AI routes (`/api/v1/ai-coach/`, `/api/v1/workspace/`, `/api/v1/admin/chat/`, `/api/v1/ai/`) | Local counter with the ai_coach limit (50 per hour) because of cost. |
| Everything else | Fail open, as before. |

Today staff sign in through the same login route as other users, so there is no separate staff login to close.

## Errors caught
Only `redis.exceptions.RedisError`, `ConnectionError` and `TimeoutError`. Any other exception (bad key, bad rate string) is a bug and propagates.

## Logging
ERROR on auth routes, WARNING elsewhere, each at most once a minute, with no client data. One INFO "recovered" line when the cache works again.

## Limits of the local counter
It is per process, so the effective limit is multiplied by the number of workers. It resets on restart. It counts attempts, not only failures.

Owner sign-off: not needed for the reviewer decision; the owner may still choose option 1 again by setting `on_cache_down` back to "open".
