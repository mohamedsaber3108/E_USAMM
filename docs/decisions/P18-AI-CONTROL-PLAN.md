# P18 section 3: AI Control audit and plan

Branch `eusam/feat-p18-ai-control`, stacked on PR 98 (`ee76b89`) on PR 96.
Source: `docs/kiro-pack/P18_GO_LIVE_FULL_ACTIVATION_AND_AI_KEYS.md` section 3.
Everything below was checked against code, not against status docs.

## 1. Audit of each requirement

| Requirement (3.x) | Class | Evidence |
|---|---|---|
| Vault: encrypted credential model (3.2, 3.3) | MISSING | No `AIProviderCredential`. `cryptography` is not a direct dependency (only `python-jose[cryptography]` in `backend/pyproject.toml`). No `AI_CREDENTIALS_MASTER_KEY` anywhere. |
| Write-only and masked secrets, log scrubbers (3.3) | MISSING | No serializer or scrubber. Nothing stores secrets today, so nothing leaks yet. |
| Step-up MFA, reason, audit, email alert (3.4) | PARTIAL | `AdminAuditLog` exists (`backend/api/core/models.py:350`, columns `reason`, `correlation_id`, `approval_id` added by PR 98). Audit helpers `_audit_log` and `_audit_log_strict` in `backend/api/admin_ai/views.py`. Email: `GmailAccount` in `backend/api/core/models.py:18`. No step-up: the only MFA is Cognito login MFA (`backend/api/users/urls.py` `cognito/mfa/verify/`). No `django-otp`. |
| Permissions `ai_control.manage`, `ai_control.view_usage` (3.4) | MISSING | `backend/api/core/permission_catalogue.py` holds only finance and legal codes. The catalogue adapter points at Django perms. Current AI admin views use `IsSuperuser` and `IsAdminUser` in `backend/api/admin_ai/views.py`. |
| Test connection (3.5 tab 2) | PARTIAL | `services/ai_probe.py` runs a tiny capped call (cron, `AIProbeDay`). Nothing runs on demand against a chosen credential. |
| Model discovery (3.5 tab 2, 3.6) | PARTIAL | `ModelRouter.discover_available_models()` and `validate_chains()` exist in `backend/services/ai_service.py` (about lines 358 to 420). They use `boto3.client("bedrock")` and the default chain. No endpoint or UI calls them. |
| `AITaskRoute` per-task routing (3.2, 3.6) | MISSING | Routing is code only: `ModelRouter.FALLBACK_CHAINS` (line 206), `TASK_BUDGETS` (line 313), hardcoded model ids (lines 99 to 162, 333). `PlatformSettings.ai_primary_model` and three siblings exist (`backend/api/core/models.py:134`) but `ai_service.py` never reads them: they are dead settings. |
| Budgets (3.2, 3.5 tab 4) | PARTIAL | `services/ai_budget.py` counts calls per day and per user in `AIUsageDay`, cap from env. `PlatformSettings.ai_daily_token_budget`, `ai_rate_limit_rpm` exist but are not enforced in the call path. `AIUsageLog` model exists (`backend/api/core/models.py:311`). No USD cap, no monthly cap, no alert thresholds. |
| Kill switches (3.5 tab 5) | PARTIAL | `PlatformSettings.feature_ai_sandbox_enabled`, `feature_ai_recommendations_enabled`. No global "AI paused", no per-task switch, no friendly EN/AR degrade path in `ai_service`. |
| Hot rotation (3.6) | MISSING | `BedrockClient` reads env once in `__init__` and caches `_bedrock_runtime` for the process life. No resolver, no version key, no invalidation. |
| IAM default chain (3.6) | PARTIAL, task 1 fixes | Before this slice `BedrockClient.client` built nothing unless `AWS_ACCESS_KEY_ID` was set. Fixed in commit `56a863d`. |

## 2. Conflicts and traps found

1. `services/ai_probe.py` `ai_configured()` still requires both env keys. With an IAM role the probe says "not configured" and never runs. Fix in task 2 (kept out of task 1 to stay small).
2. `PlatformSettings.ai_*` model fields are not used by the runtime. The plan must pick one source of truth. Recommendation: `AITaskRoute` wins, and the four old fields become read-only hints. Do not delete them (no deletes).
3. `simulation_ai_service` has no own client. It calls `get_ai_service()` (`backend/services/simulation_ai_service.py:12`), so one resolver in `ai_service` covers it. The pack says the resolver is used by both: that is true by inheritance.
4. The pack says `AIService.client`. The real class is `BedrockClient` (property `client`), reached through `AIService.bedrock`.
5. The pack says "existing MFA flow". The only MFA is Cognito login MFA. It cannot prove "MFA within 5 minutes" for an action. See ADR 3.
6. `services/course_generator.py` and `scripts/*.py` build their own clients from env keys. They bypass any vault. Out of scope now; list them as follow-up.
7. Model ids are hardcoded in `ai_service.py`. The repo rule says discover dynamically. `FALLBACK_CHAINS` stays as the fallback only.
8. `.github/workflows` cannot be pushed with the current key. No workflow changes are planned.

