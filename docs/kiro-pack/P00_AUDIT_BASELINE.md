# P00 — Audit Baseline (run BEFORE P01/P06, then as a gate before every release)

Send with `01_GLOBAL_RULES.md` + `AUDIT.md` (the generic audit manual in this pack).
`AUDIT.md` is the method. This file adapts it to E-USAM and decides profiles, scope and priorities. If the two conflict: `AUDIT.md §0/§0.1` (safety) wins, then this file, then `01_GLOBAL_RULES.md`.

## Why first
The platform has never had a full code/security/functional audit. Building P01–P11 on unknown defects multiplies risk. P00 produces a findings baseline; **P0/P1 findings are fixed before P01 starts**; P2/P3 are scheduled into the phases.

## 1. Profile & scope decisions
| Run | Profile (AUDIT.md §2.3) | Target | When |
|---|---|---|---|
| P00-a | **Code-only** (phases 1–3, 11) | local repo `M:\E-USAM` | now, no environment needed |
| P00-b | **Standard** (1–7 incl. limits, 10, 11) | **local docker-compose or staging only** | after owner provides test accounts |
| P00-c | **Deep** (adds active ZAP/Nuclei, load) | staging only, with written approval in `scope.yml` | before first public release of P01–P07 |
| Release-gate | Appendix B gate | staging | before every production deploy (feeds P12) |

- `edu.usamif.com` is **PRODUCTION → read-only**: passive checks only (headers, TLS via testssl, public-page smoke, link check, Lighthouse). No active scans, no load, no writes, no login with real users.
- `allowed_hosts`: `localhost`, the staging host the owner names. Never Mastercard/bank hosts, AWS Bedrock, Gmail/SES, CDNs.
- Prefilled scope: `docs/audit/scope.yml` (template below). Kiro must STOP and ask for anything null.

```yaml
project: {name: E-USAM, commit: <detect>, branch: <detect>}
environment: {base_url: null, kind: null, database_url_env: DATABASE_URL}
authorization:
  owner_confirmed: false
  allowed_hosts: [localhost, 127.0.0.1]
  allow_active_security_scan: false
  allow_load_test: false
  allow_large_scale_load: false
  allow_destructive_db_tests: false
  allow_chaos_injection: false
  max_requests_per_second: 5
  stop_on_error_rate_percent: 5
test_accounts: []   # owner supplies: 2 learners (same role, IDOR), 1 instructor, 1 content manager, 1 finance, 1 super admin; passwords in env vars only
plan_tiers: []      # free / paid course / bundle / subscription if any
capacity_target: {concurrent_users: null, generator: single}
exclusions: [payment provider hosts, AWS endpoints, Gmail/SES, third-party sites]
```

## 2. Stack-specific tool chain (overrides the generic "pick by language")
**Backend (Python/Django)** — required: `python manage.py check --deploy` (prod settings), `makemigrations --check --dry-run`, Ruff, Bandit, Semgrep (`p/django`, `p/python`, `p/owasp-top-ten`), `pip-audit` + OSV-Scanner on `uv.lock`, mypy (report-only), pytest with coverage.
**Frontend (React/Vite/TS)** — required: `tsc --noEmit`, ESLint, vitest, `npm run build`, Knip, depcheck, Madge (circular), jscpd, source-map-explorer, size budget, i18n key completeness (EN/AR) script.
**Repo/supply chain** — required: Gitleaks + TruffleHog over **full git history** (earlier sessions ran `git add .`; `gmail_credentials.json`, AWS keys, `.env` values may exist in history even if now ignored — report location only + "rotate"), Trivy fs, Syft SBOM, Hadolint (`backend/Dockerfile`), actionlint + zizmor (`.github/workflows/ci.yml`), Checkov on docker-compose.
**API** — required: Schemathesis against the drf-spectacular schema (`/api/v1/schema/` or the configured path) at ≤5 req/s on local/staging.
**Browser** — required: Playwright authenticated traversal per role (AUDIT §6.0) on local/staging; axe-core + Lighthouse CI + linkinator.
**DB** — Testcontainers PostgreSQL for migration tests: fresh migrate from zero, upgrade from production-shaped data (anonymized dump or seeded 100k rows), `squawk` on generated SQL (`sqlmigrate`).
**Load** — k6 staged profile up to "Normal" only until owner provides real traffic numbers.

