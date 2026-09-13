# 06 — Conflicts, Bugs & Regressions (concrete, fixable)

Each item has a file/line reference and a proposed fix.

---

## 🔴 P0 — Correctness / governance

### 1. Publish quality gate does NOT block publishing
- **Where:** `backend/api/courses/views_ai_generator.py` (publish branch, ~lines 110-133).
- **Problem:** When `publish=True`, the code runs `qa.validate_for_publishing(course)` but then sets `course.status='published'` and saves **regardless** of `qa_result["valid"]` — it only logs a warning. Courses with blocking issues (too few cards, low quality, blocked sources, Arabic scaffolding) go live anyway.
- **Fix:** If `not qa_result["valid"]`, return `400` with the blocking issues and leave `status='draft'`. Add an explicit `force=true` admin override flag if you want a manual bypass.

### 2. Real AWS key in git history
- **Where:** commit `155cd78` (`backend/.env.backup`), key `AKIAYKFQRAGEN2ZKTGPY`.
- **Problem:** `.env` files were sanitized on disk this session, but the key persists in history.
- **Fix:** Rotate the IAM key now; then `git filter-repo --path backend/.env.backup --invert-paths` (and any other env paths) to scrub history; force-push after coordinating with the team.

### 3. No payment checkout
- **Where:** `backend/api/courses/views.py:213` (returns HTTP 402 only); `views_pricing.py` is display/admin-CRUD only.
- **Problem:** Paid courses cannot be purchased — monetization is non-functional.
- **Fix:** Pick provider (Stripe / Paymob / Fawry), add Order + Transaction models, checkout-session endpoint, webhook handler, grant entitlement on success.

---

## 🟠 P1 — Regressions / important

### 4. Card-floor inconsistency (30 vs 35)
- **Where:** `enhanced_course_generator.py:48` (35), `views_ai_generator.py:~46,58` (validates ≥30, defaults 30), legacy `services/course_generator.py:20,191` (30).
- **Problem:** API contract says 30, generator enforces 35, legacy says 30. Confusing and contradicts the "minimum 35" directive.
- **Fix:** Standardize on 35 everywhere; update the endpoint validation + default to 35; delete the legacy generator.

### 5. Hardcoded Bedrock model catalog (violates directive)
- **Where:** `services/ai_service.py:90-185` (`FRONTIER_MODELS`, `STANDARD_MODELS`, `CHEAP_MODELS`, `EMBEDDING_MODELS`, `SHADOW_CANDIDATES`).
- **Problem:** Model IDs are static literals; no dynamic account discovery. `AGENTS.md` forbids this.
- **Fix:** Discover available models via `bedrock:ListFoundationModels` at startup (cache it), validate the hardcoded chains against the discovered set, and fall back gracefully. `check_bedrock_models.py` already does discovery — wire its logic into the router.

### 6. Two course generators coexist (parallel path, NOT dead)
- **Where:** `services/course_generator.py` (legacy, min-30, uses `anthropic` SDK directly) vs `services/enhanced_course_generator.py` (min-35, uses central AIService + model router + quality pipeline).
- **CORRECTION (verified):** the legacy generator is **still actively imported** by `api/courses/views_admin.py`, `management/commands/generate_course.py`, and `management/commands/generate_bundle.py` via `create_course_from_topic`/`create_bundle_from_topic`. It is a real parallel path, not dead code.
- **Problem:** The legacy path bypasses the model router, the knowledge/citation hooks, and the quality gate — and calls Anthropic directly (needs `ANTHROPIC_API_KEY`, which is a placeholder in `.env`), so it likely fails at runtime anyway.
- **Fix (needs sign-off — behavior change):** rewrite those 3 consumers to call `get_enhanced_generator().generate_course(...)`, then delete `services/course_generator.py`. Deferred until you approve, since it changes admin course-gen behavior.

---

## 🟡 P2 — Config / hygiene

### 7. `api/courses/views_admin.py.disabled` leftover
- Delete or restore intentionally — a `.disabled` file in the tree is a smell.

### 8. Notification periodic scheduler not in repo
- RQ tasks (`tasks/notification_tasks.py`) enqueue digest/streak emails, but no cron/`rqscheduler` registration found. **Verify a scheduler runs in prod**, else these never fire.

### 9. Frontend render-time navigation
- **Where:** `frontend/src/pages/Profile.tsx:200-203` — `navigate('/login'); return null;` in render body (React anti-pattern).
- **Fix:** Use `<Navigate replace/>` or a `useEffect`.

### 10. Simulation AI docstring drift
- Docstrings in `simulation_ai_service.py` reference "Mistral Large 3 / DeepSeek v3.2" but routing uses Nova/Llama. Cosmetic — update docstrings.

### 11. Production `console.*` statements
- `main.tsx`, `App.tsx`, `NotFound.tsx`, `TourTestButton.tsx` (`🔴 TEST BUTTON`), ~15 more. Strip for prod build (or gate behind `import.meta.env.DEV`).

---

## Verified NON-issues (checked, fine)
- `manage.py check` passes; `makemigrations --check` shows no drift; `migrate` applies clean.
- All 16 apps present in `INSTALLED_APPS` and wired in `config/urls.py` (sandbox added this session).
- The sandbox circular-import crash was **fixed this session** (views moved from `__init__.py` to `views.py`).
- Engines register at startup correctly (`api/core/apps.py::ready`).
