# P18 Full Plan: go-live activation and AI keys (what is left after slice 3)

Base: main 6ac52b4. Branch: eusam/docs-p18f-plan. Docs only: no code, tests or migrations were changed.

Source: `docs/kiro-pack/P18_GO_LIVE_FULL_ACTIVATION_AND_AI_KEYS.md`. Earlier plan: `docs/decisions/P18-AI-CONTROL-PLAN.md` (read on `origin/eusam/feat-p09-task-next`, it is not on main).

Owner rules used here: AI keys are optional and multi-provider, managed from the admin dashboard. Bedrock IAM role comes last. Nothing turns a flag on without a check and a rollback.

Method: read the pack and the code. Status docs were not trusted. Code was read with `git show` and `git grep` on `origin/release/1` (release 1) and on `origin/eusam/feat-p06-otp-mfa`. Nothing was run: no tests, no Postgres, no browser, no network.

Where the code is: main does NOT hold the P18 code yet. `git diff --stat origin/main origin/release/1 -- backend/api/admin_ai backend/services` shows `ai_credentials.py`, `secret_box.py`, `ai_providers.py`, `ai_model_discovery.py`, `log_scrub.py`, `views_ai_control.py`, `views_ai_discovery.py` and migrations 0007 and 0008 only on release 1. Every task below assumes the Lead has merged release 1 into main first. PR 140 (staff TOTP) is on release 1 too (`ADMIN_MFA_REQUIRED`, `django_otp`).

Built in release 1 (checked in code):

| PR | What | Where (release 1) |
|---|---|---|
| 104 | `secret_box` (MultiFernet, env `AI_CREDENTIALS_MASTER_KEY`) | `backend/services/secret_box.py` |
| 109 | vault models, log scrubber | `backend/api/admin_ai/models.py` (`AIProviderCredential`, `AITaskRoute`, `AIBudget`), `backend/services/log_scrub.py` |
| 116 | resolver | `backend/services/ai_credentials.py`, hook in `BedrockClient.client` |
| 135 | multi-provider vault | `backend/services/ai_providers.py`, migration 0008 (`AITaskRoute.provider`) |
| 148 | credentials API | `views_ai_control.py`, routes under `/api/v1/admin/ai-control/credentials/` |
| 157 | model discovery, route save | `ai_model_discovery.py`, `views_ai_discovery.py`, `/credentials/<pk>/discover/`, `/routes/` |
| 101, 102 | probe accepts default chain, permission codes `ai_control.manage` and `ai_control.view_usage` | `ai_probe.py`, `core/permission_catalogue.py` lines 42 to 43 |
| 140 | staff TOTP, recovery codes, step-up helper | `backend/api/users/staff_mfa.py`, users migrations 0010 and 0011 |

## 1. Facts from the code, compared with the pack

