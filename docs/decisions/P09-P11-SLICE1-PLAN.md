# P09 + P11 slice 1: audit, plan and ADR index

Status: plan only (docs). No code, no tests were run for this file.
Base: main `a811d9a`, branch `eusam/docs-p09-p11-plan`.
Sources read: `docs/kiro-pack/01_GLOBAL_RULES.md`, `07_CONSISTENCY_AND_OWNERSHIP.md`, `P09_QUALITY_MONITORING_SECURITY.md`, `P11_UX_DESIGN_SYSTEM_POLISH.md`, `docs/audit/P00_CODE_ONLY_REPORT.md`, `docs/closeout/REMAINING.md`, and the code named in each row.
Method: file reads and grep only. The status docs were not trusted; every row below names the file that shows it.

Labels: REAL = works and is wired. PARTIAL = exists, incomplete or unwired. MISSING = not in code.

## 1. Ownership (from file 07)

- P16 defines the Quality Index and the gates. P09 only shows it. Slice 1 builds no index (P16 is not built; no `KnowledgeAsset` in code).
- P11 owns design tokens and `DESIGN.md`. P17 scene styles read the tokens only.
- P06 owns the permission catalogue, audit log and notification inbox. P09 consumes them.
- P18 §3 owns AI credentials, model routing (`AITaskRoute`) and AI budgets. P09 only reads and displays them (see conflict C1).

## 2. Audit: P09 PART A

| Task | State | Evidence (paths) |
|---|---|---|
| A1 CI test suites | PARTIAL | `.github/workflows/ci.yml` has 3 jobs: backend tests plus `makemigrations --check`, a migration check, and frontend `npm test` plus `tsc --noEmit`. Missing: i18n EN/AR key check, `npm run build`, Playwright, Trivy, Semgrep, pip-audit, npm audit. REMAINING says Actions jobs end with 0 steps on the owner account (TST-04). |
| A1 i18n key check | MISSING | No test compares `frontend/src/i18n/en.json` with `ar.json`. |
| A1 Playwright E2E | MISSING | No `playwright.config.*`, no `@playwright` in `frontend/package.json`. |
| A2 Synthetic monitoring | MISSING | No runner, no `TestRun`/`CheckResult` model. |
| A2 Raw i18n key detector | MISSING | No code found. |
| A3 Error capture | MISSING | `backend/config/settings/production.py` lines 135-168 log to console only. No Sentry SDK in settings. No `ErrorEvent`. Frontend `ErrorBoundary` (`frontend/src/App.tsx:112-141`) only calls `console.error`. No `window.onerror` handler found. |
| A3 Request logging | PARTIAL | `backend/middleware/request_logging.py` logs only when `DEBUG` is true, and it is in `dev.py` middleware only. It reads `X-Request-ID` but nothing sets or returns one. |
| A4 Quality and Issues center | MISSING | No Issue model, no page. |
| A5 Security mentor | MISSING | Inputs exist: `core.AdminAuditLog`, `OriginCheckMiddleware` log line (`security.origin_check` logger). No rules, no digest. No failed-login store was found. |
| A6 Health: DB, Redis, rq | REAL | `backend/api/admin_ai/views_ops.py:163-257` `AdminSystemHealthView` (db, cache, rq queued/failed/workers). Errors hidden from the client (`tests_health_errors.py`). |
| A6 Health: AI probe and AI usage | REAL (backend) | `services/ai_probe.py`, cron every 5 min (`base.py:433-451`), DB-backed daily cap `AIProbeDay`. `services/ai_budget.usage_today`. |
| A6 Health page | **BROKEN** | `frontend/src/pages/AdminSystemHealth.tsx:19-32` reads `health.checks.database/cache/queue`. The API returns `database`, `cache`, `queue` at the top level, with no `checks` key (`views_ops.py:171-178`). The first render with data throws on `health.checks.database`. The queue status `ok` is also not in the badge map, so it shows red. The page also shows no AI probe or usage. |
| A6 Backups | PARTIAL | `AdminBackupStatusView` and `BackupRecord`: dates typed in by a superuser. It runs and checks nothing. |
| A6 CPU/mem/disk, slow queries, dead jobs, cron last-run, TLS expiry, Bedrock cost, email failures | MISSING | Not in `views_ops.py`. |
| A7 Incidents | MISSING | No incident model. |
| A7 Runbooks | MISSING | `docs/runbooks/` does not exist. |
| Gate: CI blocks a missing AR key | MISSING | See A1. |

