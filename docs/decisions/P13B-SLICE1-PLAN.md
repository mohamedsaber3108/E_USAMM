# P13B Slice 1 Plan: Entitlement Engine (features, packages, grants, quotas, deny-by-default checks)

Base: main 1f1da39. Branch: eusam/docs-p13b-plan. Docs only: no code, tests or migrations were changed.

Method: read the pack files (01, 02, 07, 08, P13B) and real code. Status docs were not trusted. Nothing was run: no tests, no Postgres, no browser. P06 is not on main, so its access models were read from `origin/eusam/feat-p06-access-models` with `git show`. P07 and P04 plans were read from main (`docs/decisions/P07-SLICE1-PLAN.md`, `ADR-P07-003`, `P04-SLICE1-PLAN.md`).

Code read in full or in large part: `backend/api/payments/{models,billing}.py` (Order, Plan, Subscription, Refund), `backend/services/ai_budget.py`, `backend/api/admin_ai/flags.py` (header and functions), `backend/api/courses/views.py` (content, enroll, card action), `backend/api/courses/models.py` (pricing_type, CourseEnrollment), `backend/api/bundles/models.py` (class list), `backend/api/ai_workspace/views.py` (chat, auth and enrollment lines). Read by grep or URL list only: `ai_coach/urls.py`, `practice/{urls,views}.py`, `sandbox/urls.py`, `simulations/views*.py`, `services/certificate_service.py`, `config/settings/base.py`.

## 1. Facts that change the plan (code against pack)

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Every gated feature calls the engine; "grep proves no direct plan checks remain" | No code reads `Subscription` or a plan. `BillingService` is called from nowhere (grep: only its own file). `Order.item_type` is `course` or `bundle` only, so a plan cannot be bought. A plan gives no feature today. | The gate is trivial for plans. The real gate is the course paywall and the missing limits (facts 2 to 4). |
| 2 | Wrap existing AI endpoints with `ai.*` features | `ai_workspace` chat, hint, evaluate are `IsAuthenticated` only; chat has no enrollment check and no per-user cap context. Only `ai_coach/views.py` (2 places) and `admin_ai/views.py` use `ai_budget.for_user`. | A free signed-in user can call workspace chat on any card id, limited only by the global cap of 1500 calls a day. Slice 2 wires it. Do not change it in slice 1. |
| 3 | Simulations, practice and sandbox are gated by `sim.*`, `practice.*`, `labs.*` | `simulations/views*.py` and `practice/views.py` contain no `402`, `pricing_type`, tier or plan text (grep, empty). Practice list and detail are `AllowAny`. | These are open today. Gating them is a visible change; slice 2 behind the flag. |
| 4 | `can_access_course` from enrollment, package, preview | Access = a `CourseEnrollment` row (`content` returns 403 without one; staff bypass). `enroll` returns 402 only if `pricing_type != "free" and price > 0`. A `subscription`-only course priced 0 enrols free (from code; no DB read). | Slice 1 reads existing rows as access (ADR-P13B-004). Slice 2 fixes `enroll` after a staging count. |
| 5 | Refund revokes entitlement; certificate revoked | `Refund.mark_completed` posts ledger, sets order status, returns the promo use. No enrollment is removed and no certificate is revoked (no such code on main). | Revoke is new behaviour. Not in slice 1. |
| 6 | Daily reset at Africa/Cairo midnight (edge case 23) | `ai_budget.reserve_call` uses `timezone.now().date()`, the UTC date. `TIME_ZONE` is Africa/Cairo but `now()` is UTC. | New quota counters use the Cairo date. `ai_budget` stays UTC for now (ADR-P13B-006). |
| 7 | Atomic consume in one SQL | `ai_budget` already does this (conditional UPDATE, fails closed). Same pattern can be reused. | Low risk. Copy the pattern, with idempotency key added. |
| 8 | Unlock policy returns 423 (pack 07 section 2) | Card lock returns 403 `card_locked`; no-enrollment returns 403. | Keep 403. 423 is not adopted (ADR-P13B-003). |
| 9 | New app `billing`, service `services/entitlements.py` | Neither exists. `payments/billing.py` (`BillingService`) exists. P06 `access` app has a model named `Grant` (admin permissions). | App `api.billing`; no model named `Grant` (ADR-P13B-001). |
| 10 | Flags | `admin_ai/flags.py` `MODULES` is the only list of valid keys; unknown key is off. | Add `entitlements.enforce` (default off) in T1 (ADR-P13B-005). |
| 11 | P04 T8 issuance calls an entitlement check | P04 plan: a deny-by-default stub until P13B lands. | P13B T6 exposes `has(user, "cert.sim_verified")`. P04 swaps its stub for it in one line after T6 is on main. |
| 12 | P07 bundle order grants simulations and journeys through P13B | `ADR-P07-003`: bundles with extra items are refused until P13B gives the grant call. `bundles.Bundle` has `UserBundle` (unique user + bundle). | Slice 1 gives `grant_package`, not a bundle grant. A bundle grant is slice 2, after P07 T10. |

