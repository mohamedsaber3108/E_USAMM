# 03 — Backend Audit (code-verified)

Classification: **REAL** = working code wired into a live URL/pipeline · **PARTIAL** = exists but incomplete/unwired · **MISSING** = claimed in docs, not in code.

All 16 API apps are wired in `backend/config/urls.py` and present in `INSTALLED_APPS` (`config/settings/base.py`). Engines activate at startup via `api/core/apps.py::ready()` → `initialize_engines()`.

---

## Feature classification table

| # | Feature | Status | Evidence |
|---|---------|--------|----------|
| 1 | AI course generation (min-35, knowledge-cited) | **REAL** | `courses/views_ai_generator.py`, `services/enhanced_course_generator.py:48,91,579` |
| 2 | Simulations — static + dynamic AI | **REAL** | `simulations/views.py:226-401`, `services/simulation_ai_service.py` |
| 3 | AI Coach & Masar (real Bedrock) | **REAL** | `ai_coach/views.py:141-186`, `services/ai_service.py` |
| 4 | Knowledge / concept graph (evidence source) | **REAL** | `enhanced_course_generator.py:965-1000`, `services/knowledge_service.py`, `source_authority_service.py` |
| 5 | Gamification (XP/badges/streaks/challenges) | **REAL** | `core/engines/gamification.py`, `services/gamification_service.py` |
| 6 | Careers / roadmaps / milestones | **REAL** | `api/careers/*`, `services/roadmap_service.py`, `engines/career.py` |
| 7 | Certificates (PDF + QR + verify) | **REAL** | `services/certificate_service.py`, `courses/urls.py` verify route |
| 8 | **Payments / checkout** | **MISSING** | No stripe/paymob; `courses/views.py:213` only returns HTTP 402 |
| 9 | Notifications + SES email + RQ tasks | **REAL** | `services/ses_email_backend.py`, `notification_service.py`, `tasks/notification_tasks.py` |
| 10 | Admin Control Center (AI chat, ops) | **REAL** | `api/admin_ai/{views,views_ops}.py`, `services/admin_ai_service.py` |
| 11 | Model router / Bedrock | **REAL** router, **hardcoded** catalog | `services/ai_service.py:90-185` |
| 12 | Tests | **REAL** (services-heavy) | `backend/services/tests/test_phase_*.py` |
| 13 | Unified Arabic Engine | **REAL** (this session) | `core/engines/arabic_engine.py` |

---

## Detailed notes

### 1. Course generation — REAL, with a governance bug
- Live endpoint: `POST /api/v1/courses/generate-ai/` + `/generate-ai/bulk/` (admin-only). Calls `enhanced_course_generator.generate_course()` → `create_course_in_database()`.
- **Minimum 35 cards is REAL** and enforced as a floor (`MINIMUM_CARDS = 35`), with shortfalls **flagged for expansion, never padded** (the `_pad_cards` anti-pattern was removed). This matches the "minimum, not a fixed target" directive.
- **BUG:** When `publish=True`, the view calls the quality gate but then sets `status='published'` and saves **regardless of the result**, only logging a warning. See `06_CONFLICTS_AND_BUGS.md #1`.
- **Inconsistency:** the endpoint validates `cards >= 30` and defaults to 30, while the generator floor is 35. See `06 #4`.

### 2. Simulations — REAL (both modes)
- `SimulationSessionViewSet.start/.decide` handle static (`phase.static_narrative`) and dynamic (AI via `simulation_ai_service`). AI failure falls back to static narrative / neutral score. No stub methods found.
- Doc drift: docstrings mention "Mistral Large 3 / DeepSeek v3.2" but routing uses the Nova/Llama chains. Cosmetic.

### 3. AI Coach — REAL
- `_get_ai_response` calls `ai_service.coach_respond_with_course_detection()` with Redis-cached catalog/enrollment/progress context and injects Arabic dialect policy. Tutor sessions, insights, assessment analysis, path recommendation, submission evaluation all wired at `/api/v1/ai-coach/`.

### 8. Payments — MISSING (this is the big one for revenue)
- Pricing is **display + admin CRUD only**: `views_pricing.py` (read-only public + admin `update_pricing` + bulk update). No payment SDK, no order/transaction model, no webhook, no checkout flow.
- Paid enrollment attempt → `HTTP 402 PAYMENT_REQUIRED` and stops. Users cannot actually buy anything.
- **Decision needed:** which provider (Stripe global / Paymob or Fawry for Egypt/MENA / both), then build: order model, checkout session endpoint, webhook handler, entitlement on payment success.

### 11. Model router — REAL but hardcoded (regression)
- Genuine `ModelRouter` with per-`TaskType` fallback chains, budgets, shadow-model mechanism. `BedrockClient` uses boto3 `converse`.
- **Regression:** model catalog is static dicts (`FRONTIER_MODELS`, `STANDARD_MODELS`, `CHEAP_MODELS`, `EMBEDDING_MODELS`, `SHADOW_CANDIDATES`) with literal IDs. No dynamic account discovery. `AGENTS.md` explicitly forbids this. A `check_bedrock_models.py` script exists but the runtime doesn't consult the account.

### 12. Tests — REAL but skewed
- Substantive tests in `services/tests/`: methodology rules (~20), model router (fallback/shadow/budget/hardcode-guard), EN/AR parity. Thin on endpoint/permission integration tests. The hardcode-guard test only covers the *generator*, not the router catalog — which is why the Bedrock regression passes tests.

### 13. Notifications periodic trigger — verify operationally
- Digest/streak emails enqueue via RQ, but no in-repo cron/scheduler registration was found — likely relies on an external `rqscheduler`. **Confirm a scheduler runs in prod**, or these emails never fire. (Also: `docker-compose.yml` was given an `rqworker` service this session, but confirm a scheduler too.)
