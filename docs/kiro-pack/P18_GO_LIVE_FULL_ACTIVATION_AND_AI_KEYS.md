# P18 — GO-LIVE: every feature activated, wired, packaged and admin-controlled + AI Keys & Model Control partition (MANDATORY)

Send with `01_GLOBAL_RULES.md`, `07_CONSISTENCY_AND_OWNERSHIP.md`, `09_DEV_QUALITY_KIT.md`. Runs after all feature phases, immediately before the final P12 production verification. **This is the final product. Nothing ships half-wired.**

## 0. NON-NEGOTIABLE RULES (read first, apply to every task)
1. **No feature may exist in code without all six wires:** (a) backend endpoint working, (b) frontend route/UI reachable from navigation, (c) entry in the P13B Feature Registry, (d) assignment in every package (Free / course buyer / USAM Plus / USAM Pro / Org seat) with an explicit value, (e) control in the Super Admin / Admin dashboard, (f) automated test. Missing any wire = release blocked.
2. **No placeholders in production paths:** no "coming soon", no mock data, no `TODO`/`FIXME` in shipped code paths, no dead buttons, no admin link that 404s, no hidden dev-only flag left OFF by accident.
3. **Intentional OFF is allowed only when documented:** a switch may be OFF at launch only if listed in §5 "Launch-state register" with owner + reason (e.g. `kb.public_library` stays OFF by design).
4. **Extend, never delete.** Legacy routes keep working or redirect.
5. **Secrets never leave the server:** never logged, never returned by any API, never in the frontend bundle, never in git.

## 1. Code facts this phase builds on (verified)
- Backend apps: `admin_ai, ai_coach, ai_workspace, analytics, bundles, careers, core, courses, gamification, knowledge, legal, marketing, notifications, onboarding, payments, practice, sandbox, simulations, translation, users`.
- Admin pages exist: Dashboard, Users, Courses, Bundles, Certificates, Challenges, ContentStandards, Finance, Knowledge, LeaderboardAnalytics, LearningPaths, Notifications, Pricing, Roadmaps, SimulationGenerator, SystemHealth, AuditLog.
- `core.PlatformSettings` (singleton) has global switches `feature_leaderboard_enabled, feature_discussions_enabled, feature_certificates_enabled, feature_ai_sandbox_enabled, feature_ai_recommendations_enabled, feature_code_sandbox_enabled, feature_user_registration_enabled, feature_reviews_enabled, streak_freeze_enabled, maintenance_mode`, plus `ai_primary_model…`, `ai_max_tokens`, `ai_daily_token_budget`.
- `core.AIUsageLog`, `core.AdminAuditLog`, `GmailAccount` exist. MFA flow exists (`MFAVerify`).
- `services/ai_service.py`: `TaskType` enum (~24 tasks), `FALLBACK_CHAINS`, `TASK_BUDGETS`, `discover_available_models()`, `validate_chains()`; credentials read from env `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_BEDROCK_REGION`; **the Bedrock client is created only if an access key string exists** (so an IAM role cannot be used today — fix in §3.6).
- Existing quality services to reuse (do not duplicate): `parity_checker.py`, `arabic_quality_gate.py`, `terminology_resolver.py`, `dialect_policy.py`, `quality_assurance_service.py`, `methodology_rules.py`.

## 2. PART A — FULL ACTIVATION

### A1. Feature inventory → `docs/GO_LIVE_FEATURE_MATRIX.md` (generate from code, then complete)
Build a management command `audit_feature_wiring` that scans URL confs, DRF routers, `App.tsx` routes, admin nav, the P13B registry and package seeds, and prints a matrix. Kiro must make every row green. Seed matrix (extend with anything found in code):