| # | Pack says | Code says | Effect |
|---|---|---|---|
| 1 | Step-up MFA within 5 minutes on every vault write (3.4) | `step_up_ok()` in `views_ai_control.py` returns True when `ADMIN_MFA_REQUIRED` is off, and False always when it is on. It never calls PR 140's `require_recent_mfa`. | With the flag off, a stolen super-admin session can store keys. With the flag on, every write is refused. Fix first (T1, ADR-P18-006). |
| 2 | Vault used by the AI service and the probe (3.6) | `BedrockClient.client` uses the resolver. But `ai_probe.ai_configured()` only checks env keys or the boto3 chain, and `ModelRouter.discover_available_models()` (`ai_service.py` line 373) builds its client from the boto3 chain. | A vault-only Bedrock key makes the probe say "not configured", and model discovery for health checks finds nothing. Fix in T11. |
| 3 | Pick the primary credential (3.2 `is_primary`) | No `is_primary`. `_vault_pick` orders by `-rotated_at, -pk`. `rotated_at` is null until a first rotation. On PostgreSQL, a descending sort puts null first. | An unrotated old credential may win over a rotated newer one on Postgres. SQLite tests would not show it. Reasoned from reading, not run. Fix in T9 and T10. |
| 4 | Hot swap without restart, Redis invalidation (3.6) | The cache key is `(source, credential_id, version, region)`, and `resolve()` reads the database on every `.client` access. A rotation bumps `version`, so the next call builds a new client. No Redis code. `docs/closeout/REMAINING.md` talks about a 30 second TTL cache: that is stale text, no TTL exists in `ai_credentials.py`. | Hot rotation already works through the database. Skip Redis (ADR-P18-008). Add a TTL only if profiles show cost. |
| 5 | Routing read from `AITaskRoute`, 60 s cache (3.6) | `ModelRouter._route_chain` reads the row on each call, only `provider="bedrock"`, falls back to the code chain. No cache. | Routes for other providers are saved but never used. The UI must say so until adapters exist (T31). |
| 6 | Multi-provider (owner rule) | `ai_providers.PROVIDERS` has bedrock, openai, anthropic, google_gemini, azure_openai, openai_compatible. `ai_model_discovery` can list models for each (pinned DNS, https only). No chat adapter exists for any non-Bedrock provider. | Keys can be stored and tested for those providers, but no learner call can use them. Adapters are tasks T31 to T35. |
| 7 | Credential fields: auth_mode, environment, status, is_primary, rotation_due_at, last_used_at (3.2) | Model has provider, label, region, encrypted_secret, fingerprint, version, is_active, created_by, created_at, rotated_at, last_tested_at, last_test_ok. | `auth_mode` and `environment` are not added (ADR-P18-009 rule). `is_primary` and `rotation_due_at` are added in T8. |
| 8 | Email alert to all Super Admins on every change (3.4) | No email call in `views_ai_control.py`. Audit rows are written (`api.core.audit.record`) with the fingerprint, never the secret. | Missing. T12. |
| 9 | Test connection (3.5) | `CredentialTestView` only decrypts and validates; it never calls the provider (response says "format valid, not connected"). `CredentialDiscoverView` really calls the provider and caches 5 minutes, but does not set `last_tested_at` or `last_test_ok`. | Status badges would be wrong. T13. |
| 10 | Budgets in USD, tokens, alerts (3.2, 3.5) | `AIBudget` model exists (scope, period, max_calls, max_tokens, max_usd, alert_pct, enabled), enforced nowhere. Real caps: `ai_budget.reserve_call` with env `AI_DAILY_CALL_MAX` (1500) and `AI_USER_DAILY_CALL_MAX` (50), counted in `AIUsageDay`. `AIUsageLog` is read by `core/views.py` but nothing writes it (grep). | No spend or token data exists. P08 task T1 (usage writer) must land before budgets mean anything. |
| 11 | Global "AI paused" and per-task kill switch (3.5 tab 5) | None. `PlatformSettings.feature_ai_sandbox_enabled` and `feature_ai_recommendations_enabled` exist; `ADMIN_AI_OPERATOR_ENABLED` switches only the admin chat (`operator_policy.py`). The module registry (`admin_ai/flags.py` `MODULES`) lists `ai_coach` but no flag read enforces it ("Not enforced yet", docstring). | T14 to T16. |
| 12 | `/admin/ai-control` page (3.5) | No frontend file mentions ai-control (grep over `frontend/src`). Admin routes exist for system-health, integrations, feature-flags and audit-log (`App.tsx` lines 213 to 217, nav in `frontend/src/admin/design/navConfig.ts`). | Whole page is MISSING. T20 to T26. |
| 13 | TOTP key safe (ADR-P06-008 risk 1) | `TOTPDevice.key` is a hex `CharField(max_length=80)` (checked in the installed django-otp). A Fernet token is longer than 80 characters. `start_enrolment` stores it plain (`staff_mfa.py` shortcut comment). | A database read leaks every staff TOTP key. Cannot encrypt in place. ADR-P18-007, T4 to T6. |
| 14 | `audit_feature_wiring`, `GO_LIVE_FEATURE_MATRIX.md`, `LAUNCH_STATE.md`, `feature_switches.py` (A1, A2, 5) | None of the four exists on release 1 (`git grep`). `ENTITLEMENTS_ENFORCE` and the `entitlements.enforce` flag exist but no code reads them (grep). | Part A is MISSING. Tasks T37 to T42, last. |
| 15 | Log scrubber on all logs (3.3) | `ScrubFilter` is wired in `config/settings/production.py` (line 148). Not seen in dev settings. Sentry use was not checked. | Add patterns for other providers' key shapes and a leak test (T7). |
| 16 | No hardcoded model list | `FALLBACK_CHAINS` stays as fallback only. Admin picks come from discovery. Route save refuses ids not listed when discovery worked (ADR-P18-002). | Fine. No change. |

## 2. Classification (REAL, PARTIAL, MISSING) with evidence

