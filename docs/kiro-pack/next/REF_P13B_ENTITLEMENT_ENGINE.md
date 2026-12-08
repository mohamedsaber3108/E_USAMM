# P13B — Entitlement Engine: linking pricing to every feature (server-enforced)

Send with `01_GLOBAL_RULES.md` + `07_CONSISTENCY_AND_OWNERSHIP.md` + `08_PRICING_EDGE_CASES.md`. Requires P06 (permissions, audit, flags). Must exist BEFORE P13A seeding and before P03/P05 add their AI/simulation limits (they consume this engine; they never implement their own quota logic).

## Goal
One engine decides what every user can access and how much they can use. Prices, packages and features are data, edited by the owner in the admin. Every gated feature in the platform — existing or future — asks this engine. No feature checks `is_premium`/plan codes directly.

## Decision: build in-house, don't adopt a billing platform
- Lago: AGPL-3.0 billing platform (separate service) — strong but heavy and copyleft → reference only.
- OpenMeter: Apache-2.0 metering + entitlements, but Go + ClickHouse + Kafka stack → reference only (borrow concepts: feature, meter, grant, balance).
- Kill Bill: Apache-2.0, Java subscription billing → reference only.
- Our scale (Egypt, EGP, one gateway, thousands–tens of thousands of users) fits a Django module on PostgreSQL + Redis. Keep money as integer minor units (existing `amount_minor`); do NOT introduce django-money (conflicts with existing money code).
Record this in `docs/decisions/ADR-P13B-billing-engine.md`.

## PART A — EXECUTE

### A1. Models (new app `billing`; additive; EGP minor units)
- `FeatureDefinition`: `key` (unique, dotted, e.g. `ai.masar.messages_per_day`), `name`/`name_ar`, `description`/`_ar`, `category` (courses, ai, simulations, certificates, gamification, community, analytics, labs, support, org), `type` (`boolean` | `quota` | `level` | `list`), `unit`, `period` (`day` | `week` | `month` | `run` | `lifetime` | `none`), `reset_timezone` default `Africa/Cairo`, `combine_rule` (`max` | `sum` | `or` | `override`), `credit_cost` (int null → consumable by credits when allowance exhausted), `default_value` (free tier), `is_active`, `is_public` (shown on pricing page), `enforcement_points` (doc list).
- `Package`: `code`, `name`/`_ar`, `description`/`_ar`, `kind` (`free` | `subscription` | `one_time` | `credits` | `org` | `addon`), `status` (`draft` | `active` | `archived`), `version`, `display_order`, `highlight`, `badge`/`_ar`, `public` bool, `grants_course_scope` (`none` | `all_catalog` | `selected` | `category`), `legacy_plan` FK null → `payments.Plan`.
- `PackagePrice`: `package`, `interval` (`monthly` | `quarterly` | `annual` | `one_time`), `amount_minor`, `currency` EGP, `valid_from`, `valid_to`, `is_student_price` bool, `status`. Scheduled changes = new row with future `valid_from`.
- `PackageFeature`: `package`, `feature`, `value` JSON (true / 50 / "tutor" / list).
- `CoursePriceTier`: `code`, `name`/`_ar`, `min_price`, `max_price`, `allowed_points` JSON, `rules` JSON (hours, simulations). Course keeps its own `price` (existing field); tier only suggests/validates.
- `BundleRule`: `type` (`any_n_courses` | `career_track` | `category`), `n`, `discount_percent`, `max_discount_minor`, `active window`.
- `CreditPack`: `code`, `credits`, `amount_minor`, `expires_days`.
- `UserPackage`: `user`, `package`, `package_version`, `status` (`active` | `grace` | `expired` | `cancelled`), `starts_at`, `ends_at`, `source` (`order` | `promo` | `manual` | `org_seat` | `referral` | `migration`), `source_id`, `subscription` FK null (existing `payments.Subscription`).
- `UserEntitlement` (materialized effective values): `user`, `feature`, `value`, `computed_at`, `sources` JSON. Rebuilt on any change event (purchase, expiry, override, package edit for affected users) via rq job; read path cached in Redis (`ent:{user}:{feature}`), TTL + explicit invalidation.
- `EntitlementOverride`: `user` null, `segment` FK null, `feature`, `value`, `starts_at`, `ends_at`, `reason`, `granted_by`, `approval` FK null.
- `UsageCounter`: `user`, `feature`, `period_key` (e.g. `2026-12-05` for day in Africa/Cairo), `used`; unique (user, feature, period_key).
- `UsageEvent`: `user`, `feature`, `amount`, `idempotency_key` unique, `consumed_from` (`allowance` | `credits`), `ref_type`/`ref_id`, `created_at` (audit of consumption).
- `CreditWallet` (cached balance) + `CreditLedger` (immutable rows: `delta`, `reason`, `ref`, `expires_at`, `created_at`); FIFO expiry.
- `OrgAccount`, `OrgSeat` (`org`, `user` null, `package`, `assigned_at`), `OrgAdmin` (data model now; checkout later).