| Area | Feature key(s) | Learner route | Admin control | Free | Course buyer | Plus 249 | Pro 449 | Org |
|---|---|---|---|---|---|---|---|---|
| Courses & player | `courses.preview_cards`, `courses.full_access` | `/courses`, `/learn/:slug` | Courses, ContentStandards | preview lessons | that course | Plus catalogue (as P13A) | all | assigned |
| Card experience (P17) | `cards.narration`, `cards.explore_mode`, `cards.bilingual_side_by_side` | player | Scene Studio | text, guided+module map | full | full | full | full |
| Practice (P14) | `practice.*` | `/practice` | Practice Studio | P13A addendum values | | | | |
| Simulations (P04/P05) | `sim.runs_per_month`, `sim.what_if`, `sim.debrief_ai`, `sim.verified_cert` | `/simulations` | SimulationGenerator + Sim Studio | P13A values | | | | |
| Certificates | `certs.course`, `certs.sim_verified`, `certs.fee` | `/certificates`, `/verify` | Certificates | paid fee | included per P13A | | | |
| AI Coach / Tutor / Workspace | `ai.coach_messages`, `ai.tutor`, `ai.grading_per_month`, `ai.credits` | `/ai-coach`, workspace | AI Control (§3) | limits per P13A | | | | |
| AI Sandbox / Code sandbox | `labs.code`, `labs.ai_sandbox` (+ global switches) | sandbox | Settings + Packages | limited | | | | |
| Gamification | `gamification.leaderboard`, `streak_freeze` | `/leaderboard`, `/badges`, `/challenges` | Challenges, LeaderboardAnalytics | yes | | | | |
| Retention & spaced review (P03) | `review.fsrs`, `companion.*` | dashboard | Notifications | basic | | | | |
| Learning paths / Masar / Roadmaps / Careers | `masar.*`, `paths.*` | `/learning-paths`, `/my-career-path`, `/roadmaps/:id` | LearningPaths, Roadmaps | P13A | | | | |
| Programs, diplomas, instructor-led (P10) | `programs.*` | programs routes | Programs admin | purchase | | | | |
| Bundles & promos (P07) | `bundles.*`, `promo.*` | `/bundles`, checkout | Bundles, Pricing | — | | | | |
| Payments (06/P07) | system | `/checkout` | Finance | — | | | | |
| Knowledge base (P15/P16) | `kb.public_library` (OFF by design), `exam_prep.blueprint_pack` | lesson References, Exam Prep | Knowledge | — | | | | |
| Discussions & reviews | `community.discussions`, `community.reviews` | course pages | Settings + moderation | yes | | | | |
| Analytics for learner | `analytics.personal` | `/learning-analytics` | Analytics | basic | | | | |
| Notifications & email | system | `/notifications` | Notifications, Gmail accounts | yes | | | | |
| Org / B2B seats | `org.*` | org dashboard | Orgs | — | — | — | — | yes |
| Legal & privacy | system | `/legal`, `/privacy` | Legal | yes | | | | |
Exact numeric values come from P13A (and its addenda). Every cell must be **explicit** in the seed (no implicit defaults).

### A2. Precedence (one rule, everywhere)
`maintenance_mode` → global kill switch in `PlatformSettings.feature_*` (OFF = off for everyone) → admin per-user override (P13C) → package entitlement (P13B, HTTP 402 + upsell) → unlock policy (423) → rate limits. Map each `PlatformSettings.feature_*` field to its registry keys in one table in code (`services/feature_switches.py`); the admin "Platform Settings" screen shows which packages are affected when a switch is turned off.

### A3. Admin completeness
- Super Admin nav must expose every area above; each page has list/create/edit/disable/audit where relevant; every admin action writes `AdminAuditLog`.
- Package editor (P13C) shows the full matrix: rows = all registry keys, columns = packages, cells editable, with "preview as user" and diff before save.
- Per-user view: effective entitlements, usage counters, credits, overrides, purchases, certificates, AI usage.

### A4. Wiring tests (CI-blocking)
- `audit_feature_wiring --strict` exits non-zero on any missing wire.
- Playwright: visit every learner and admin route as Free, Plus, Pro, Org, Super Admin; no 404/500, no console errors, no untranslated keys (EN/AR), 402 upsell renders on gated actions.
- Static scan: forbid `coming soon|TODO|FIXME|lorem|mock` in shipped paths (allow-list tests/fixtures).

## 3. PART A — AI KEYS & MODEL CONTROL PARTITION (dedicated, Super Admin only) — `/admin/ai-control`

### 3.1 Purpose
One secure place to manage the credentials of the AI provider(s) that power everything (AWS Bedrock first; optional others), choose models per task, set budgets, test, rotate, and kill-switch — **without redeploying**.

### 3.2 Data model (new app `ai_control` or inside `admin_ai`; additive)
- `AIProviderCredential`: `provider` (aws_bedrock | openai | anthropic | azure_openai | other), `label`, `environment` (test | prod), `region`, `auth_mode` (iam_role | access_keys | api_key), encrypted fields `secret_payload` (JSON: access_key_id, secret_access_key, optional session token, or api_key) stored **only as ciphertext**, `fingerprint` (e.g. last 4 chars + hash prefix), `status` (untested | ok | failing | disabled), `is_primary`, `last_tested_at`, `last_test_result` (non-secret summary), `last_used_at`, `rotated_at`, `rotation_due_at` (default +90 days), `created_by`, `updated_by`, `version`.
- `AITaskRoute`: `task_type` (mirrors `TaskType`), `primary_model_id`, `fallback_model_ids` (ordered), `credential` FK, `max_cost_per_call_usd`, `max_latency_ms`, `temperature_cap`, `enabled` (per-task kill switch), `notes`. Defaults seeded from current `FALLBACK_CHAINS` + `TASK_BUDGETS` (code stays as fallback if DB empty).
- `AIBudget`: global daily/monthly USD and token caps (reuse `PlatformSettings.ai_daily_token_budget`), per-feature caps, alert thresholds (50/80/100%).

### 3.3 Encryption (mandatory)
- Envelope encryption with `cryptography` (Fernet/MultiFernet) using a master key from the server secret store / env `AI_CREDENTIALS_MASTER_KEY` (or AWS KMS data keys when available). The master key is **never** stored in the DB, repo, or admin UI. MultiFernet enables master-key rotation (re-encrypt job).
- DRF serializers: secret fields `write_only=True`; responses return only `fingerprint`, status, metadata. No endpoint, export, log, error, Sentry event, or admin "view" can reveal a stored secret — replace only.
- Logging scrubbers for `AKIA…`, `aws_secret`, `sk-…`, `api_key` patterns in Django logging and Sentry `before_send`.