| Pack item | Class | Evidence |
|---|---|---|
| 3.2 `AIProviderCredential` encrypted | REAL (fields differ, see fact 7) | models.py, migration 0007 |
| 3.2 `AITaskRoute` | PARTIAL | table and save API exist; no read API, no reset, no pause, no per-call limits |
| 3.2 `AIBudget` | PARTIAL | model only, not enforced, no API |
| 3.3 Fernet with master key, fails closed | REAL | `secret_box.py`: missing key raises `SecretBoxUnavailable` |
| 3.3 Master-key rotation job | MISSING | `secret_box` has no re-encrypt; no command found |
| 3.3 Write-only serializers, fingerprint only | REAL | `_present()` returns fingerprint, no secret; tests `tests_ai_control_credentials.py` |
| 3.3 Log scrubbers | PARTIAL | `log_scrub.py`; production only; patterns not checked against non-AWS keys |
| 3.4 Super Admin only | REAL | `ai_control.manage` and `ai_control.view_usage`, superuser-only (no Django perm) |
| 3.4 Step-up MFA | PARTIAL (unsafe) | fact 1 |
| 3.4 Reason on every change | PARTIAL | required, but any non-empty text up to 500 characters; ADR-P18-003 asked 10 or more |
| 3.4 Audit row | REAL | `audit.record` in `_audit` |
| 3.4 Email to Super Admins | MISSING | fact 8 |
| 3.4 Rate limit | REAL | `CredentialWriteThrottle` 20 per hour, test 30 per hour |
| 3.4 Lock after failed MFA | REAL (in PR 140) | `staff_mfa.check_lock`, 5 failures, 15 minutes |
| 3.5 Credentials tab | MISSING | no frontend |
| 3.5 Test and Discover | PARTIAL | API real (discover), no UI, last_test not updated |
| 3.5 Model Routing tab | PARTIAL | save API only |
| 3.5 Budgets and Usage tab | MISSING | no usage rows (fact 10) |
| 3.5 Kill switches | MISSING | fact 11 |
| 3.5 Rotation wizard, reminders | MISSING | no `rotation_due_at`, no job |
| 3.6 Resolver order vault, env, chain | REAL | `ai_credentials.resolve` |
| 3.6 Client without access-key string | REAL | `BedrockClient.client` uses `resolved.keys()` or None for the chain |
| 3.6 Cache by (id, version, region) | REAL | `Resolved.cache_key` |
| 3.6 Redis invalidation | not needed | fact 4 |
| 3.6 Routing from DB with code fallback | REAL (Bedrock only) | `_route_chain`, `get_fallback_chain` |
| 3.6 Budget enforced before each call | PARTIAL | env call caps only |
| 3.7 Tests: no secret in output, 403, rotation, resolver order, round trip | PARTIAL | tests exist for the built parts (`tests_ai_control_credentials.py`, `tests_ai_credentials_resolver.py`, `test_secret_box.py`, `tests_log_scrub.py`); no two-worker, master-key-rotation or kill-switch tests |
| 3.8 Payment and Gmail keys outside vault | REAL (by absence) | nothing of that kind in vault code |
| 4 Go-live hardening list | MISSING as one list | pieces in P09 runbooks; no single checklist file in this folder |
| 5 Launch-state register | MISSING | fact 14 |
| A1 to A4 inventory, precedence, admin completeness, wiring tests | MISSING | fact 14 |
| B1 to B3 (IAM and Secrets Manager, BYO key, cost anomaly) | not planned now | ADR-P18-010 keeps B1 as the last step; B2 and B3 are later |

Mapping of the older plan (`P18-AI-CONTROL-PLAN.md`) tasks 1 to 16: 1, 2, 3, 4, 5, 8, 9, 10 are built (REAL). 6 is built for production only. 7 was replaced by PR 140 but is not wired. 11 and 12 are partial. 13, 15, 16 are missing. 14 is dropped (fact 4).

## 3. Conflicts and the rule taken

1. **ADR-P18-003 says writes stay off until a real second factor exists. Code lets them through when `ADMIN_MFA_REQUIRED` is off.** Rule: vault writes always need `require_recent_mfa(force=True)`. Enrolment works only when `ADMIN_MFA_REQUIRED` is on (PR 140 returns 404 otherwise), so the flag goes on before the first vault write. Keys are optional, so env keys keep AI working in the meantime. ADR-P18-006.
2. **ADR-P06-008 forbids turning `ADMIN_MFA_REQUIRED` on before three conditions** (gate on every staff view, hardened first enrolment, TOTP key encrypted). Rule: P18 adds only the third (T4 to T6). The first two belong to the P06 gate PR. The flag waits for all three.
3. **Pack: Redis invalidation. Code: database read per call.** Rule: keep the database read (ADR-P18-008).
4. **Pack: `auth_mode`, `environment`, `status` columns.** Rule: not added. Auth mode follows the provider. One server holds one environment, and staging has its own database. Status is computed from `is_active`, `last_test_ok`, `last_tested_at`. Owner may change.
5. **Pack: per-route `credential` FK, `max_cost_per_call_usd`, `max_latency_ms`, `temperature_cap`.** Rule: not added. A route uses the primary credential of its provider. Per-call limits wait for usage data. Owner may change.
6. **Pack: IAM role is the recommended production path. Owner: IAM last.** Rule: owner wins. ADR-P18-010 puts the role step after every other step, and says how it fits with `AI_VAULT_STRICT`.
7. **ADR-P18-005 (on branch p09-task-next) says "no admin screen or API for the vault yet".** That is stale: PR 148 and 157 added the API. The ADR was not edited here. The new ADRs use numbers 006 to 010. Numbers 001 to 005 are taken (001 to 003 and 005 on `eusam/feat-p09-task-next`, 004 on main).
8. **`PlatformSettings.ai_primary_model` and three siblings are dead fields** (older plan, conflict 2). Rule: `AITaskRoute` wins. The fields stay (no deletes) and become read-only hints in Django admin (T27).
9. **Pack asks for env flags to be switched from the dashboard.** The flags in section 5 are process environment (`os.getenv`), set on the server. Rule: the dashboard shows them read-only with live preconditions (T28, T29). Only DB-backed controls (feature registry, kill switch, route pause) are editable. ADR-P18-009.
10. **Non-Bedrock routes can be saved but are ignored at runtime** (fact 5). Rule: the UI labels them "saved, not used until the adapter is on", and `AI_MULTI_PROVIDER_ENABLED` (new, default off) gates the adapters (T31).