### A2. Service API (`backend/services/entitlements.py`) — the only way to check access
```
has(user, key) -> bool
value(user, key) -> Any
remaining(user, key) -> int | None          # None = unlimited
consume(user, key, amount=1, idempotency_key, ref) -> ConsumeResult  # allowance first, then credits, else raises EntitlementExceeded(upsell=[...])
refund_usage(idempotency_key)               # e.g. AI call failed → give back
grant_package(user, package, source, starts_at, ends_at)   # used by payment success, promo, admin, org seat
revoke_package(user_package, reason)        # refund/chargeback/expiry
can_access_course(user, course) -> AccessDecision(reason: free|purchased|package|org|preview|locked, upsell)
```
- `consume` is atomic: `UPDATE ... SET used = used + n WHERE used + n <= limit` (single SQL, or `select_for_update`), idempotent by key, safe across workers. Redis may front it, but PostgreSQL is the source of truth (Redis down → fall back to DB, never fail-open).
- Resolution: active `EntitlementOverride` (user) > segment override > best active `UserPackage` (by `combine_rule`) > one-time purchases > org seat > `FeatureDefinition.default_value`.
- DRF helpers: `@requires_feature("sim.access")`, `@consumes("ai.masar.messages_per_day", credit_fallback=True)`, permission class `HasEntitlement`.
- Error contract: HTTP 402 with `{code: "entitlement_exceeded" | "feature_locked", feature, limit, used, resets_at, upsell: [{type: package|credits|course|bundle, id, price}]}` — frontend renders upsell.

### A3. Feature registry — link EVERY existing and planned feature (seed keys; owner edits values)
| Area | Feature keys | Enforcement point (existing code → wrap; planned → build with it) |
|---|---|---|
| Courses | `courses.free`, `courses.preview`, `courses.paid_access`, `courses.offline_review` | courses content/journey API (P01), `enrollments`, card reveal/attempt endpoints; `can_access_course` runs **before** the unlock policy |
| AI companion (Masar) | `ai.masar.messages_per_day`, `ai.masar.role` (guide/tutor/coach), `ai.model_tier` (fast/strong share), `ai.hints` | `api/v1/workspace/<card>/chat|hint|evaluate`, `api/v1/ai-coach/chat|help|recommend|tutor`, Masar personalization service |
| AI grading | `ai.grading_per_month` | `workspace/<card>/evaluate`, P02 short-answer/artifact grading, P05 rubric grading |
| Practice & labs | `labs.code`, `labs.data_advanced`, `practice.problems_per_day` | `api/v1/practice/problems/<id>/submit`, `api/v1/sandbox/*`, P02 code_challenge |
| Simulations | `sim.access` (level list: tutorial/course/standard/all), `sim.difficulty_max`, `sim.runs_per_day`, `sim.forecast_credits_per_run`, `sim.advisor_consults_per_run`, `sim.rewind`, `sim.debrief_chat`, `sim.tournaments`, `sim.cross_domain` | legacy `api/v1/simulations/sessions|dynamic` (wrap start/hint/advance), v2 `/api/v1/sim/v2/*` (P04) |
| Certificates | `cert.completion`, `cert.sim_verified` (included count/month), `cert.sim_verified_fee_tier` | certificate issuance service, P04 A5 certification |
| Gamification | `gam.leagues`, `gam.boss_challenges`, `gam.career_ladder`, `gam.tournaments` | gamification endpoints, P03/P05 |
| Community | `community.discussions.post`, `community.expert_queue` | P03 discussions |
| Analytics | `analytics.learner_level` (basic/full), `analytics.portfolio_export` | learner analytics API |
| Learning paths & career goals | `paths.custom`, `careers.roadmap_ai` | `api/v1/onboarding/my-path`, `api/v1/careers/*` (education career goals, NOT the USAM Career jobs platform) |
| Review | `review.daily_items` | P03 review API |
| Support | `support.level` | support/contact routing |
| Programs | `programs.diploma_discount`, `programs.training_access` | P10 |
| Org | `org.team_dashboard`, `org.reports` | org admin views |
Kiro must also add any feature found in `ADMIN_CAPABILITY_MATRIX.md` that is monetizable, default = available in Free unless the owner decides otherwise.