### 3.4 Access control
- Only role **Super Admin** (P06 permission `ai_control.manage`) can view the page; viewing usage can be granted to Finance/Ops read-only (`ai_control.view_usage`).
- **Step-up MFA** (existing MFA flow) required within the last 5 minutes for: add/replace/disable credential, change primary, change task routing, budgets, global AI kill switch. Each change requires a free-text reason.
- Every action → `AdminAuditLog` (who, what, when, IP, reason; never the secret) + immediate email to all Super Admins through the existing Gmail/SES service.
- Rate-limit the endpoints; lock after repeated failed MFA.

### 3.5 Page layout (`/admin/ai-control`, tabs)
1. **Credentials** — cards per provider/environment: status badge, fingerprint, region, auth mode, last tested/used, rotation due. Actions: Add, Replace (paste new secret → test → save), Test connection, Set primary, Disable. Form fields are password inputs, cleared after submit, never pre-filled.
2. **Test & Discover** — runs `discover_available_models()` + a tiny invoke on each routed model; shows available models in the region and `validate_chains()` results (missing models highlighted).
3. **Model Routing** — table of all `TaskType`s: primary, fallbacks (drag to reorder), budget, temperature cap, enabled toggle; "Reset to code defaults"; diff + MFA to save.
4. **Budgets & Usage** — from `AIUsageLog`: tokens/cost per day, per task, per feature, per package, top users; caps and alerts; projected month-end.
5. **Kill switches** — global "AI paused" (all AI features degrade gracefully with friendly EN/AR messages; non-AI learning keeps working) and per-task.
6. **Rotation** — checklist wizard: add new credential → test → promote to primary → monitor 24 h → disable old. Reminder notifications at rotation_due_at − 14 days.

### 3.6 Runtime integration (fix the current code)
- New `services/ai_credentials.py` resolver used by `ai_service` and `simulation_ai_service`:
  order = active primary DB credential for the current environment → env vars (`AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`) → **default AWS credential chain / IAM role** (recommended for production on AWS).
- Change `AIService.client` so it no longer requires an access-key string (allow the boto3 default chain).
- Cache boto3 clients keyed by `(credential.id, credential.version, region)`; when a credential changes, bump version and publish an invalidation via Redis so all workers (web + rq) pick up the new key **without restart**.
- Routing read from `AITaskRoute` (cached 60 s), falling back to code `FALLBACK_CHAINS`.
- Budget enforcement before each call; on breach → fallback cheaper model or graceful refusal, logged.

### 3.7 Tests (blocking)
Secret never appears in any API response, log line, exception, or HTML (grep tests over captured logs); non-super-admin gets 403; missing MFA step-up gets 401/403; rotation hot-swaps without restart (two workers); kill switch disables AI and the learner UI shows the graceful message; resolver order; routing override + reset; encryption round-trip and master-key rotation job.

### 3.8 Scope note
Payment gateway (Mastercard) credentials stay in the server secret store/env per `06_MASTERCARD_GATEWAY_INPUTS.md` — **not** in this vault. Gmail OAuth accounts stay in the existing `GmailAccount` admin.

## 4. Go-live hardening checklist (all must be ✅)
- Rotate **every** credential that was ever pasted into chats, tickets or documents before launch (AWS keys, Gmail client secret, admin password, gateway credentials); create fresh ones directly in the vault/secret store.
- Change default admin accounts/passwords; enforce MFA for all admin roles.
- `DEBUG=False`, secure cookies, HSTS, CSP, allowed hosts, CORS locked; `.env`, `*credentials*.json`, `db.sqlite3` remain git-ignored; scan git history for secrets and purge if found.
- Payments: `PAYMENT_GATEWAY_MODE=prod` only after sandbox E2E (06); webhook secret set; reconciliation job on.
- Backups (DB + media) with restore test; monitoring & alerts (errors, latency, AI spend, payment failures); rate limits on auth/AI/payment endpoints.
- Content: pilot catalogue passes the P16 Quality Bar; EN/AR parity green.
- Legal pages, privacy (Egyptian PDPL 151/2020 alignment reviewed by counsel), terms, refund policy published.
- Rollback plan + feature switches documented.

## 5. Launch-state register (`docs/LAUNCH_STATE.md`)
Table of every switch and its state at launch with owner and reason. Default: **ON**. Known intentional OFF: `kb.public_library` (KB is internal by design). Anything else OFF must be justified here or the release is blocked.

## Gate (release blocker)
`audit_feature_wiring --strict` green; Playwright role matrix green in EN/AR; AI Control partition live with encrypted vault, MFA step-up, routing, budgets, kill switch, hot rotation; go-live checklist all ✅; launch-state register signed by the owner.

## 6. PART B — THINK & EXTEND
1. Move AI credentials to AWS IAM role + Secrets Manager entirely, keeping the vault only for non-AWS providers.
2. Per-organization BYO-key (enterprise customers bring their own model keys) using the same vault.
3. Cost anomaly detection on AI spend (sudden spikes per user/feature).