## 4. Ordered small tasks (all additive, none longer than one day)

Layers: M model+migration, A API or service, F frontend, D admin (Django admin or dashboard controls), T tests only. Each task is one branch and one PR. Migration "yes" means the number comes from the Lead. "Dep" names the merged PR or earlier task. R1 means release 1 merged to main (PR 104, 109, 116, 135, 148, 157, 101, 102, 140).

### Wave 1: close the unsafe gaps before any key is stored

| # | Layer | Task | Files (new unless marked) | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T1 | A | Replace `step_up_ok` with PR 140's `require_recent_mfa(force=True)` on every write view (create, rotate, deactivate, test, discover, routes). Return 403 code `mfa_step_up_required`. Reason must be 10 or more characters. | edit `backend/api/admin_ai/views_ai_control.py`, `views_ai_discovery.py` | no | no MFA gives 403; recent MFA passes; reason 9 characters fails; GET list needs no step-up; flag off still blocks writes | R1, ADR-P18-006 |
| T2 | A | `manage.py check_ai_vault`: master key present and valid, every active row decrypts, prints counts and fingerprints only (never values). Exit non-zero on failure. | new `backend/api/admin_ai/management/commands/check_ai_vault.py`, `tests_check_ai_vault.py` | no | no key fails; bad token row is counted; output holds no secret text | R1 |
| T3 | A | `manage.py reencrypt_ai_vault`: moves rows to the newest master key (MultiFernet rotate). Dry run by default, `--apply` to write, one transaction per row, audit row per run. | new command, tests | no | rotate with old and new key; dry run writes nothing; one bad row does not stop the rest | T2 |
| T4 | M | Add `encrypted_totp_key` (text, blank) to `StaffMFAState`. | edit `backend/api/users/models.py`; new users migration | yes (number from the Lead) | model test; up, down, up on Postgres | PR 140, ADR-P18-007 |
| T5 | A | Enrolment keeps a random placeholder in `TOTPDevice.key` and stores the real key with `secret_box` in `encrypted_totp_key`. Verify decrypts into memory, sets `device.key` on the in-memory object only, never saves it. Master key missing: enrol and verify refuse with 503, never fall back. | edit `backend/api/users/staff_mfa.py`; edit `tests_staff_mfa.py` | no | round trip; DB row holds placeholder not real key; wrong code still counts as failure; missing master key refuses | T4, PR 104 |
| T6 | A | `manage.py encrypt_staff_totp_keys`: move any existing plain key into `encrypted_totp_key`, then overwrite `TOTPDevice.key` with a placeholder. Dry run by default. Idempotent. | new command in `backend/api/users/management/commands/`, tests | no | second run changes nothing; user can still verify after; dry run writes nothing | T5 |
| T7 | T | Scrubber and leak sweep: add patterns for `sk-`, `sk-ant-`, `AIza`, Azure style keys and `Bearer` tokens; one test posts a canary secret to every ai-control endpoint and greps captured logs, responses and audit rows. Wire `ScrubFilter` in dev settings too. | edit `backend/services/log_scrub.py`, `config/settings/dev.py`; new `tests_ai_control_leak_sweep.py` | no | canary never appears in any response, log line, audit row or exception text | R1 |