## 3. Audit: P11 PART A

| Task | State | Evidence (paths) |
|---|---|---|
| A1 Tokens doc `frontend/src/design/TOKENS.md` | MISSING | No `frontend/src/design/`, no `DESIGN.md`. Real tokens exist: CSS variables in `frontend/src/index.css` (`--primary`, `--deep-teal`, light line 27, dark line 91), Tailwind map in `frontend/tailwind.config.ts`, motion tokens in `frontend/src/styles/motion-tokens.css` and `.json` with `frontend/src/lib/motionTokens.ts`. Some colours are hard-coded in the Tailwind config (`accent.orange/purple/emerald`, the `teal` scale). |
| A2 Landing page | PARTIAL | Shipped by earlier PRs (logo, intro). Not re-audited here. LCP is unmeasured. |
| A3 Learner surfaces | PARTIAL | Motion tokens plus `ReducedMotion.test.tsx`, `motion.test.tsx`. New Player, Review and Debrief belong to P01-P05 and are not built. |
| A4 Skip link | REAL | `frontend/src/App.tsx:295` (`common.skipToContent`), `lib/routeFocus.ts` plus test. |
| A4 axe-core checks | MISSING | No `axe-core`, `jest-axe`, `vitest-axe` in `frontend/package.json`. |
| A4 `eslint-plugin-jsx-a11y` | MISSING | Not in `package.json`. Lint is `eslint .` only. |
| A4 Reduced motion | REAL | `index.css:319` media query plus the tests above. |
| A5 RTL direction | REAL | `frontend/src/i18n/index.ts:10-34` sets `dir` and `lang` on `languageChanged`. `index.css:349-505` has RTL rules. |
| A5 Logical classes | MOSTLY REAL | 0 files use `ml-N`/`mr-N`; 39 files use `ms-N`/`me-N`. Only `frontend/src/pages/Bundles.tsx` uses `pl-/pr-/text-left/text-right` among pages. Components were not counted. |
| A5 Screenshot tests EN/AR | MISSING | No Playwright. |
| A6 Performance | PARTIAL | 70 `lazy(` calls in `App.tsx`. `vite.config.ts` has `manualChunks`, a visualizer, `chunkSizeWarningLimit: 1000`. No bundle budget in CI. |
| A7 Empty/error states | PARTIAL | `ErrorBoundary` shows English-only text and the raw `error.message` to the user (`App.tsx:128`). Not in `en.json`/`ar.json`. Other pages were not audited. |
| B1 motion language | PARTIAL | Motion tokens already exist. See ADR-P11-001. |
| B2 onboarding tour | PARTIAL | `frontend/src/lib/onboarding/{engine,steps,resetTour}.ts` plus test exist. See ADR-P11-002. |
| B3 top 15 fixes | MISSING | See ADR-P11-003. |

## 4. Open P00 findings: current state in code

| Finding | State on `a811d9a` | Evidence |
|---|---|---|
| F-02 default throttle | CLOSED | `base.py:212-232` has default throttle classes and rates. `production.py:113-130` sets stricter ones. |
| F-03 AI paths without per-user cap | OPEN, partly softened | `ai_workspace/views.py`, `practice/views.py`, `simulations/views_dynamic.py` do not import `ai_budget`. `services/ai_service.py:552` calls `reserve_call` (global daily cap). Per-user cap only in `ai_coach/views.py` and admin_ai. |
| F-04 one user uses the global budget | OPEN | Same cause as F-03. |
| F-06 hardcoded Bedrock ids | OPEN, detection exists | `ai_service.py:99-162,333,619` hardcode ids. `discover_available_models` and `validate_chains` (`:358-420`) only warn, and only from the `validate_models` command. Routing never prunes an unavailable model. |
| F-07 `PlatformSettings` default model ids | OPEN | `api/core/models.py:135-147`. |
| F-10 limiter with Redis down | OPEN | `CACHES` uses Django `RedisCache` with no exception handling (`base.py:764-769`). `RateLimiter.check_rate_limit` calls `cache.get/set` with no try/except (`rate_limit_middleware.py:76-109`), and the middleware covers `/api/v1/auth/login/`. If Redis is down, the likely result is HTTP 500 on login, not fail-open or fail-closed. This is read from the code, not run. No test for it. |
| F-12 cookie CSRF | OPEN, mitigated in log mode | `REST_AUTH.JWT_AUTH_COOKIE_USE_CSRF: False` (`base.py:246`). `middleware/origin_check.py` plus `api/core/tests_origin_check.py` exist. Default `ORIGIN_CHECK_MODE=log` (`base.py:196`), so nothing is refused yet. |
| F-13 legacy scripts at `backend/` root | OPEN | Not re-counted. `check_bedrock_models.py` and the `audit_*.py` scripts are named in `AGENTS.md`. Moving them needs owner OK. |
| F-08, F-09, F-11, F-14, F-05, F-01 | not P09 or P11 | F-01 is an owner action (rotate key). Others stay with P00 owners. |

