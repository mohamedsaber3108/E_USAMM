# P09 — Testing Center, Synthetic Monitoring, Security Mentor, Incidents

Send with `01_GLOBAL_RULES.md`. Decision A11. Requires P06.

## PART A — EXECUTE

### A1. Test suites in CI (GitHub Actions already present in `.github/`)
- Backend unit/API tests, frontend `tsc` + vitest + build, i18n key completeness check (EN/AR), migration check, Playwright E2E on staging: signup/login, enroll free course, complete lesson in new player, review queue, simulation v2 run to debrief, checkout with `sandbox_fake`, promo apply, certificate verify, admin login with MFA, role-denied cases.
- Security in CI: Trivy (deps/containers/secrets), Semgrep (Django/React rules), `pip-audit`/`npm audit` triage. Fail on high/critical unless an ADR accepts the risk.

### A2. Synthetic production monitoring (self-hosted, rq-scheduled)
- Playwright runner with a dedicated synthetic account on production: public routes (landing, catalog, course detail, legal), login, open a course lesson, start a simulation, admin health page. Never real payments, never real learner data.
- Checks: HTTP status (404/401/403/429/5xx), console errors, failed assets, API errors, response time; broken-link crawler for internal links; i18n raw-key detector (e.g. strings like `landing.topics.viewAll` rendered on page).
- Results → `ops.TestRun`/`ops.CheckResult`; failures → Issue + admin notification (dedup, severity, first/last seen).

### A3. Error capture
Backend middleware + frontend error boundary/`window.onerror` → `ops.ErrorEvent` (sanitized stack, route, release, correlation id, user pseudonymous id) with grouping fingerprint; dashboard with trends; link to issues. Optional later: GlitchTip (self-hosted) via Sentry SDK.

### A4. Quality & Issues center (admin page)
Issues list (source: synthetic, error capture, user report, test run), severity, status, owner, recurrence, linked runs/releases, "run check now" (rate-limited), known-issue with expiry. Release health per deploy.

### A5. Security mentor (scheduled read-only agent + rules)
- Detection rules over auth logs, audit log, orders, exports, API rate data: failed-login bursts, new admin device, privilege escalation, export spikes, promo brute force, webhook anomalies, unusual API rates, admin config changes, 5xx spikes.
- Runs morning/midday/night + on events; produces digest + alerts with evidence and suggested containment. Allowed automatic actions only via pre-approved policy (e.g. temporarily lock an account after brute force, pause a promo code under attack) with time limit, audit and notification. Everything else requires human action.
- Least-privilege identity; no shell/DB write access.

### A6. Server & infra health
Extend `/admin/system-health`: CPU/mem/disk, DB connections/slow queries, Redis, rq queues (depth, failures, dead jobs), cron last-run, TLS expiry, backup last success + last restore test date, Bedrock latency/errors/cost, email delivery failures.

### A7. Incidents & runbooks
Incident records (severity, timeline, impact, owner, actions, root cause, follow-ups); runbooks in `docs/runbooks/` for payment outage, DB issue, AI provider outage, bad deploy, credential leak.

### Gate
CI blocks a PR with a missing AR key; synthetic run detects a deliberately broken route on staging and notifies; security rule fires on simulated brute force; system health shows queues and backups.

## PART B — THINK & EXTEND
1. Prometheus + Grafana (AGPL, separate) vs in-app metrics — decide for current scale.
2. OWASP ZAP baseline scans against staging on schedule — configure safely.
3. Backup restore drill automation and RPO/RTO proposal for owner approval.