### Wave 2: data and API the page needs

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T8 | M | Add `AIProviderCredential.is_primary` (bool) and `rotation_due_at` (datetime, null); `AITaskRoute.paused` (bool, default false). Partial unique constraint: one primary per provider among active rows. Backfill: newest active row per provider becomes primary (additive data step in the same migration, reversible). Rotation due default +90 days on create (code, not DB default). | edit `backend/api/admin_ai/models.py`; new admin_ai migration | yes (number from the Lead) | constraint blocks a second primary; backfill picks one; up, down, up | R1 |
| T9 | A | Resolver picks the primary first, then the newest active by `-pk`, never by null `rotated_at`. New `POST .../credentials/<pk>/primary/` (step-up, reason, audit). Setting a primary clears the old one in one transaction. | edit `backend/services/ai_credentials.py`, `views_ai_control.py`, `urls.py` | no | order test with a never-rotated old row and a rotated new row; set-primary swaps once; deactivated primary falls to next | T8, T1 |
| T10 | T | Run the T8 constraint, the T9 ordering and the PR 140 lock test on PostgreSQL (the CI or a local Postgres, one test run at a time). Record the result in `.usam-ops/plan/TESTING.md`. | new `tests_postgres_p18.py` (skipped on SQLite) | no | the three checks pass on Postgres | T8, T9 |
| T11 | A | `ai_probe.ai_configured()` and `ModelRouter.discover_available_models()` use `ai_credentials.resolve()` (so a vault key counts). Probe reads `resolved.source` and shows it in the health payload (source name only). | edit `backend/services/ai_probe.py`, `ai_service.py` (line near 373), `views_ops.py` if it shapes health | no | vault-only Bedrock key: `ai_configured` true and discovery uses it; none: false; no secret in health JSON | R1, P08 ADR-004 note |
| T12 | A | Email to all Super Admins after every successful write (create, rotate, deactivate, primary, route save, kill switch, budget). Text holds provider, label, fingerprint, actor, time, reason, never the secret. A mail failure is logged and never fails the write. | new `backend/api/admin_ai/ai_control_alerts.py`; edit write views; tests | no | one mail per write; no secret in body; mail error does not change the response | T1; owner input 4 |
| T13 | A | Discover and Test set `last_tested_at` and `last_test_ok` (discover = live result). `_present` adds `status` (untested, ok, failing, disabled), `is_primary`, `rotation_due_at`. New `GET .../routes/` returns each task, its saved route, the code default chain, and the effective chain. | edit `views_ai_control.py`, `views_ai_discovery.py`; new `views_ai_routes.py`; `urls.py` | no | status values; effective chain equals `get_fallback_chain`; non-Bedrock route flagged `inactive_reason` | T8, T9 |
| T14 | A | Kill switch core: add module `ai_core` (default on) to `MODULES` in `admin_ai/flags.py`; `AIService` refuses a call when `ai_core` is off or the task route is `paused`, returning the same "not configured" result callers already handle, with a reason code `ai_paused`. Never raises. | edit `backend/api/admin_ai/flags.py`, `backend/services/ai_service.py` | no | off: no boto3 call is made; per-task pause blocks only that task; flag read error keeps AI on and logs once (ADR-P18-008) | T8, P06 flag evaluator (on main) |
| T15 | A | `POST .../ai-control/kill-switch/` for global and per-task (step-up, reason, audit, email). Pausing a task with no route row creates one from the code defaults, paused. | new `views_ai_killswitch.py`; `urls.py`; tests | no | each scope; audit and mail; non-super-admin 403 | T1, T12, T14 |
| T16 | A | Soft reset: `POST .../routes/<task>/reset/` sets `enabled=false` so the code chain is used (no delete). Audited. | edit `views_ai_routes.py`; tests | no | reset gives code chain; row stays | T13 |
| T17 | A | Rotation reminders: daily rq job notifies Super Admins when `rotation_due_at` minus 14 days passes, once per credential per stage. | new `backend/tasks/ai_rotation_tasks.py`; tests | no | date edges; no repeat; no secret | T8, T12 |

### Wave 3: budgets (needs real usage rows)

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T18 | A | Budgets API: list and edit `AIBudget` rows (scope, period, max_calls, max_tokens, max_usd, alert_pct, enabled), step-up, reason, audit. | new `views_ai_budgets.py`; `urls.py`; tests | no | validation (negative, over 100 percent); audit | T1; model exists |
| T19 | A | Enforcement behind `AI_BUDGET_V2_ENABLED` (new, default off): `reserve_call` also checks enabled `AIBudget` rows for calls and tokens, then USD from a price table kept in code and shown to the admin. Breach: use the next cheaper model in the chain, else refuse. Alert row at `alert_pct`. Env call caps stay as the hard stop. | edit `backend/services/ai_budget.py`; new `backend/services/ai_prices.py`; tests | no | flag off equals today; breach falls to cheaper; alert once per period; count survives cache flush | T18, P08 T1 (usage writer) |
| T20 | A | Usage board read API from `AIUsageLog` and `AIUsageDay`: per day, per task, per model, top users, projected month end. | new `views_ai_usage.py`; tests | no | empty data gives empty lists; `view_usage` sees totals and user ids only, no prompts | P08 T1 |