## 2. PART A classification

| Item | Status | Evidence |
|---|---|---|
| A1 `FeatureDefinition`, `Package`, `PackageFeature` | MISSING | No `billing` app in `INSTALLED_APPS`. |
| A1 `PackagePrice`, `CoursePriceTier`, `BundleRule`, `CreditPack` | MISSING | Price today: `Plan.price_minor`, `Course.price`, `CourseBundle.price`, `bundles.Bundle.price` (Decimal). Defer to P13A/C. |
| A1 `UserPackage`, `EntitlementOverride` | MISSING | Nearest: `payments.Subscription` (status, period, `last_order`), unused by any view. |
| A1 `UsageCounter`, `UsageEvent` | PARTIAL | `admin_ai.AIUsageDay` counts AI calls by UTC day and user. Per user, per feature counters do not exist. |
| A1 `CreditWallet`, `CreditLedger` | MISSING | `payments.LedgerEntry` is money, not credits. |
| A1 `UserEntitlement` materialised view, Redis cache | MISSING (deferred) | Slice 1 computes on read. Cache only after a benchmark. |
| A1 `OrgAccount`, `OrgSeat`, `OrgAdmin` | MISSING (deferred) | Slot in resolver only. |
| A2 `has`, `value`, `remaining` | MISSING | No `services/entitlements.py`. |
| A2 `consume`, `refund_usage` | PARTIAL | Pattern in `services/ai_budget.py`; no idempotency key, no per-feature count. |
| A2 `grant_package`, `revoke_package` | MISSING | `Order.grant_entitlement` enrols courses only. |
| A2 `can_access_course` | PARTIAL | Logic is spread in `courses/views.py` (`content`, `enroll`). |
| A2 DRF helpers, 402 contract | MISSING | One plain 402 in `enroll`. |
| A3 Registry (every key in the A3 table and the P14/P15 addendum) | MISSING | No key table. Seed in T2 with free-tier defaults that equal today's behaviour. |
| A4 Purchase to entitlement wiring | MISSING | `Order` has no `package`, `credits`, `cert_fee`, `program`, `org_seats` type. P07 owns checkout. |
| A5 `useEntitlements`, `/api/v1/me/entitlements` | MISSING | Not found. Endpoint in T7, hook in slice 2. |
| A6 Observability, abuse controls | PARTIAL | `ai_budget.usage_today` (top 5 users). No cost per package. Slice 3. |
| A7 Tests | MISSING | Per-task below. |
| Flag | MISSING | See fact 10. |

## 3. Pack versus code conflicts and the rule taken