### A4. Purchase → entitlement wiring
- Order types: `course`, `bundle` (both existing bundle systems via adapter), `package` (subscription/one-time), `credits`, `cert_fee`, `program`, `org_seats`.
- Only a **verified** payment (webhook/retrieve, P07/06) calls `grant_package` / enrollment / credits. Refund/chargeback calls `revoke_package` and reverses credits not yet consumed (consumed credits are not clawed back; policy in edge cases).
- Subscription renewals (manual or gateway recurring if supported) extend `UserPackage.ends_at`; grace uses existing `Plan.grace_days`.

### A5. Frontend
- `useEntitlements()` hook from `/api/v1/me/entitlements` (cached, invalidated after purchase).
- Usage meters in UI (e.g. "Masar 7/10 today, resets at midnight Cairo time"), lock icons with reason, upsell modals from the 402 contract.
- No client-side enforcement is trusted.

### A6. Observability & cost
- Daily rq job: usage by feature/package, AI cost per user/package (join `AIUsageLog`), margin alerts, anomaly alerts (one account consuming far above peers → possible abuse).
- Abuse controls: free-tier AI quota tied to verified email (+ optional phone verification flag), device/IP heuristics for multi-account farming, rate limits independent of quotas.

### A7. Tests (must pass)
Resolution order matrix; atomic consume with 50 parallel requests at the last unit (no overshoot); idempotent consume; credits fallback + FIFO expiry; daily reset at Africa/Cairo midnight; override expiry; package version grandfathering; downgrade keeps progress but locks paid lessons (preview remains); refund revokes; org seat reassign; legacy Plan/Bundle/BundlePromotion still work; 402 contract shape.

### Gate
Every existing gated endpoint listed in A3 calls the engine (grep proves no direct plan checks remain); toggling a feature value in the DB changes behavior without code change; tests green.

## PART B — THINK & EXTEND
1. Should UsageCounter live in Redis with periodic flush for very hot AI endpoints? Benchmark and decide.
2. Propose a "fair use" model for unlimited-looking features (e.g. review unlimited but rate-limited).
3. Propose how org admins allocate credits to employees.

## Addendum (P14/P15) — new feature keys
| key | type | enforcement point |
|---|---|---|
| `practice.items_per_day` | limit (daily) | `POST /api/v1/practice/v2/attempts` |
| `practice.families` | list | item selection + template access |
| `practice.server_grading` | boolean | scored code runs (runner queue) |
| `practice.exam_prep` | boolean | exam-prep mode / blueprint mocks |
| `practice.interview_prep` | boolean | interview mode |
| `practice.ai_review` | boolean (consumes `ai.grading_per_month`) | open-text rubric grading |
| `practice.solution_gallery` | boolean | gallery endpoint |
| `exam_prep.blueprint_pack` | per-product grant | purchased exam-prep pack per blueprint |
| `kb.public_library` | system flag (not sold) | `/knowledge` route — default OFF |
Existing `practice.problems_per_day` is kept as an alias of `practice.items_per_day` (no breaking change).

| `cards.narration` | boolean | TTS audio per beat |
| `cards.explore_mode` | enum guided_only/module/full | course map access |
| `cards.bilingual_side_by_side` | boolean | side-by-side EN/AR |

Go-live rule (P18): every key in this registry must have an explicit value in every package seed; `audit_feature_wiring --strict` enforces it.