### Wave 4: the page, `/admin/ai-control`

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T21 | F | Staff MFA pages: `/admin/security` with enrol (QR from otpauth URI), confirm, recovery codes shown once, regenerate. Needed before the flag. | new `frontend/src/pages/AdminSecurity.tsx`, `frontend/src/api/staffMfa.ts`; `App.tsx`; nav; `en.json`, `ar.json` | no | vitest: render, enrol steps, codes shown once; RTL | PR 140 endpoints (`/api/v1/auth/staff-mfa/`) |
| T22 | F | Step-up modal (code or recovery code, reason field) used by all writes. On 403 `mfa_step_up_required` it opens, verifies, then retries once. | new `frontend/src/components/admin/StepUpDialog.tsx` | no | retry once; wrong code message; focus trap | T21 |
| T23 | F | Page shell: route `/admin/ai-control`, nav entry, permission gate (hidden for non-super-admins), seven tab skeleton, EN and AR keys, empty and error states. | new `frontend/src/pages/AdminAIControl.tsx`; edit `App.tsx`, `frontend/src/admin/design/navConfig.ts`, `frontend/src/api/admin.ts`, `en.json`, `ar.json` | no | route renders; non-super-admin sees no entry; RTL snapshot | T13 |
| T24 | F | Credentials tab: cards (status badge, fingerprint, region, last tested and used, rotation due), Add, Replace, Disable, Set primary. Password inputs, cleared after submit, never pre-filled. | new component files; tests | no | secret field cleared; no secret in DOM after submit; provider fields follow `ai_providers` | T9, T22, T23 |
| T25 | F | Test and Discover tab, and Model Routing tab (reorder with up and down buttons as well as drag, diff before save, Reset to code defaults, non-Bedrock rows labelled "saved, not used yet"). | new component files; tests | no | keyboard reorder; diff; 422 unlisted message | T13, T16 |
| T26 | F | Budgets and Usage tab, Kill switches tab (global and per task) and Rotation tab (wizard: add, test, promote, watch 24 h, disable old). Learner side: one shared EN/AR "AI is paused" message used where AI features fail (reuse the pattern in `AICoachUnavailable.test.tsx`). | new component files; edit AI Coach and workspace pages to show the message | no | each tab renders; paused message in both languages | T15, T17, T19, T20 |

### Wave 5: admin controls and launch state

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T27 | D | Django admin: register `AIProviderCredential` (list only, no add, no secret field shown, fingerprint only), `AITaskRoute`, `AIBudget`. Mark `PlatformSettings.ai_*` model fields read-only with a hint that points to `/admin/ai-control`. | edit `backend/api/admin_ai/admin.py`, `backend/api/core/admin.py` | no | secret field absent from the form; add refused for credentials | R1 |
| T28 | D | Launch-state API (read only): for every flag in section 5, name, current value, default, and each precondition as pass or fail (master key ok, staff enrolled count, vault credential tested, usage rows exist, and so on). | new `backend/api/admin_ai/views_launch_state.py`; `urls.py` | no | values match settings; no secret; super admin only | R1 |
| T29 | F | Launch-state card on `/admin/feature-flags` (read only table with the rollback line per flag). | edit `AdminFeatureFlags.tsx`, `api/admin.ts`, i18n | no | renders pass and fail rows | T28 |
| T30 | A | `manage.py go_live_preflight --flag NAME`: runs the section 5 checks for one flag and prints PASS or FAIL lines. Used in the deploy sheet. | new command; tests | no | each flag name; unknown name fails | T28 |

### Wave 6: other providers (after the owner names which ones)

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T31 | A | Adapter interface and routing for non-Bedrock providers behind `AI_MULTI_PROVIDER_ENABLED` (new, default off). One `invoke(messages, model_id, limits)` shape, token usage returned, call goes through `reserve_call` and the usage writer. At call time resolve DNS again, check the IP with `ai_providers.ip_blocked`, pin it, no redirects (ADR-P18-005 rule). | new `backend/services/ai_adapters/__init__.py`, `base.py`; edit `ai_service.py` | no | flag off: Bedrock only as today; private IP refused; redirect refused; no credential: not configured | R1, P08 T1, T14 |
| T32 | A | Adapter: `openai` and `openai_compatible` (one HTTP shape). | new `ai_adapters/openai_compat.py`; tests with a local fake server | no | request shape; error mapping; secret not in logs | T31 |
| T33 | A | Adapter: `anthropic`. Only if the owner wants it. | new `ai_adapters/anthropic.py` | no | same set | T31 |
| T34 | A | Adapter: `google_gemini`. Only if the owner wants it. | new `ai_adapters/gemini.py` | no | same set | T31 |
| T35 | A | Adapter: `azure_openai` (host must end with `.openai.azure.com`). Only if the owner wants it. | new `ai_adapters/azure.py` | no | same set | T31 |

### Wave 7: Part A (full activation matrix), last