## 3. Ordered small additive tasks

Each task is one PR, additive, no deletes.

| # | Task | Files | Migration | Test |
|---|---|---|---|---|
| 1 | DONE. Default credential chain when explicit keys are empty | `backend/services/ai_service.py` | none | `backend/api/admin_ai/tests_ai_client_credentials.py` (3 tests, mocks) |
| 2 | `ai_probe.ai_configured()` accepts the default chain | `backend/services/ai_probe.py` | none | extend `tests_ai_probe.py` |
| 3 | Permission codes `ai_control.manage`, `ai_control.view_usage` in the catalogue | `backend/api/core/permission_catalogue.py` | none (code adapter) | extend `tests_permission_catalogue.py` |
| 4 | Crypto helper: `MultiFernet` from `AI_CREDENTIALS_MASTER_KEY`, fails closed if unset; add `cryptography` to `backend/pyproject.toml` | new `backend/services/secret_box.py` | none | round trip, key rotation, missing key |
| 5 | Models `AIProviderCredential`, `AITaskRoute`, `AIBudget` in `admin_ai` | `backend/api/admin_ai/models.py` | one additive `0002` (check next number) | model tests, fingerprint only |
| 6 | Log scrubber for key patterns (Django logging filter, Sentry hook if Sentry is present) | new `backend/services/log_scrub.py`, `settings` LOGGING | none | captured-log grep test |
| 7 | Step-up service (ADR 3): short-lived signed grant, reason required | new `backend/services/step_up.py` | none | expiry, reason, wrong user |
| 8 | Resolver `services/ai_credentials.py`: DB primary, then env, then default chain; client cache keyed by `(id, version, region)` | new file, small hook in `BedrockClient` | none | resolver order, hot swap |
| 9 | Credentials API: write-only, masked, test connection, audit plus email alert, rate limit | new `backend/api/admin_ai/views_ai_control.py`, `urls.py` | none | 403 for non-super-admin, no secret in response or logs |
| 10 | Discovery endpoint with code fallback (ADR 2) | same views file | none | mocked boto3 |
| 11 | Routing from `AITaskRoute`, 60 s cache, reset to defaults | `ModelRouter` hook, views | none | override and reset |
| 12 | Budgets (USD and tokens), alert thresholds, enforce before call | `services/ai_budget.py` | additive if new fields | breach falls back or refuses |
| 13 | Kill switches, global and per task, EN/AR graceful message | `ai_service.py`, `PlatformSettings` field | additive | switch off returns friendly message |
| 14 | Redis invalidation so web and rq workers pick up rotation | resolver | none | two-client test |
| 15 | Frontend `/admin/ai-control` tabs | `frontend/` | none | component tests |
| 16 | Rotation reminders at due minus 14 days | notifications | none | date test |

## 4. What will not change

- `FALLBACK_CHAINS`, `TASK_BUDGETS` and hardcoded ids stay as code fallback.
- The explicit env key path keeps working exactly as before.
- Payment gateway keys and `GmailAccount` stay out of the vault (pack 3.8).
- No deletes. `PlatformSettings.ai_*` fields stay.
- No flag or payment turns on. AI content stays draft.
- Files added by PR 96 and PR 98 are only imported, not edited.

## 5. Owner inputs needed

1. Where the master key lives in production: server env file or a secret store. Name: `AI_CREDENTIALS_MASTER_KEY` (value never shared in chat).
2. IAM role on the live server with Bedrock invoke and list-models rights, in the Bedrock region. If it is missing, keep env keys.
3. Confirm that step-up uses the passkey or TOTP route chosen in P06 (see ADR 3), not Cognito.
4. Which email service sends the alert to Super Admins (Gmail account or SES).
5. Spend cap in USD per day and per month for the first budget defaults.
6. Whether non-AWS providers (OpenAI, Anthropic, Azure) are needed at launch. The plan builds AWS Bedrock first.