Not in the P00 list, found here: the AdminSystemHealth contract bug (section 2, A6).
REMAINING mentions a log scrubber and `AIBudget` check constraints (PR 109) and `ai_credentials.resolve()` (PR 116). Neither is in `a811d9a` (grep found no `scrubber` or `ai_credentials`). They are on other branches.

## 5. Conflicts and overlaps

- C1 F-06/F-07 vs P18 §3. File 07 gives model routing (`AITaskRoute`) to P18. P09 must not build a second registry. P09 adds only a read-only "model gaps" card from the existing `validate_chains`. The fix that prunes routing and blanks the `PlatformSettings` defaults is a P18 task. P18 task 1 (default boto3 credential chain) is on branch `eusam/feat-p18-ai-control`, not in main. Until it lands, `ai_probe.ai_configured()` needs access keys and reports "skipped" on a server with an instance role.
- C2 F-03/F-04 vs P18 §3 (AI budgets). Same rule: P18 builds the per-user cap on the three views. P09 shows usage.
- C3 P16 Quality Index vs P09. P09 monitors it. Not built, so slice 1 leaves a documented hook only (a card that is absent until P16 exists). No fake number.
- C4 P06 owns notifications and audit. P09 issue alerts must call the P06 inbox. Is the P06 inbox in main? `REMAINING` lists ADM-16 admin inbox work elsewhere. Slice 1 therefore stores and shows issues only and sends no notification.
- C5 Workflow files. A commit that changes `.github/workflows/*` cannot be uploaded (no workflow permission). Anything that needs a CI job (Trivy, Semgrep, Playwright, build, bundle budget) is kept as a local gate script plus a note, or runs inside `npm test` / `manage.py test`.
- C6 Two health shapes. Fix on the frontend side only (read the existing top-level keys). Do not rename API keys; other callers may exist (`/admin/health/`). Callers were not enumerated beyond `frontend/src/api/admin.ts:215`.
- C7 New dependencies. `axe-core` (MPL-2.0) and any Playwright need an entry in `docs/decisions/DEPENDENCIES.md` (that file does not exist yet in `docs/decisions/`; create it) and chat-3 reads the lock diff.
- C8 Host RAM. Playwright browsers on this host are heavy. See ADR-P09-004.

## 6. Ordered slice-1 tasks

One task per branch, additive, one PR each. Order matters: T1 first (a real bug), T2 and T3 independent.