| # | Layer | Task | Files | Mig | Tests | Dep |
|---|---|---|---|---|---|---|
| T36 | A | `services/feature_switches.py`: one table mapping each `PlatformSettings.feature_*` field to registry keys, and the precedence order from pack A2. Admin Platform Settings shows which packages a switch affects. | new file; edit `core/admin.py` | no | every `feature_*` field mapped | P13B registry task (check name at build) |
| T37 | A | `manage.py audit_feature_wiring` report mode: scans URL confs, `App.tsx`, admin nav, the registry and package seeds; prints a matrix and writes `docs/GO_LIVE_FEATURE_MATRIX.md`. Exit 0. | new command; tests on a fixture tree | no | finds a known missing wire in a fixture | T36 |
| T38 | A | `--strict` mode: non-zero exit on any missing wire, with an allow-list file for intentional OFF. | edit command; new `docs/launch/allowlist.txt` | no | strict fails on missing wire; allow-list passes | T37 |
| T39 | T | Static scan test: forbid `coming soon`, `TODO`, `FIXME`, `lorem`, `mock` in shipped paths, with an allow-list for tests and fixtures. | new test file | no | scan finds a planted word | none |
| T40 | D | `docs/LAUNCH_STATE.md`: table of every flag, state at launch, owner, reason; a test fails when a flag in `settings` is missing from the table. `kb.public_library` stays OFF by design. | new doc and test | no | test fails on an unlisted flag | T28 |
| T41 | T | Playwright role matrix (Free, Plus, Pro, Org, Super Admin) in EN and AR: no 404 or 500, no console error, no raw i18n key. | new spec files | no | the spec itself | P09 Playwright runner (ADR-P09-004), T38 |
| T42 | T | Two-client hot rotation test: two `BedrockClient` objects, rotate, both rebuild on the next call without restart; and rq worker import path. | new test file | no | version change rebuilds both | T9 |

Total: 42 tasks (T1 to T42). By layer: 2 model+migration (T4, T8), 25 API or service, 7 frontend, 3 admin (T27, T28, T40), 5 tests (T7, T10, T39, T41, T42; T7 also edits the scrubber).

Suggested merge order: T1, T2, T7, T4, T5, T6, T8, T9, T11, T12, T13, T14, T15, T16, T3, T21, T22, T23, T24, T25, T10, T42, T27, T28, T29, T30, then T17, T18, T19, T20, T26 once P08 T1 lands, then T31 to T35, then T36 to T41.

## 5. Flag activation sequence

Every flag is process environment unless noted. The owner or the Lead sets it on the server. "Verify" runs first. "Rollback" is one step. All flags keep today's default (off) until their row is done. Before every step: database backup id recorded, previous SHA recorded.

| Step | Flag or action | Turn on only after (verify) | Rollback |
|---|---|---|---|
| S0 | Deploy release 1 plus this plan's wave 1 and 2 code with all flags at default | health, migrations list match, `check_ai_vault` (T2) prints PASS or "no key set" | previous SHA and the backup |
| S1 | Set `AI_CREDENTIALS_MASTER_KEY` (not a flag). One or more Fernet keys, newest first. Owner keeps a copy outside the repo and outside chat. | `check_ai_vault` PASS | unset it; the vault refuses, env keys still work. Losing the key loses stored secrets (re-enter them). |
| S2 | `ORIGIN_CHECK_MODE` from `log` to `enforce` (P09, not P18; included for go-live order) | 7 days of log mode with no real client blocked; steps in `docs/runbooks/origin-check-enforce.md` (read on branch p09-task-next, not re-checked) | set `off` or `log` |
| S3 | `ADMIN_MFA_REQUIRED=true` | T4, T5, T6 merged and `encrypt_staff_totp_keys` run; the P06 gate PR merged (ADR-P06-008 items 1 and 2); T21 page works; T10 Postgres lock test passes; at least two super admins enrolled with recovery codes saved; break-glass `reset_staff_mfa` tried on staging | set false. If a user is locked out: `reset_staff_mfa --email --operator` |
| S4 | First credential added from `/admin/ai-control` (no flag). Test, then discover. | step-up passes; audit row exists; alert mail arrives; discover lists models | Disable the credential (soft) |
| S5 | `AI_VAULT_ENABLED=true` | S1 and S3 done; credential tested live (discover ok); routes saved; T11 merged so the probe shows `source: vault`; one probe call answered | set false: Bedrock goes back to env keys or the chain. Other providers resolve to none. |
| S6 | `AI_MULTI_PROVIDER_ENABLED=true` (T31) | owner names providers; adapter tests pass; each provider has a tested credential and one probe call; DNS re-check test passes | set false: routes fall to the Bedrock chain |
| S7 | `AI_BUDGET_V2_ENABLED=true` (T19) | P08 T1 has written usage rows for 7 days; the usage board matches `AIUsageDay`; caps set by the owner | set false: env call caps only |
| S8 | `AI_VAULT_STRICT=true` | 7 days on the vault with no "falling back" warning in logs | set false |
| S9 | Kill switch drill (not a flag): flip `ai_core` off and on in staging; learner sees the paused message in EN and AR; non-AI pages work | drill passes; audit and mail seen | flip back on |
| S10 | `ENTITLEMENTS_ENFORCE=true` (and registry key `entitlements.enforce`) | P13B enforcement tasks merged (today nothing reads the flag); T38 strict matrix green; package seeds explicit | set false |
| S11 | `JOURNEY_V2_ENABLED=true` | `journeyize_courses` dry run on staging; P01 tests pass; learner walk-through in EN and AR | set false: `structure_version=2` courses stop using the journey routes (code comment in `journey_flag.py`) |
| S12 | `KB_GROUNDING_ENABLED=true` | S5 done; KB chunks ingested; overlap guard test passes | set false |
| S13 | `SIM_ENGINE_V2_ENABLED=true` | P04 tests pass; AI rival policy (ADR-P04-006) checked if the AI is used | set false: v2 routes answer 404 |
| S14 | `ORDER_REF_V2`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, one at a time, manual provider only | P07 tests and migrations proven up, down, up on Postgres; checkout walk-through | set false each; old rows stay |
| S15 | `PUBLISH_FLOOR_MODE=block` | pilot catalogue passes the 35 card floor in the P16 report | set `warn` |
| S16 | `PAYMENTS_ENABLED` | NOT in this plan. HARD STOP: sandbox end-to-end and the Mastercard inputs from the owner come first. | stays false |
| S17 | `KB_PUBLIC_LIBRARY_ENABLED` | stays OFF by design (pack section 5) | n/a |
| S18 | Bedrock IAM role, LAST (ADR-P18-010) | all steps above stable for 7 days; owner has attached a role with InvokeModel and ListFoundationModels in the Bedrock region; staging proof with env keys unset and the vault Bedrock row disabled | re-add the vault Bedrock credential or the env keys, and set `AI_VAULT_STRICT` back |