1. **Behaviour must not change on merge.** Pack gate says a DB value change alters behaviour. Rule: with `entitlements.enforce` off nothing in the app changes; the engine is called by no existing view in slice 1.
2. **Default values equal today.** The T2 seed sets each feature default to what a learner can do today (for example `sim.access` all, `practice.items_per_day` unlimited, `ai.masar.messages_per_day` 50, to match `AI_USER_DAILY_CALL_MAX`). Packages give no extra until the owner edits them. This avoids locking out users when the flag turns on. Values marked "default taken, owner may change".
3. **Money.** No new money model in slice 1. Prices stay on `Plan`, `Course`, bundle models. `Package.legacy_plan` maps a package to a plan (ADR-P13B-001).
4. **Status codes.** Keep 403 for card lock and no enrollment. 402 only for new gated paths (ADR-P13B-003).
5. **Two day boundaries.** Quota uses Cairo; `ai_budget` uses UTC. Stated, not hidden (ADR-P13B-006).
6. **Refund revoke, certificate revoke, price lock, grandfathering by version** are owner and legal items (edge cases 11, 12, 27, 28, 34). Slice 1 stores `package_version` on `UserPackage` and blocks edits of an active version at model level (edge case 28); it does not build the rest.
7. **Org seats, segments** stay empty slots in the resolver.

## 4. Ordered small tasks (all additive; engine unused by existing views)

Each task is one branch and one PR. All new tables go in app `api.billing`. Tests are Django tests like `backend/api/bundles/tests_promo_redemption.py`.

| # | Task | Files (new unless marked) | Migration | Tests | Dep |
|---|---|---|---|---|---|
| T1 | App skeleton, `FeatureDefinition`, `Package`, `PackageFeature`; read-only Django admin; flag `entitlements.enforce` default off. Block edit of `PackageFeature` when its package is `active` (create a new version). | `backend/api/billing/{__init__,apps,models,admin}.py`; edit `config/settings/base.py` (INSTALLED_APPS), `api/admin_ai/flags.py` (MODULES) | yes (3 tables) | key unique; type and period choices; active-package edit refused; flag defaults off; existing tests unchanged | none |
| T2 | Registry seed command `seed_entitlement_registry` (idempotent, update-or-create by key, never deletes) for the A3 table and the P14/P15 addendum keys, with free-tier defaults equal to today. Plus a test that lists every key and its enforcement point. | `billing/seed_registry.py`, `management/commands/seed_entitlement_registry.py`, `billing/tests_registry.py` | no | run twice, same rows; every key has type, period, default; alias `practice.problems_per_day` maps to `practice.items_per_day` | T1 |
| T3 | `UserPackage`, `EntitlementOverride`, resolver `has`, `value`, `remaining` (read only), combine rules, `can_access_course` reasons `free`, `purchased`, `package`, `locked`. No cache. | `billing/models.py` (add), `services/entitlements.py`, `billing/tests_resolution.py` | yes (2 tables) | resolution order matrix; combine rules `max/sum/or/override`; expired and future-dated rows ignored; unknown key and anonymous user denied; dropped enrollment is not access; legacy `Subscription` with and without `legacy_plan`; query count fixed | T1 |
| T4 | `UsageCounter`, `UsageEvent`, `consume`, `refund_usage`, Cairo `period_key`, `EntitlementDenied` (402 body). | `billing/models.py`, `services/entitlements.py`, `billing/errors.py`, `billing/tests_consume.py` | yes (2 tables) | 50 parallel requests at the last unit, no overshoot (thread test on Postgres); same idempotency key counts once; refund once; day rollover at 00:00 Cairo (frozen time, including DST change); week and month keys; body shape equals the pack | T3 |
| T5 | `CreditWallet`, `CreditLedger`, credits fallback in `consume`, FIFO expiry. No sale of credits. | `billing/models.py`, `services/entitlements.py`, `billing/tests_credits.py` | yes (2 tables) | allowance first, then credits; FIFO order; expired batch skipped; balance never below 0; immutable ledger rows (update refused) | T4 |
| T6 | `grant_package`, `revoke_package` (idempotent, audit row in `core.AdminAuditLog` for `manual`), and `has` for `cert.sim_verified`. Nothing in payments calls them yet. | `services/entitlements.py`, `billing/tests_grants.py` | no | double call grants once; revoke ends access; manual grant needs actor and reason; P04 stub can switch to `has` | T3 |
| T7 | DRF helpers `@requires_feature`, `@consumes`, `HasEntitlement`, and read endpoint `GET /api/v1/me/entitlements` (signed in only, no write). Used by no existing view. | `billing/drf.py`, `billing/views.py`, `billing/urls.py`; edit `api/urls.py` (one include) | no | 402 body shape; anonymous 401; user sees only own values; flag off still returns values (read only) but sets `enforced: false` | T4 |

