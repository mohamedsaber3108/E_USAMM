# P00 Code-Only Audit Report (E-USAM)

Profile: Code-only (P00-a). Base: origin/main, branch `eusam/audit-p00`. Method: `docs/kiro-pack/P00_AUDIT_BASELINE.md` section 3, read-only grep and file reads. No tools were run (no Bandit, Semgrep, Gitleaks, pytest). No secret values are written here; locations only.

## Counts by severity

| Severity | Count |
|---|---|
| P0 | 0 confirmed (F-01 is P0 if the key is still live: OWNER to check) |
| P1 | 3 |
| P2 | 7 |
| P3 | 4 |

F-01 is counted under P1 here. It becomes P0 if the key is not rotated.

## Findings

| ID | Sev | File path | Evidence | Suggested additive fix |
|---|---|---|---|---|
| F-01 | P1 (P0 if live) | `AUDIT_2026-09/06_CONFLICTS_AND_BUGS.md:15`, `DEPLOYMENT_SUMMARY_2026-08-11.md:173`, `FINAL_FIX_SUMMARY_2026-08-11.md:232`, `PLATFORM_RECOVERY_REPORT.md:333` | A real-format AWS access key id (AKIA + 16 chars) sits in 4 tracked docs. Doc says it is also in commit `155cd78` (`backend/.env.backup`). | Rotate the key in AWS (owner). Redact the id in the 4 docs in a new commit. Run Gitleaks and TruffleHog on full history. |
| F-02 | P1 | `backend/config/settings/base.py:212-226` | `REST_FRAMEWORK` has no `DEFAULT_THROTTLE_CLASSES` or rates. Default permission is `IsAuthenticatedOrReadOnly`, so any view that forgets `permission_classes` is anonymously readable. | Add default throttles (anon, user) and a test that lists every view with an unset permission. |
| F-03 | P1 | `backend/api/ai_workspace/views.py:22-346`, `backend/api/practice/views.py:71-178`, `backend/api/simulations/views_dynamic.py` | These call Bedrock via `ai_service` but have no `ai_budget.for_user` and no throttle (grep found none). Only `ai_coach/views.py:124,513` and `admin_ai` apply the per-user cap. | Wrap each in `with ai_budget.for_user(request.user.id)` and add a scoped throttle. Add a test per view. |
| F-04 | P2 | `backend/services/ai_budget.py:50-53` | Global cap `AI_DAILY_CALL_MAX` default 1500. Without per-user scope (F-03) one user can use it all and block everyone. | Same fix as F-03. |
| F-05 | P2 | `backend/api/payments/views.py:267` (webhook), `:404`, `:422`, `:447` | AllowAny on webhook and FX endpoints. Webhook has signature check, size cap and 404 for manual (good, lines 267-312 read). FX endpoints are public reads. | Keep. Add a replay test for the webhook and a throttle on FX. |
| F-06 | P2 | `backend/services/ai_service.py:99-162,333,619`, `backend/services/simulation_ai_service.py:6-7` | Hardcoded Bedrock model ids (claude-3-5-sonnet, nova pro/lite/micro, llama3-3, llama4-scout, titan-embed). Violates the dynamic-discovery rule in `AGENTS.md`. | Add a model-registry that reads `list_foundation_models` and falls back to current ids. Keep the dict as a fallback only. |
| F-07 | P2 | `backend/api/core/models.py:135-147` | `PlatformSettings` model fields default to `amazon.nova-pro-v1:0` and `amazon.nova-lite-v1:0`. | Make them blank-able and resolve from the registry in F-06. |
| F-08 | P2 | `backend/api/simulations/migrations/0007_rename_sim_feed_resolved_idx_...py:46-62` | Five `RemoveField` ops plus many `AlterField` in one migration. Not additive. | Do not edit. For future changes use add-new, backfill, then remove in a later release. Run `squawk` on `sqlmigrate`. |
| F-09 | P2 | `backend/api/users/migrations/0008_remove_userprofile_has_seen_tour.py:56` | `RemoveField` on a user table. | As F-08. Confirm no code still reads the field. |
| F-10 | P2 | `backend/middleware/rate_limit_middleware.py:76-109`, `backend/config/settings/base.py:754-756` | Rate limiter uses Django cache (Redis). No `IGNORE_EXCEPTIONS` found; if Redis is down the behaviour is not tested. Header XFF is not trusted (line 165, good). | Add a test for Redis down. Decide fail-open or fail-closed per route and write it down. |
| F-11 | P3 | `backend/api/core/migrations/0003_...py`, `backend/api/courses/migrations/0106,0109,0110` | AlterField migrations. Mostly choices or validators. Low risk. | Check with `sqlmigrate` for table rewrites. |
| F-12 | P3 | `backend/config/settings/base.py:824` and `REST_AUTH` (`JWT_AUTH_COOKIE_USE_CSRF: False`) | Cookie JWT with SameSite Lax and no CSRF check on cookie auth. Lax blocks most cross-site POSTs. | Add an Origin check or CSRF check on unsafe methods. |
| F-13 | P3 | `backend/` root (about 35 `audit_*`, `analyze_*`, `create_*`, `fix_*` scripts, `translation_log.txt`, `test_simulation_api.py`, `AUDIT_DETAILED_RESULTS.json`) | Legacy scripts and old status docs are tracked. Docs contradict each other (`AGENTS.md`). | Move to `scripts/legacy/` in a reviewed commit. Never delete without proof. |
| F-14 | P3 | `backend/api/simulations/views.py:60,694,721,755` | AllowAny on 4 read-only viewsets (templates, domains, journeys, sequences). Read-only, so low risk. Check that serializers expose no answer keys. | Review the serializers. Add a test that no answer field leaks. |

