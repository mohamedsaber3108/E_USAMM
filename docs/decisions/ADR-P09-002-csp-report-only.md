# ADR-P09-002: CSP starts in report-only mode

Status: accepted (P09-S2-T18). Default taken, owner may change.

## Decision

Every response carries `Content-Security-Policy-Report-Only`. The browser blocks nothing. It posts
violations to `POST /api/v1/ops/csp-report/`, which stores them in `core.CspReport`.

## Parts

| Part | Where |
|---|---|
| Header | `backend/middleware/csp_report_only.py` |
| Settings | `CSP_REPORT_ONLY_ENABLED`, `CSP_REPORT_ONLY_POLICY`, `CSP_REPORT_PATH` in `config/settings/base.py` |
| Endpoint | `backend/api/core/views_csp.py` |
| Storage | `CspReport` (rule, blocked host, page path, disposition, time). Migration `core/0008_cspreport` |

## Endpoint safety

- Anonymous (browsers send reports without sign-in). Listed in `PUBLIC_WRITES` in `tests_public_writes.py`.
- No authentication classes, so cookies are ignored.
- Throttle: 30 per minute per client IP (`DRF_THROTTLE_CSP_REPORT`). Body cap 8 KB. Ceiling 600 stored rows per hour.
- Not stored: IP, user agent, query string, script sample.
- The origin check skips this path, because report posts may have no Origin header.

## Rollback

Set `CSP_REPORT_ONLY_ENABLED=false` and restart. The table stays.

## Next step (not in this change)

Read the stored reports for one clean week, tighten the policy (the `'unsafe-inline'` style rule),
then add an enforcing header in a separate change. Staff list view of reports: later task.

## Metrics stack

See `ADR-P09-001-metrics-stack.md` (already on main). Nothing to add.