Slice 2 (named, not planned in detail; each is one branch per endpoint group, behind the flag, after P07 T10 where noted):
- Wire AI: workspace chat, hint, evaluate (add enrollment check and `ai.*` consume), `ai_coach` chat, help, tutor.
- Wire practice submit, sandbox execute, simulations start (legacy and v2), certificate issue.
- `enroll` and `content` call `can_access_course`; fix the `subscription`-only price-0 case after a staging read-only count.
- Purchase wiring: `Order.item_type` for `package` and `credits`; call `grant_package` from a verified payment; revoke on refund (owner and legal inputs).
- Backfill command `backfill_legacy_userpackages` (dry run default).
- `PackagePrice`, price book, scheduled versions (with P13A/C). Org tables. Redis cache and the daily usage job (Part B 1, benchmark first). Frontend hook, meters, upsell modal.
- `audit_feature_wiring --strict` (P18) reads the T2 registry.

Order: T1, T2, then T3, T4 (can be built in parallel after T1 by two helpers), T5, T6, T7. A stop after T4 already gives a tested quota counter.

ADRs (same folder): ADR-P13B-001 build in-house and app, 002 grant sources and resolution, 003 check API and 402 contract, 004 existing enrollments and subscriptions, 005 flag, 006 usage counting.

## 5. What will not change

- No existing table, field, row or view. `CourseEnrollment`, `Order.grant_entitlement`, `Subscription`, `BillingService`, `ai_budget`, `AIUsageDay`, `bundles.*`, `courses.CourseBundle`, `FinancePermission` stay as they are.
- No endpoint gets a new status code, a new limit or a new lock in slice 1. The flag is off by default.
- No new dependency, no django-money, no external billing platform, no Redis counter.
- No price or package value is set to a paid value. Seed defaults equal today's behaviour.
- Payments stay off (`PAYMENTS_ENABLED` is P07's name and not added here). No credit sale, no checkout change.
- AI content stays draft. No secrets in code, docs or env files.

## 6. Owner inputs

| # | Input | Status |
|---|---|---|
| 1 | App name `api.billing` (pack) versus `api.entitlements` (clearer, avoids `payments/billing.py`) | Default taken: `billing`. Owner may change. |
| 2 | Free-tier numbers per feature (messages a day, runs a day, labs, certificate count) | Default taken: equal to today (50 AI calls a day from `AI_USER_DAILY_CALL_MAX`; others unlimited). Real values come with P13A. |
| 3 | 423 versus 403 for the learning lock | Default taken: keep 403 (the app and tests use it). |
| 4 | Refund window and revoke rule (7 days, under 30% progress) | Open. Needs legal (edge cases 11, 12). Not in slice 1. |
| 5 | Whether free accounts need a verified email for AI (edge case 25) | Open. Not checked whether the user model stores verification; slice 2. |
| 6 | Treatment of `subscription`-only courses with price 0 | Open. Needs a staging count first. |
| 7 | Grace for `Plan.grace_days` and downgrade rules (edge cases 6 to 10) | Pack gives defaults; 7 needs owner. Slice 2. |
| 8 | `PAYMENTS_ENABLED` name (P07) | Not touched here. |

## 7. Not checked

Tests, migrations, Postgres, browser. P06 branch read for `access/models.py` and `core/permission_catalogue.py` only; its flag columns (`kill_switch`, `rollout_pct`) are proposed in ADR-P06-001 and were not read as code. Not read: `ai_coach/views.py` bodies beyond the grep for `for_user`, `simulations/views*.py` bodies (checked by grep only), `practice/views.py` bodies, `sandbox` views, `certificate_service.py` issuance rules, user model email verification, `Lesson`/journey models merged in PR 99 (main moved to 1f1da39 while reading), `courses/guided.py` body, P13A and P13C files (absent from the folder). No production data was read. Risks: T1, T3, T4, T5 add migrations; each needs an up/down/up check on Postgres. T4's parallel test must run on Postgres, not SQLite, or it proves nothing.
