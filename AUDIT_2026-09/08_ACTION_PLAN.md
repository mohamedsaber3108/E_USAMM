# 08 — Prioritized Action Plan

Sequenced so each phase unblocks the next. Effort: S = <½ day, M = 1-2 days, L = 3-5 days.

---

## ✅ STATUS (2026-09, merged to `main`)

**Done and shipped:** publish quality gate now blocks, card floor unified to 35,
allauth deprecations cleaned, sandbox import fixed, unified Arabic engine + backfill
command + signals + localized serializers + all `_ar` fields, `ProtectedRoute`/
`AdminRoute` guards, **all 7 Regime-B pages migrated to the design system** (the
"ugly" fix), CI fixes (MT test + Postgres migration), AWS key rotated. All merged
to `main` via the `feature/arabic-engine-and-hardening` PR.

**Also done:** Dynamic Bedrock model discovery (#9) — `ModelRouter` now validates
its curated chains against the account's live models via
`python manage.py validate_models`; gracefully no-ops when creds/discovery are
unavailable so it never breaks CI/offline.

**Payments foundation done:** a provider-agnostic `api/payments` app now handles
the full order lifecycle (Order + Transaction models, checkout/webhook/orders
endpoints, admin manual-confirm action, idempotent entitlement granting via
CourseEnrollment). The **manual/offline gateway works today** (admin confirms
payment → access granted). Stripe/Paymob/Fawry are clean adapter stubs in
`gateways.py` — activating one is ~1 method-pair + its API keys. Frontend
`paymentsApi` client added.

**Remaining:**
- 🔵 **Payments provider adapter** — pick Stripe / Paymob / Fawry, implement its
  `create_checkout` + `handle_webhook` in `gateways.py`, set its keys. Everything
  else (orders, entitlement, UI client) is already built and provider-agnostic.
- 🟠 **Arabic content backfill** — run `python manage.py arabic_engine backfill --all` (runtime action needing live Bedrock creds; not code).
- 🟠 **Run `python manage.py validate_models`** once with live creds to confirm the routed models are enabled on the account.
- 🟡 Verify RQ worker + scheduler in prod (#11); typed `adminApi` module (#13); cleanup (#14–#18).

---

## P0 — Must fix before any launch

| # | Task | Effort | Status | File(s) |
|---|------|--------|--------|---------|
| 1 | **Make publish quality gate blocking** — return 422 on blocking issues, keep draft; add `force` override | S | ✅ DONE (merged to main) | `courses/views_ai_generator.py` |
| 2 | **Rotate leaked AWS key + scrub git history** | M | ✅ DONE (key rotated per author) | IAM |
| 3 | **Payment/checkout** — Order/Transaction models + checkout/webhook/orders endpoints + entitlement granting + pluggable gateway (manual works today; Stripe/Paymob/Fawry are adapter stubs) | L | ✅ FOUNDATION DONE (`api/payments`). Provider adapter is the only remaining work — fill in `gateways.py` for your chosen provider + set its keys. | `api/payments/` |
| 4 | **Frontend: add `<ProtectedRoute>` + `<AdminRoute>`** — replace 3 per-page patterns; fix `Profile.tsx:200` | M | ✅ DONE (merged to main) | `App.tsx`, `components/ProtectedRoute.tsx` |

## P0 — Frontend consistency (the "ugly" fix) — ✅ ALL DONE (merged to main)

| # | Task | Effort | Status |
|---|------|--------|--------|
| 5 | Migrate all 7 Regime-B pages to shadcn + semantic tokens | L | ✅ DONE |
| 6 | Replace inline hex with tokens (MyCareerPath, SimulationHistory) | S | ✅ DONE |
| 7 | Replace native `<select>`/`<input>` with shadcn `<Select>`/`<Input>` | S | ✅ DONE |

## P1 — Important

| # | Task | Effort | File(s) |
|---|------|--------|---------|
| 8 | **Populate Arabic content** — `arabic_engine backfill --all` (needs Bedrock creds) + human review flagged jobs | M | management command |
| 9 | **Dynamic Bedrock model discovery** — `ModelRouter.discover_available_models()` + `validate_chains()` + `python manage.py validate_models` command | M | ✅ DONE (`services/ai_service.py`, `translation/management/commands/validate_models.py`) |
| 10 | Unify card floor to 35 (endpoint + bulk) ✅ DONE. Legacy generator delete deferred — still used by admin/commands (see 06 #6) | S | `views_ai_generator.py` ✅ |
| 10b | Removed deprecated allauth settings (silenced Django deprecation warnings) ✅ DONE | S | `config/settings/base.py` ✅ |
| 11 | Verify RQ worker + scheduler run in prod (digest/streak/translation) | S | infra + `docker-compose.yml` |
| 12 | RTL sweep — logical properties on Regime-B pages | M | ✅ DONE (start/end used in migrated pages) |
| 13 | Extract typed `adminApi` module | S | `frontend/src/api/` (still TODO) |

## P2 — Cleanup / hygiene

| # | Task | Effort |
|---|------|--------|
| 14 | Delete dead components (extra Masar/character, `TourTestButton`); consolidate skeletons/spinners | S |
| 15 | Strip production `console.*` (or gate behind DEV) | S |
| 16 | Delete `views_admin.py.disabled` | S |
| 17 | Archive ~140 status docs into `docs/_archive/`; this folder = source of truth | S |
| 18 | Re-enable or remove Landing Featured Courses; build/remove Profile OAuth linking | S |

## P3 — Polish

| # | Task |
|---|------|
| 19 | a11y: focus-visible rings on native controls, alt text sweep |
| 20 | Endpoint/permission integration tests (backend test coverage is service-heavy) |
| 21 | Certificate template management UI |
| 22 | Arabic-aware search |

---

## Suggested execution order (2–3 week sprint)

**Week 1:** #1, #2, #4, #5 (start), #10 — governance + safety + guards + begin page migration.
**Week 2:** #5 (finish), #6, #7, #8, #9 — finish frontend consistency + Arabic content + dynamic models.
**Week 3:** #3 (payments) as a focused stream + #11–#18 cleanup in parallel.

Payments (#3) is the biggest single item — consider running it as an independent parallel workstream from day 1 since it's decoupled from the rest.

---

## After you review the feature list
Once you share which features to keep/cut/redo (use `09_FEATURE_REVIEW_TEMPLATE.md`), I'll turn the chosen items into concrete edits across backend + frontend.
