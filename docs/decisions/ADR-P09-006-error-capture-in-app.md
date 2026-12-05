# ADR-P09-006: Error capture, in-app first

Status: proposed (default taken, owner may change). Date: 2026-12-05.

## Context
P09 A3 asks for backend and frontend error capture with grouping, and allows GlitchTip later. Today there is none: production logs go to the console only, and the frontend `ErrorBoundary` calls `console.error`. The error message is also shown to the user.

## Options
1. Sentry cloud. Fast, but sends stack data to a third party and costs money at volume. Owner approval needed.
2. Self-hosted GlitchTip. Another service on a full, small host.
3. In-app `ErrorEvent` model, ingest endpoint and admin list.

## Decision
Option 3. Data kept: fingerprint, route (no query string), release, request id, scrubbed stack, count, first and last seen, a hashed user id. Never kept: tokens, cookies, request bodies, emails. The Sentry SDK is not added. If the owner later picks option 1 or 2, the model stays as a local mirror and the SDK is added behind a setting with an entry in `DEPENDENCIES.md`.

## Consequences
- Needs one additive migration and one public throttled endpoint (abuse risk: body cap 8 KB, 30 per hour per client, same-origin only on the browser side).
- No performance tracing. Only errors.