| # | Task | Files | Tests | Closes |
|---|---|---|---|---|
| T1 | Fix the System Health page contract. Read top-level keys, map `ok` to the green badge, show AI probe, AI usage and queue fields, add en/ar strings. No API change. | `frontend/src/pages/AdminSystemHealth.tsx`, `frontend/src/i18n/en.json`, `ar.json` | vitest: render with the real response shape (copy of `AdminSystemHealthView` output); queue `ok` is green; page does not throw when `ai_probe` is `never_run`. | P09 A6 (page), part of P09 gate "system health shows queues" |
| T2 | i18n parity test. Compare key sets of `en.json` and `ar.json`; fail with the list of missing keys. Start with a baseline allowlist of today's gaps so it passes, and the list may only shrink. | `frontend/src/i18n/parity.test.ts`, `frontend/src/i18n/parity-baseline.json` | The test itself plus one case that a missing key fails. | P09 A1 i18n gate, P09 gate "CI blocks missing AR key" (runs in the existing `npm test` job, no workflow edit) |
| T3 | Limiter with Redis down. Wrap the cache calls in `RateLimiter` with try/except. Policy (ADR-P09-005): fail-open for general, notification, gamification and AI limits; fail-closed (429) is NOT used for login because it would lock out everyone when Redis is down. Log one warning per minute. Also show cache status in health (already there). | `backend/middleware/rate_limit_middleware.py` | Django test with `cache` patched to raise: login path returns the view response, a warning is logged, no 500. Existing limiter tests still pass. | F-10 |
| T4 | Origin check readiness. Add a management command or a doc step to count `security.origin_check` log lines, then flip `ORIGIN_CHECK_MODE=enforce` on staging first. Slice 1 adds only a test for the "Origin absent, `Sec-Fetch-Site` absent" case and the runbook text. The flip itself is a server setting by the owner. | `backend/api/core/tests_origin_check.py`, `docs/runbooks/origin-check-enforce.md` | Extra test cases for header-absent and refresh-cookie-only requests. | F-12 (after the owner flips the setting) |
| T5 | Request id. New middleware sets `X-Request-ID` (uses the incoming value only if it matches `^[A-Za-z0-9-]{8,64}$`, else a UUID), puts it in a log filter, returns it in the response. Add it to the production log format. Base for error capture. | `backend/middleware/request_id.py` (new), `backend/config/settings/base.py` (MIDDLEWARE, first position), `production.py` (LOGGING) | Test: header echoed, invalid value replaced, appears in the log record. | P09 A3 (correlation id) |
| T6 | Error capture backend. Model `ErrorEvent` in `admin_ai` (fingerprint, route, release, request id, sanitized stack, count, first/last seen, no user data beyond a hashed id). Ingest endpoint `POST /api/v1/ops/client-errors/`: authenticated or anonymous, throttled scope `client_error` (e.g. 30/hour), body cap 8 KB, fields validated, stack text scrubbed of tokens and emails. Staff list endpoint `GET /api/v1/admin/error-events/` with pagination. Additive migration. | `backend/api/admin_ai/models.py`, `migrations/00xx_errorevent.py`, `views_ops.py` or new `views_errors.py`, `urls.py`, `backend/config/settings/base.py` (throttle rate) | Tests: grouping by fingerprint, body cap, scrub, throttle, staff-only list, migration up and down on SQLite and Postgres. | P09 A3 (backend) |
| T7 | Error capture frontend. `ErrorBoundary` and `window.onerror` / `unhandledrejection` post to T6 (rate limit client-side to 5 per minute, same-origin only). Replace the English-only boundary text and the raw `error.message` with an i18n string and the request/route id. | `frontend/src/App.tsx` (or move boundary to `frontend/src/components/ErrorBoundary.tsx`), `frontend/src/lib/errorReporter.ts`, en/ar json | vitest: reporter posts once per fingerprint, drops past the limit, never sends the page URL query string. Boundary renders the translated text in AR. | P09 A3 (frontend), P11 A7 (error state) |
| T8 | Model gaps card. Add `model_gaps` (output of `ModelRouter.validate_chains()` with `force` off, cached 10 min, names only) to the health response and page. Informational; does not change overall status. | `views_ops.py`, `AdminSystemHealth.tsx`, json | Test with `discover_available_models` patched: gap shown; discovery failure shows `unknown`, not "none". | F-06 detection only. Full F-06/F-07 stays with P18 (C1). |
| T9 | Design tokens doc. Write `frontend/src/design/TOKENS.md` and a short `DESIGN.md` index from `index.css`, `tailwind.config.ts`, `motion-tokens.*`. List hard-coded colours that bypass variables (`accent.orange/purple/emerald`, `teal` scale) as known debt. Add a vitest guard that every `--*` custom property in `:root` of `index.css` appears in `TOKENS.md`. | `frontend/src/design/TOKENS.md`, `frontend/src/design/tokens.test.ts` | The guard test. | P11 A1 |
| T10 | Accessibility gate. Add `axe-core` as a dev dependency (ADR-P11-004) and a small helper that runs it in vitest/jsdom on 6 key pages (landing, login, catalog, course detail, admin system health, legal). Turn on `eslint-plugin-jsx-a11y` recommended set as warnings first. Contrast cannot be judged in jsdom; say so in the test file. | `frontend/package.json`, `package-lock.json`, `frontend/src/test/a11y.test.tsx`, `frontend/eslint.config.js`, `docs/decisions/DEPENDENCIES.md` | The axe tests on the 6 pages. | P11 A4 (partly) |
| T11 | RTL guard. A vitest that scans `frontend/src/**/*.tsx` for `ml-N`, `mr-N`, `pl-N`, `pr-N`, `text-left`, `text-right`, `left-N`, `right-N` and fails on any file not in a baseline list. Fix `pages/Bundles.tsx` in the same PR. | `frontend/src/test/rtl-guard.test.ts`, `frontend/src/pages/Bundles.tsx` | The guard. | P11 A5 (logical properties) |
| T12 | Runbooks, text only. `docs/runbooks/`: payment outage, database issue, AI provider outage, bad deploy, credential leak, origin-check enforce (from T4). Write facts from the repo only; where a path or value is unknown write "OWNER: check <what>". | `docs/runbooks/*.md` | none (docs) | P09 A7 (runbooks) |

