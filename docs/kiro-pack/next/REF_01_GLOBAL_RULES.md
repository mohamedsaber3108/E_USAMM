# 01 — GLOBAL RULES (send with EVERY phase)

You are working on **E-USAM (USAM Education)** at `M:\E-USAM`. Read this file fully before touching code. These rules override anything in a phase file that seems to conflict.

**Naming:** the platform brand is **USAM** (pronounced "Yozem"). Always write `USAM` in code, UI strings, emails, certificates and docs (Arabic UI may show «يوزم» only if the brand team approves; default is the Latin `USAM`). `E-USAM` is the repository name only.

## 1. Verified facts about the codebase (do not re-discover, do not contradict)

- Backend: Django 5.2 + DRF, Python 3.12, apps under `backend/api/<app>`; shared logic under `backend/services/`; background jobs via **django-rq + Redis** and **django-crontab** (`backend/tasks/`). There is NO Celery and NO Temporal — do not add them.
- Frontend: React + Vite + TypeScript (`frontend/`), Tailwind with CSS-variable tokens (`--primary`, `--deep-teal`, `--accent-teal`…), Radix/shadcn UI, framer-motion, TanStack Query, XState, Zustand, i18next (`frontend/src/i18n/{en,ar}.json`, RTL global).
- Already installed and to be REUSED: `@monaco-editor/react`, `@xyflow/react` (React Flow), `recharts`, `xstate`, `@dnd-kit/*`, `react-markdown`, `driver.js`, `react-confetti`, `howler`.
- API prefix is `/api/v1/`. Production host, deploy runbook and discipline: see `PROJECT_STATUS.md` and `docs/USAM_PRODUCTION_DEPLOY_RUNBOOK.md`.
- Courses: `courses.Course`, `CourseModule`, `Lesson` (exists but cards are NOT linked to it), `Card` (types: knowledge/quiz/action/discussion/power; `details` JSON; bilingual `*_ar` fields with scaffolding validator), `CourseEnrollment`, `CardProgress`, `Certificate`, `CertificateTemplate`, `CourseRequest`.
- Knowledge: `knowledge.Concept`, `ConceptRelationship`, `CourseConceptMap`, `QualityStandard`, `PromptVersion`, `GenerationAudit` — exist and are underused.
- Simulations: `simulations.SimulationTemplate` (guided|dynamic), `SimulationPhase`, `SimulationSession` (JSON `environment_state`, `resources_state`, `npc_states`…), `SimulationResult`, `ProfessionProfile`, world/task models used by `views_dynamic.py`; AI in `services/simulation_ai_service.py`. **Known defect:** in dynamic mode the LLM returns `kpi_changes` that are applied directly to the world, and on AI failure a hard-coded score of 12 is used. There is no deterministic world model.
- Gamification: `Badge`, `UserBadge`, `XPTransaction`, `Challenge`, `GlobalChallenge`, `DailyStreak`, `WeeklyGoal`.
- Payments: `Order` (has `platform_code` default `"E"`, `reference`, `provider_reference`, `idempotency_key`, `amount_minor`, EGP base), `Transaction`, `WebhookEvent`, `LedgerEntry`, `Refund`, `ReconciliationRecord`, `Plan`, `Subscription`, `FinancePermission` (declared, NOT enforced), `ExchangeRate`, `PricingSettings`. Gateways in `payments/gateways.py`; only `manual` is live, real gateways raise `NotImplementedError` → HTTP 501 → honest pending UI. Promotions exist only as `bundles.BundlePromotion`.
- Admin today: Django admin (unfold/jazzmin) + React pages `/admin`, `/admin/courses`, `/admin/bundles`, `/admin/pricing`, `/admin/finance`, `/admin/users`, `/admin/certificates`, `/admin/challenges`, `/admin/knowledge`, `/admin/content-standards`, `/admin/learning-paths`, `/admin/roadmaps`, `/admin/notifications`, `/admin/system-health`, `/admin/audit-log`, `/admin/leaderboard-analytics`, `/admin/simulations/generate`. `core.AdminAuditLog`, `core.PlatformSettings`, `core.AIPromptTemplate`, `core.AIUsageLog`, `core.GmailAccount` exist. `services/admin_ai_service.py` has intent parsing + plan storage.
- AI: AWS Bedrock with task-based model routing in `services/ai_service.py`. Email: Gmail OAuth (`core.GmailAccount`) + SES backend. Do not reintroduce Brevo.
- Legal/privacy app exists (`legal`); policies are drafts; do not publish legal text.

## 2. Non-negotiable engineering rules

1. **Extend, never rebuild.** Additive migrations, nullable new FKs, adapters, feature flags. No deletion of existing models/endpoints/routes. If something must be replaced, keep the old path working behind a flag until a later explicit removal phase.
2. **No conflicts with existing behavior.** Before editing a file, read it and list its current callers (`grep`). Existing courses, enrollments, certificates, orders and simulations must keep working after every phase. Write a regression test for each touched flow.
3. **Backend is the source of truth.** Every UI control must be wired to a real endpoint and real data. No mock numbers, no fake success, no "coming soon" in public UI.
4. **AI proposes, rules decide.** LLMs may generate content, narrate, role-play, classify and grade against a rubric. LLMs may NOT directly mutate scores, money, permissions, KPIs or progress. Every LLM output that affects state passes through a schema validator and a deterministic rule.
5. **Bilingual + RTL in the same commit.** Every new string goes to both `en.json` and `ar.json`. Arabic is Modern Standard Arabic; technical terms stay in English. Every new layout is checked in RTL.
6. **Security:** server-side permission checks on every admin endpoint, audit log entry for every admin write, no secrets in frontend/repo, no card data stored (hosted checkout/tokens only), rate limits on new public endpoints.
7. **Performance:** heavy work (generation, analytics aggregation, Monte-Carlo balancing, exports) runs in django-rq jobs with status endpoints. No N+1 (use `select_related`/`prefetch_related`), paginate every list.
8. **Licensing:** before adding any dependency, record name, version, license, why, and alternatives in `docs/decisions/DEPENDENCIES.md`. GPL/AGPL code must not be vendored into this repo. See `03_REPOS_CATALOG.md`.
9. **Context discipline:** do NOT read `CLINE_EXECUTION_PROMPT.md` or other giant legacy plan files. Read only files you need. Work one task at a time.
10. **Definition of done per task:** migrations generated and reviewed · `python manage.py check` clean · backend tests pass · `npx tsc --noEmit` clean · `npm run build` passes · new strings in en/ar · RTL checked · phase report updated.
11. **Git:** one branch per phase (`feat/pXX-<name>`), small commits, no direct push to `main`, no deploy without the runbook.
12. **When blocked** (missing credential, ambiguous business rule, legal question): stop that sub-task, write it in the phase report under `OWNER DECISIONS NEEDED`, continue with the rest. Never invent credentials, endpoints, prices or legal text.

## 3. Output format for every phase

- `docs/phase-reports/PHASE_XX_REPORT.md` with: Done · Not done (why) · Files changed · Migrations · Endpoints added · Tests added · How to verify manually · Rollback steps · Owner decisions needed.
- `docs/decisions/ADR-XXX-<title>.md` for every PART B decision (context, options, decision, consequences).