## 3. E-USAM priority checks (walk these explicitly, in addition to AUDIT §12)
1. **Payments** (`backend/api/payments/`): price computed server-side; `amount_minor` integer math; idempotency key honored; webhook signature/replay framework; entitlement never granted from client success; `manual` provider can't be abused by a learner to mark paid; `sandbox_fake` impossible in prod settings; promo (`BundlePromotion`) reuse/stack/expiry/race; refunds reverse entitlement; references unique.
2. **AuthZ**: every `/api/v1/admin/*` and admin React page enforced server-side (today `FinancePermission` is declared but unenforced — expected finding); IDOR on enrollments, card progress, certificates (download/verify), orders, simulation sessions, AI workspace history; mass assignment (`is_staff`, `role`, `points`, `progress_percentage`, `is_correct`, `score`) on all serializers.
3. **AI cost & abuse**: Bedrock-calling endpoints (AI coach, AI workspace, simulation AI, course generation, assessment generator) have per-user rate limits + daily token/spend caps server-side; prompt-injection from learner text cannot reach admin tools; no secrets/PII in prompts or `AIUsageLog`.
4. **Rate limiting**: `RateLimitMiddleware` + django-ratelimit keyed on unspoofable identity (check `X-Forwarded-For` handling behind nginx), shared via Redis, behavior when Redis is down (fail-open is a finding), 429 + Retry-After.
5. **Email**: Gmail multi-account rotation — per-user and global send caps, template injection, unsubscribe, no tokens in logs; OAuth refresh tokens stored encrypted (expected finding if plaintext).
6. **Simulations**: LLM-applied `kpi_changes` unbounded (known defect → finding), hard-coded fallback score 12 (finding), session ownership checks, `advance_time` race (double submit).
7. **Certificates**: verification endpoint leaks only minimal public data; certificate IDs not enumerable; PDF generation input sanitized.
8. **i18n/RTL**: raw keys rendered (e.g. `landing.topics.viewAll` seen on production) → automated detector.
9. **Ops**: backups exist and a restore was rehearsed; health endpoint checks DB/Redis/rq; `DEBUG=False`, `ALLOWED_HOSTS`, `SECURE_*` settings, CSP, HSTS; source maps not public; `/admin/`, `/swagger/` exposure policy; robots disallow `/api/` `/admin/`; django-silk not enabled in production.
10. **Legacy cruft**: many one-off scripts in `backend/` root (`create_*.py`, `fix_*.py`, `audit_*.py`, `seed_*.sh`, `db.sqlite3`, `server.log`): classify per AUDIT §5.2 (candidate list only; move to `scripts/legacy/` via reviewed commit, never delete without proof).

## 4. Outputs
- `.audit/` per AUDIT.md (git-ignored) + a committed summary `docs/audit/AUDIT_BASELINE_<date>.md` (no secrets, no raw data).
- Findings triaged P0–P3 (AUDIT §14). P0/P1 become tasks in `docs/audit/REMEDIATION_PLAN.md`; each fix = own branch `audit/fix-<id>`, own regression test.
- `docs/audit/OWNER_CHECKLIST.md` from AUDIT §2.2 with current status (staging, test accounts, backups, monitoring, GitHub protections, secret rotation).

## Gate
Code-only + Standard profiles complete with `coverage.json` showing no silent skips; all P0 fixed and retested; P1 fixed or explicitly accepted by owner; only then start P01/P06.

## Ongoing
- Add AUDIT Appendix B "Per PR" checks into `.github/workflows/ci.yml` during P09.
- Run the Release-gate profile inside P12 for every release.