`ADMIN_AI_OPERATOR_ENABLED` is already on when unset (`operator_policy.py`); it is a kill switch for the admin chat, left as is. `ADMIN_AI_OPERATOR_ENABLED` and `ai_core` are different switches; the page must show both.

## 6. What will not change

- Env Bedrock keys and the boto3 chain keep working exactly as now, until S18.
- `FALLBACK_CHAINS`, `TASK_BUDGETS` and the hardcoded ids stay as the code fallback. No new hardcoded model list.
- No deletes: credentials are disabled, routes are reset by `enabled=false`, `PlatformSettings.ai_*` fields stay, old TOTP rows are overwritten only by the backfill command with a placeholder.
- Payment gateway keys and `GmailAccount` stay out of the vault (pack 3.8). `PAYMENTS_ENABLED` stays off. `kb.public_library` stays off.
- No flag is turned on by any task. The sequence in section 5 is run by the owner or Lead.
- No secret value in code, docs, env files, logs, audit rows, API responses or the browser.
- AI content stays draft.

## 7. Owner inputs

| # | Input | Status |
|---|---|---|
| 1 | Where the master key lives in production (server env file or a secret store), and who holds the copy | Open. Default taken, owner may change: env `AI_CREDENTIALS_MASTER_KEY` (ADR-P18-001). |
| 2 | Second factor for vault writes: TOTP from PR 140 | Default taken, owner may change (ADR-P18-006). Passkeys stay later (ADR-P06-002). |
| 3 | Which AI providers are wanted at launch beyond Bedrock | Open. T33 to T35 wait for the answer. |
| 4 | Which email service sends the Super Admin alert (SES backend or a `GmailAccount`) | Open. Default taken: Django mail backend already configured; owner may change. |
| 5 | Daily and monthly spend caps in USD and the price table source | Open. Needed at S7. |
| 6 | IAM role for the server with Bedrock invoke and list rights in the Bedrock region | Open. Needed at S18 only. |
| 7 | Staff to enrol first (at least two super admins) and where recovery codes are kept | Open. Needed at S3. |
| 8 | Rotation period (pack says 90 days) | Default taken, owner may change. |
| 9 | Rotate every credential that was ever pasted into chats or documents (pack section 4). The F-01b redaction round showed three values printed into a tool log. | Owner action. Not done by any task here. |

## 8. Not checked

Tests, migrations, Postgres, a browser and the network were not run. Not read: `AdminIntegrations.tsx`, `AdminSystemHealth.tsx` (whether they show AI source), `core/audit.py` internals, `ai_model_discovery.py` bodies beyond function names, `enhanced_course_generator.py` and `course_generator.py` (touched by release 1; only the grep for `boto3.client(` was used: it finds clients only in `ai_service.py`, `ai_model_discovery.py`, `cognito_service.py` and `ses_email_backend.py`), the P13B registry code (name of the registry task is not confirmed), the P06 gate PR (not seen as a branch), Sentry use, the second `AI_VAULT_ENABLED` read at `base.py` line 264 (appears in the grep once more than line 275), `docs/runbooks/origin-check-enforce.md` text. The Postgres null-ordering claim in fact 3 is reasoning from the database rule, not a test. The 30 second TTL line in REMAINING.md was compared with `ai_credentials.py` only.

Risks: T4 and T8 add migrations and need an up, down, up check on Postgres. T14 changes the call path of every AI feature: it must fail open (AI stays on) if the flag read errors, per ADR-P18-008. T5 touches staff login: wrong handling can lock out all staff, so `reset_staff_mfa` must be proven on staging before S3.