## Checks that came out clean

| Check | Result |
|---|---|
| `backend/.env.example` | Only placeholders. The only tracked env file. No keys. |
| Tracked `db.sqlite3`, `server.log`, `gmail_credentials.json`, `token.json`, `frontend/.env` | None tracked. |
| Private key blocks and `sk-` keys in tracked files | None found. |
| `FinancePermission` (expected finding in P00 doc) | Now enforced: `payments/permissions.py` defines `CanViewPayments` etc., used in `payments/views.py`, `admin_views.py`, `bundles/views.py`, `courses/views_pricing*.py`. The P00 doc is out of date on this point. |
| `csrf_exempt` | No view uses it. Two tests guard it. |
| Production settings | `DEBUG=False`, `SESSION_COOKIE_SECURE=True`, `CORS_ALLOW_ALL_ORIGINS=False`, hosts from env (`production.py:19-66`). Dev has `ALLOWED_HOSTS=["*"]` (dev only). |
| Free checkout | Price is read server side; free orders use `mark_paid` with an idempotency key (`payments/views.py:100-130`). |
| Frontend admin routes | All 19 `/admin/*` routes are wrapped in `AdminRoute` (`App.tsx:199-218`). Server side is the real gate. |
| Frontend mocks | None found in `frontend/src` outside tests (the one `Landing.tsx` hit is `showExploreModal`). |
| Webhook | Manual provider returns 404, body cap, signature check before write (`payments/views.py:267-312`). |

## Top 10 risks

1. F-01: AWS key id in tracked docs and git history. Rotate it.
2. F-03: three AI paths have no per-user cap or throttle.
3. F-02: no default throttle; anonymous read is the default.
4. F-04: one user can use the global daily AI budget.
5. F-06/F-07: hardcoded Bedrock model ids. A retired model breaks AI features.
6. F-10: Redis-down behaviour of the rate limiter is unknown.
7. F-08/F-09: non-additive migrations already shipped. Future ones need care.
8. F-12: cookie JWT without a CSRF check.
9. Simulation LLM `kpi_changes` (`simulation_ai_service.py:746-825`) is parsed from model output. No bound check was seen in the lines read. Needs a read of the apply code (not done).
10. F-13: legacy docs and scripts hide the real state.

## What was NOT checked

- No tool was run: Bandit, Semgrep, Gitleaks, TruffleHog, pip-audit, Ruff, mypy, tsc, ESLint, vitest, pytest, `manage.py check --deploy`, `makemigrations --check`.
- Git history was not scanned. Only the working tree was grepped. F-01 history claim comes from the doc, not verified.
- Existing `backend/audit_*.py` scripts and `CONTENT_AUDIT_RESULTS.json` are content audits (Arabic translation, card quality). They were not re-run and give no code findings.
- IDOR and mass assignment: only `simulations/serializers.py` was grepped. Enrollments, certificates, orders, card progress and AI history were not read.
- Every `AllowAny` view outside payments, simulations, courses, users, bundles, practice was listed by file only (careers, core, gamification, knowledge, legal, marketing, `views_bundle.py`, `views_career_api.py`, `views_pricing.py`, `risk_mitigation`, `cognito_views.py`, `social_views.py`). Not read.
- `kpi_changes` bounds, fallback score, `advance_time` race, certificate verify, email send caps, OAuth token storage, nginx and Docker files, CI file, i18n key completeness, missing-test mapping per flow: not checked.
- No database, browser, staging or network. Only the first 70 lines of `AUDIT_EXECUTIVE_SUMMARY.md` were read.