Parked for slice 2 (not started): synthetic monitoring runner (A2), Quality and Issues page (A4), incident model (A7), security mentor rules (A5), infra metrics in health (CPU/disk/TLS/cron), Playwright journeys and screenshots (ADR-P09-004), bundle budget, landing LCP.

Rough size: T1, T2, T3, T4, T5, T9, T11, T12 small (under a day). T6, T7, T8, T10 about a day each.

## 7. Which findings each task closes

| Finding or gate | Task |
|---|---|
| F-10 | T3 |
| F-12 | T4 (needs the owner to set `ORIGIN_CHECK_MODE=enforce`) |
| F-06 | T8 detection only; routing fix is P18 §3 |
| F-07 | none in slice 1 (P18) |
| F-03, F-04 | none in slice 1 (P18 §3 per-user AI budgets). P09 shows usage. |
| F-13 | none; needs owner OK (section 9) |
| F-02 | already closed on `a811d9a` |
| New: System Health page bug | T1 |

## 8. What will not change

- No API key rename. No deleted route, model or file. Only additive migration: `ErrorEvent` (T6).
- No CI workflow edits (cannot be uploaded). No Celery, no Temporal, no new Python package.
- No Playwright, Trivy, Semgrep, Prometheus or Grafana in slice 1.
- No change to `FALLBACK_CHAINS`, `TASK_BUDGETS` or `PlatformSettings` model fields (P18).
- No Quality Index (P16). No payment code. No legal text. No live server change.
- No move of `backend/audit_*.py`, `check_bedrock_models.py` or other root scripts.

## 9. Owner inputs

1. Set `ORIGIN_CHECK_MODE=enforce` on staging, then production, after reading the log count (T4). Default taken, owner may change: staging first.
2. Limiter policy with Redis down: default taken, owner may change: fail-open (T3, ADR-P09-005).
3. F-13: allow moving the legacy root scripts to `scripts/legacy/` in a reviewed commit. Not done without a yes.
4. F-01: rotate the AWS key found in the 4 docs (P00). Owner action; unrelated to these tasks.
5. A new dev dependency `axe-core` (T10): chat-3 reads the package and lock diff.
6. Disk is 95-96% full (REMAINING P1). Large installs, Playwright browsers and more logs make it worse. Owner frees space first.
7. Whether to use Sentry cloud, self-hosted GlitchTip, or only the in-app `ErrorEvent` (ADR-P09-006). Default: in-app only. No spend.

## 10. ADR index (PART B)

| ADR | Topic | Decision |
|---|---|---|
| `ADR-P09-001-metrics-stack.md` | B1 Prometheus and Grafana vs in-app | In-app health and counters for now |
| `ADR-P09-002-zap-baseline-scans.md` | B2 OWASP ZAP | Staging only, passive baseline, later |
| `ADR-P09-003-backup-restore-drill.md` | B3 restore drill, RPO/RTO | Proposal only; owner approves numbers |
| `ADR-P09-004-playwright-and-synthetic-runner.md` | Playwright on this host | Defer to slice 2 |
| `ADR-P09-005-rate-limiter-redis-down.md` | F-10 policy | Fail-open with a warning |
| `ADR-P09-006-error-capture-in-app.md` | A3 | In-app `ErrorEvent`; GlitchTip later |
| `ADR-P11-001-motion-language.md` | B1 | Keep existing tokens, name 4 patterns |
| `ADR-P11-002-onboarding-tour.md` | B2 | Reuse `lib/onboarding` engine |
| `ADR-P11-003-ux-consistency-audit.md` | B3 | Method and first candidates |
| `ADR-P11-004-a11y-tooling.md` | A4 | axe-core in vitest, jsx-a11y as warnings |

## 11. Not checked

- No test, build, lint, migration or browser run. Every state above comes from reading files.
- CI files other than `ci.yml` were not read. Other `.github/workflows` files: only `ci.yml` exists in the tree.
- `backend/api/core/throttles.py`, `api.core.decorators.client_ip` and `tests_origin_check.py` were not read in full.
- Components (not pages) were not scanned for physical-direction classes.
- Whether P06's inbox and audit hooks are in `a811d9a` was not verified.
- The nginx CSP and server settings are on the live host and not read.
