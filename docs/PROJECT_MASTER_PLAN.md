# E-USAM Master Plan & Current State
**Generated:** 2026-08-28 by deep multi-agent codebase audit
**Status of this document:** LIVING DOCUMENT — update it as items are fixed. Do not create a new "FINAL_STATUS_*.md" file; edit this one.
**Verification standard applied:** Every finding below was confirmed by reading actual code/migrations/tests, not by trusting commit messages or prior "ALL SYSTEMS OPERATIONAL" self-reports. This repo has a documented history of overclaiming completion (see §7).

---

## 0. How to use this document
This is the authoritative "what's real vs what's claimed" reference for E-USAM. Sections are ordered by urgency:
- §1 Critical blockers (fix before anything else — deploy/security risk)
- §2 High-priority bugs (real user-facing breakage, silent failures)
- §3 Verified state of the 8 most recent commits (trust calibration)
- §4 Backend app-by-app completeness vs the platform vision
- §5 Frontend completeness vs the platform vision
- §6 Medium/low priority cleanup
- §7 Process note: how self-reported "done" docs should be handled going forward
- §8 Prioritized backlog or "what to do next", grouped into parallelizable workstreams

---

## 1. CRITICAL — fix before any production deploy

| # | Issue | Evidence |
|---|---|---|
| 1.1 | `backend/config/settings/__init__.py` imports `.prod` when `DJANGO_ENV=production`, but the real file is `production.py`. This import path is dead/broken. Real deploys bypass it by setting `DJANGO_SETTINGS_MODULE=config.settings.production` explicitly in the systemd unit — but **CI does not**, so CI only ever tests dev settings, never the real production config. | `config/settings/__init__.py`; `.github/workflows/ci.yml` sets `DJANGO_SETTINGS_MODULE: config.settings` (bare) |
| 1.2 | ~~`entrypoint.sh` unconditionally creates a superuser with hardcoded password~~ | ✅ **FIXED** (2026-08-29, commit 9afb97b) — gated behind `SEED_ON_START=true`, password from `DJANGO_SUPERUSER_PASSWORD` env var. Verified: script skips seeding by default. |
| 1.3 | ~~Model drift: `api.onboarding` needs an `AlterField` migration for `tags`~~ | ✅ **FIXED** (2026-08-29) — state-only migration `0004_fix_tags_state_only.py` created using `SeparateDatabaseAndState`. Verified: `makemigrations --check --dry-run` now returns clean. |
| 1.4 | ~~nginx edge has zero security headers~~ | ✅ **FIXED** (2026-08-29, commit 9afb97b + CSP update) — HSTS, X-Content-Type-Options, X-Frame-Options, X-XSS-Protection, Referrer-Policy, Permissions-Policy, Content-Security-Policy all added to nginx. |
| 1.5 | ~~`production.py` has silent weak/ephemeral fallbacks~~ | ✅ **FIXED** (2026-08-29, commit 9afb97b + ImproperlyConfigured update) — both `SECRET_KEY` and `POSTGRES_PASSWORD` now `raise ImproperlyConfigured(...)` if missing. |
| 1.6 | `backend/api/sandbox/__init__.py` runs arbitrary user-submitted code via raw `subprocess.run()` directly on the host — **no containerization, no seccomp, no memory/resource limits** beyond a 10s timeout. Real security risk once multi-tenant traffic hits this endpoint, and it has no per-user rate limit either. | `api/sandbox/__init__.py:38-124` |
| 1.7 | `api/onboarding/views.py` — `OnboardingStepViewSet`, `TourAnalyticsViewSet`, `TourConfigViewSet` declare **zero permission checks**. Under the global DRF default (`IsAuthenticatedOrReadOnly`), any logged-in user can POST/PATCH/DELETE the site-wide tour config and step definitions. | `api/onboarding/views.py:22,98,197` |

**Recommendation:** none of these require architectural rework — all are targeted config/permission fixes. Do these first, in parallel, before touching feature work.

---

## 2. HIGH — real bugs causing silent breakage today

### 2.1 The Career Engine is entirely dead code
`core/engines/career.py` references `UserSkillProfile` and `JobPosting` models that **do not exist anywhere in `careers/models.py`**. Every one of its 3 event subscribers (`course.completed`, `certificate.generated`, `badge.earned`) raises an error on every invocation, caught and logged. This is a second broken engine (beyond the previously-found and now-fixed gamification/notifications engines).
- **Fix:** either create the missing models, or remove/stub the dead subscriptions until they're built for real.

### ~~2.2 Email notifications are broken platform-wide~~ ✅ FIXED (2026-08-29)
~~`core/engines/notifications.py::_send_email()` calls `send_email_in_background.delay(to_email=..., subject=..., body=...)` but the real task signature is `send_email_in_background(subject, html_body, recipient_list, from_email=None, plain_body=None)`.~~
- **Fixed:** kwargs now match task signature (`subject=subject, html_body=message, recipient_list=[user.email]`). Unit test added and passing (`NotificationEngineEmailTest.test_send_email_kwargs_match_task_signature`).

### 2.3 Recurring "swallow the error, don't even log it" pattern around XP/events
Beyond the already-fixed EventBus/gamification bug, the same silent-failure pattern recurs with **no logging at all** (not even `logger.error`) in:
- `api/simulations/views.py:401-405,544-547` — XP award + `simulation.completed` emission
- `api/simulations/views_dynamic.py:838` — dynamic-simulation XP award
- `api/ai_coach/views.py:88-91,130-134` — coach session/feedback events
- `api/careers/views.py:126-130` — career milestone event
- `api/bundles/models.py:297-300` — bundle-completed event
- Shared `_emit_event()` helpers in `courses/signals.py`, `users/signals.py`, `translation/signals.py` — swallow ALL EventBus errors with bare `pass`

This exact pattern is what let the original EventBus cascade break silently for weeks before a manual audit caught it. **Every one of these needs at minimum `logger.exception(...)`.**

### 2.4 Translation engine is real but structurally can't be the platform's translation path
`translation/engine.py` is a genuine, well-built Bedrock-backed translator — but:
- It only auto-triggers on `Course` `post_save` when `status == "published"`, so bulk-seeded/already-published/backfilled content never passes through it.
- It enqueues to `django_rq` with no confirmed running worker.
- The generic `content.py` engine's `translate()` stage calls a function, `translate_content`, that **doesn't exist** in `translation/engine.py` — dead code.

This is the direct architectural reason the team fell back to a manual, ad-hoc Arabic translation pilot instead of using the engine that was actually built for this. **This should be fixed before doing any more manual translation work** — otherwise every future course needs the same manual treatment forever.

### 2.5 `AIInsight` (ai_coach) has a read API but no write path
`AIInsightViewSet` is fully built and readable, but nothing anywhere in the codebase ever calls `AIInsight.objects.create(...)`. `/insights/` and `/insights/recommendations/` are permanently empty, dead endpoints.

### 2.6 Two disconnected bundle systems (carried from prior audit, still unresolved)
`bundles.Bundle`/`UserBundle` (curated/paid) vs `courses.CourseBundle` (AI-personalized, used by `ai_coach`) — no shared code path, no FK between them. Neither has a certificate hook on completion.

### 2.7 Two disconnected simulation flows in state management
`SimulationPlayer.tsx` uses a real XState machine (`machines/simulationMachine.ts`); `DynamicSimulationPlayer.tsx` — the strategically newer AI-generated simulation flow — does not use it at all. Inconsistent state architecture for the same feature domain.

---

## 3. Verification of the 8 most recent commits (trust calibration — read this before trusting future "fixed" claims)

| Commit | Claim | Verified status |
|---|---|---|
| `0070d28` new pages/global search/admin APIs/nav | ✅ **Fully working.** All routes resolve live, `manage.py check` clean. |
| `1ce92a0` search field-name fixes | ✅ **Fully working.** |
| `0a7b431` CareerGoal field-name fix | ✅ **Fully working.** |
| `dc79edc` EventBus cascade repair + XP idempotency | ✅ **Fully working** — all 4 sub-claims independently confirmed against current code + a real DB-enforced `UniqueConstraint` on `XPTransaction`. Genuinely fixes the #1 issue from the prior audit. |
| `aec4b37` LearningPath persistence + simulation objectives | ⚠️ **Mostly working** — the production code is genuinely fixed (real DB write, real migration, verified in sync). BUT: the two new regression tests import `CareerGoal` from the wrong module (`api.onboarding.models` instead of `api.careers.models`) and **cannot even be collected/run** — zero real test coverage despite the commit claiming "regression tests added." |
| `409da54` Arabic pilot (c26/c27) + tests + CI | ✅ **Fully working.** Real CI (Postgres+Redis services, actual migrate/test), real Vitest frontend tests, genuinely fluent Arabic content, and — critically — real ingestion code (`_apply_arabic`) that IS invoked when seeding these two courses. |
| `6c1f27a` "clean Arabic translations for all 44 courses" | ⚠️ **Partially fixed (2026-08-29, commit 994a088).** Content quality gap (19/44 files with scaffolding residue) is still open. BUT the ingestion gap is now **resolved**: all 44 seed commands have `_apply_arabic()` wired, and a unified `apply_all_arabic` management command exists for retroactive bulk application. Running the seed pipeline now loads Arabic content for all 44 courses. |

**Takeaway:** recent fixes to the event/gamification/path-persistence core were done properly and verified real. The Arabic translation effort is the one area where claimed completion is significantly ahead of actual delivered state — treat "Arabic translation: done" as false until both the content AND the ingestion wiring are independently re-verified.

---

## 4. Backend app-by-app state vs. the 10-year vision

| App | Verdict | Key gap |
|---|---|---|
| **courses** | Strong — Module→Lesson→Card structure, assessments trace to source cards, certificates verified/revocable | No first-class Concept/Example/Project/Recap models, only implicit via card types |
| **bundles** | Real cross-content model (courses+sims+journeys), emits completion event | Duplicated by `courses.CourseBundle` — two disconnected systems (§2.6) |
| **simulations** | Rich model, now has `learning_objectives`/`target_skills` fields (aec4b37) | Self-audited quality still ~68/100 avg per `docs/SIMULATION_QUALITY_AUDIT.md`; only 8 sims backfilled with objectives so far |
| **careers** | Mature models/API for goals/roadmaps/milestones | Its engine wrapper (`core/engines/career.py`) is 100% dead code (§2.1) |
| **onboarding** | Real quiz→path generation, `LearningPath` now actually persists (aec4b37) | Admin viewsets have zero permission checks (§1.7); auto-trigger gap vs translation |
| **users** | Solid auth/profile/dashboard, rate-limited login, real signals | **No RBAC** — only `is_staff`/`is_superuser`; a permissions engine exists (`core/engines/permissions.py`) but invents a `role` attribute that's never actually set on `User` — it's dead code |
| **ai_coach** | Genuine analytics + 6-type smart-nudge engine, shares the real AI router | `AIInsight` write path missing (§2.5); one dead handler referencing nonexistent `CoachingSession` model |
| **ai_workspace** | Fully working learner AI tutor — chat/evaluate/hint/history, real AI-graded scoring | No rate-limiting on chat/evaluate endpoints; delete-history has no confirmation |
| **marketing** | Real but narrow — brand assets/landing content/testimonials/widget copy only | Not campaign/growth marketing as the vision implies; that's fine as a naming note, not a bug |
| **translation** | Real Bedrock engine exists | Structurally can't be the platform's translation path yet (§2.4) — this is why Arabic kept needing manual passes |
| **sandbox** | Functional code execution | Unsandboxed host subprocess — security risk (§1.6), not the "Monaco sandbox" implied by README |
| **knowledge** | Real schema (sources/citations/audits/standards) | Citations are course-level not claim-level; QA scorer still ignores per-domain `QualityStandard` in some paths — re-verify against latest code |
| **core/engines** | 10 engines wired at startup. Working: event_bus, certificates, analytics, onboarding, gamification (post-fix). Unused-but-harmless: localization, permissions. **Broken: career, notifications-email, ai_coach-remedial, content.translate** | See §2.1–2.4 |

---

## 5. Frontend state vs. the vision

**Well-wired (real react-query + shadcn/ui):** CourseDetail, Dashboard, AdminDashboard, AdminCourses, AdminUsers, AdminChallenges, AdminKnowledge, Challenges, KnowledgeLibrary, LearningAnalytics, LearningPaths, Profile, Notifications, Certificates, CourseAssessment, AICoach, Login, Register, MyCareerPath, Leaderboard, Badges.

**Needs direct verification (zero react-query AND zero shadcn/ui hits detected):** `CareerPaths.tsx`, `Categories.tsx`, `Simulations.tsx`, `SimulationPlayer.tsx`, `DynamicSimulationPlayer.tsx`, `AdminSimulationGenerator.tsx`. The last one is the highest concern — it's the admin's entry point for triggering AI-generated simulations (an inherently async job) and shows no detected loading-state pattern at all. **Verify this file directly before relying on it.**

**Admin control-surface gap — partially closed, not resolved.** The recent "complete platform gaps" commit added real CRUD admin pages for **courses and users only**. Bundles, learning paths, roadmaps, exams, certificates, notifications, and platform config still have **zero admin UI**. `AdminDashboard.tsx` remains read-only analytics with quick-action links, not a control surface.

**Design system inconsistency:** shadcn/ui (`components/ui/`) adoption is uneven — strong on newer pages, weak-to-absent on `Dashboard`, `Categories`, `CareerPaths`, the whole `Simulations` family, meaning those likely hand-roll markup outside the shared design system.

**Other findings:**
- RTL support is real (DOM-level `dir` attribute toggle, not just translated strings) — genuinely done right.
- No `aria-label` coverage found on CourseDetail/CoursePlayer/Dashboard — real, unaddressed accessibility gap on the busiest pages.
- Five overlapping `Masar*` companion components — consolidation candidate.
- `Pricing.old.tsx` is dead, unrouted — delete.
- One raw-fetch component (`HintButton.tsx`) bypasses the otherwise-consistent API client.

---

## 6. Medium/low priority cleanup
- `backend/requirements.txt` is a stale 1-line stub (`openpyxl==3.1.5` only) beside the real `pyproject.toml` — delete or regenerate, it's misleading.
- `sib-api-v3-sdk` (deprecated Brevo SDK) still directly used in `backend/scripts/translate_*.py` alongside the newer `django-anymail[brevo]` — consolidate.
- `backend/.env.backup` stray file with 6 secret-labeled lines sitting on disk (gitignored, but delete anyway).
- Delete confirmed-dead files: `backend/api/courses/views_admin.py.disabled`, `frontend/src/pages/Pricing.old.tsx`.
- `courses` app migration numbering has an unexplained gap (`0011`→`0101`) — likely a squash artifact, undocumented; not broken, just confusing for new contributors.
- `migration_backups/20260722_031520/` (56 files) is a dated snapshot committed inside the repo tree — should live outside version control once confirmed stable.
- `docs/` still has 115+ flat historical markdown files with no canonical living architecture doc other than this one — consider archiving per the plan in a prior audit (move to `docs/archive/`, don't delete).
- Three untracked root-level files (`PLATFORM_RECOVERY_REPORT.md`, `DEPLOYMENT_SUMMARY_2026-08-11.md`, `FINAL_FIX_SUMMARY_2026-08-11.md`) contain unverified "ALL SYSTEMS OPERATIONAL" self-reports — see §7 for handling.

---

## 7. Process note: how to handle "done" reports going forward
This audit independently found that the most recent commit in the repo's history overclaimed completion (§3, `6c1f27a`) — the exact same pattern as three untracked self-reports already sitting in the repo root from a prior session. **Going forward:**
- A task is only "done" when there's a passing automated test or an independently-reproduced manual verification step attached to the claim — not when a summary doc says "ALL SYSTEMS OPERATIONAL."
- Self-reported session summaries should either be discarded or filed into `docs/archive/session-logs/` with a disclaimer banner ("SELF-REPORTED, NOT INDEPENDENTLY VERIFIED"), never left untracked at repo root implying authority.
- Any future "fix" to a previously-broken engine (gamification, notifications, career, translation) should include a real regression test that fails before the fix and passes after — as `dc79edc` correctly did, and as `aec4b37`'s broken test import shows even good intentions can slip through without careful review.

---

## 7b. Live production site findings (edu.usamif.com, verified 2026-08-28 via direct browser session, logged in as a real test user)

These are bugs confirmed on the LIVE site right now, not just in code:

1. **`bundles.difficulty.mixed` renders as a raw untranslated i18n key** on the public Bundles page (`/bundles`) instead of real text like "Mixed" — visible to every visitor, logged in or not. Missing i18n key for `bundles.difficulty.mixed` (and likely other `bundles.difficulty.*` keys).
2. **RTL is inconsistent across pages.** On `/dashboard` and `/bundles`, switching to Arabic correctly sets `document.documentElement.dir = "rtl"` and the whole layout mirrors properly. On `/courses/<slug>` (course detail), Arabic content renders (real, fluent, confirms the c26 pilot content IS live in production) but `dir` stays `"ltr"` — Arabic text renders in a left-to-right layout on this specific page, which will look visually broken (misaligned text, wrong reading order for RTL script).
3. **Partial nav translation gaps in Arabic mode**: sidebar/footer show "Challenges", "Knowledge Library", "Learning Paths" in English while every other nav item translates — these 3 specific i18n keys are missing Arabic entries even though the rest of nav is fully localized.
4. **Course detail page leaks untranslated difficulty badges** even in English mode: raw lowercase tokens like `"intermediate"` appear as literal text in one spot on `/courses/rest-api-design-best-practices` (likely a difficulty badge not passed through the display-label mapping used elsewhere on the same page, since "INTERMEDIATE" appears correctly formatted in another badge on the same page).
5. **No visible validation feedback on empty-submit of the login form.** Submitting the login form via a raw JS click with genuinely empty fields produced no visible error message anywhere on the page (checked `[role="alert"]`, `.text-red-500`, `.text-destructive`, `.error` — zero matches). Real users mistakenly submitting blank fields get no feedback. (Note: the login flow itself DOES work correctly with real credentials — confirmed a full login → dashboard render, and the underlying `/api/v1/auth/login/` endpoint returns a normal 200 with a valid JWT for valid credentials.)
6. **Global search (`/api/v1/search/?q=...`) works correctly** in production — real course cross-content results with bilingual title fields. Confirmed working, no action needed.
7. **`/challenges`, `/notifications`, `/simulations`, `/learning-paths` all render correctly** in both languages with real (if currently empty/zero-state) data — confirmed working, no action needed.
8. Genuinely **could not be checked live from outside** (need actual admin credentials, not a learner test account, to verify): `AdminDashboard`, `AdminCourses`, `AdminUsers`, `AdminSimulationGenerator`, `/admin/*` React admin routes. `/admin` alone resolves to the **Django admin** login (`/admin/login/?next=/admin/`), which is expected/correct — the React admin dashboard likely lives at a different path (needs an admin account to locate and test; flag this as a task for whoever has admin creds).

**Priority verdict on these:** all are LOW-to-MEDIUM severity (no data loss, no security risk, no broken core functionality) but all are visible, embarrassing-in-front-of-users polish bugs that are cheap to fix and should be batched into the frontend workstream below.

---

## 7c. Comprehensive live deep-audit round 2 (edu.usamif.com, verified 2026-08-28, full logged-in browser walkthrough — every major page + real course-content API scan across all 58 production courses)

This round used direct API calls against all 58 live courses PLUS a manual click-through of ~20 pages in both languages, including the actual card-learning loop, AI Coach chat, and a dynamic AI simulation session. Findings are grouped by severity.

### 🔴 CRITICAL

**C1. Every Bundle Detail page crashes with a React error (100% reproduction, 6/14 bundles tested, all crashed).**
Visiting `/bundles/<id>` for ANY bundle immediately renders "Something went wrong — Minified React error #310" (React hooks-order violation), caught only by the top-level error boundary. Root cause identified in `frontend/src/pages/BundleDetail.tsx`: an early conditional `return <Navigate .../>` at line 46-48 executes BEFORE `useQuery` (line 50) and `useMutation` (line 56) are called — a classic Rules-of-Hooks violation. On the render where `isAuthenticated` flips from false→true (a normal transition during auth-check), the hook count changes between renders and React throws. **The entire Bundles feature (14 bundles) is completely unusable in production right now** — reproduced in both English and Arabic, so it's unrelated to i18n. Fix: move the `useQuery`/`useMutation` calls above the early-return guard (call hooks unconditionally, gate only the JSX/logic after).

**C2. Two frontend API calls hit real backend 404s — Learning Paths and My Career Path are both completely broken.**
- Frontend `LearningPaths.tsx` calls `client.get('/onboarding/learning-paths/')` — this route **does not exist** in `backend/api/onboarding/urls.py` (real registered paths are `steps/`, `analytics/`, `config/`, `questions/`, `submit/`, `path/` — note singular `path/`, not `learning-paths/`). Confirmed live: `GET /api/v1/onboarding/learning-paths/` → `404 Not Found`. This is why `/learning-paths` always shows "0 مسارات متاحة" (0 paths available) — it's not an empty database, it's a dead endpoint silently swallowed into an empty-state UI.
- Frontend `careersApi.fetchMyPath()` calls `client.get('/careers/my-path/')` — the real registered router path in `backend/api/careers/urls.py` is `my-goals/` (plural, DRF-router-generated), not `my-path/` (singular). Confirmed live: 404. This is why `/my-path` silently renders the logged-out marketing homepage instead of the actual career path page — the failed request throws before render and the page falls through to a default/redirect state.
- Both are genuine frontend↔backend contract mismatches, not deployment or data issues. Fix: correct the frontend URLs to match the real backend routes (`/onboarding/path/` and `/careers/my-goals/` respectively), or add matching backend aliases if the frontend paths are the intended long-term contract.

**C3. One course has severely corrupted Arabic content visible to real enrolled users right now.**
Course `find-your-why-skills-niche-value-proposition` (2 real users currently enrolled) has its **course title itself** broken in Arabic mode: the rendered `<h1>` reads literally "عنوان الدورة التدريبية النص المراد ترجمته: ابحث عن سببك..." — i.e. the raw LLM translation instruction ("Course title. Text to translate:") followed by the real title, never cleaned up. The course description and at least one full knowledge card (`card 4`, id `k4`) have the same defect — full requirement/instruction blocks in Arabic ("Requirements: - use formal Arabic - keep technical terms unchanged... Context: card content in:...") leaked as the actual card title and content. This is a genuine, severe, currently-live content bug, distinct from and worse than the general translation gaps below. A second course, `agile-scrum-for-teams`, has a similar leaked "Context: [course title]" fragment in its title field (lower severity — title otherwise reads correctly). Fix: identify and re-run the Arabic generation/cleanup pass specifically for these 2 courses; add a pre-publish validation check that rejects any `_ar` field containing known scaffolding markers (`"السياق:"`, `"النص المراد ترجمته"`, `"المتطلبات:"`) before it can go live — this should never reach production regardless of translation-pipeline changes.

### 🟠 HIGH

**H1. 100% of the course catalog (58/58 courses, full scan not a sample) has completely untranslated "What You'll Learn" outcomes.**
Every single course's `learning_outcomes` array returns 100% English bullet points even when the API is called with `Accept-Language: ar` and every other field on the same course (title, description) is correctly translated. This is systemic, not a per-course content gap — it strongly suggests the translation/generation pipeline has never covered this field at all, platform-wide, across every course ever created. This is visible on every single Course Detail page's "What you'll learn" section in Arabic mode. Fix: this is a pipeline gap, not 58 individual content fixes — find wherever `learning_outcomes` translation was supposed to happen (likely omitted entirely from the course-generation and/or translation-engine field list) and backfill all 58 courses at once via the fixed pipeline.

**H2. Systemic pattern: page-level headers, stat labels, and filter chips are commonly missing from Arabic translations, even while page content and navigation are correctly translated.** Confirmed independently on FIVE separate pages during this walkthrough:
- `/categories`: "BROWSE BY TOPIC", "Find Your Path" — untranslated (category list below IS translated correctly)
- `/leaderboard`: "🏆 Leaderboard", "Top learners by XP", "Today/This Week/This Month/All Time" — untranslated (domain filter chips below ARE translated)
- `/simulations`: "Digital Simulations", subtitle, "All Domains/Difficulties/Types/Modes", "Decision Scenario/Debug Challenge/Incident Response/Negotiation", "Guided/Dynamic" — untranslated (domain chips below ARE translated)
- `/badges`: "🏆 Achievements", subtitle, all 4 stat card labels, "Overall Progress", filter tabs "All/Achievements/Streaks/Milestones/Special" — untranslated (badge names below not yet checked but pattern is consistent)
- `/404` page and Register/Login flow headers: "404", "Page Not Found", "Go Home", "Browse Courses" — untranslated
This reads like these specific page-header components were built or last-touched after (or outside of) whatever translation pass covered the rest of the site. Fix: audit `frontend/src/i18n/ar.json` specifically for the keys used by these page headers/stat cards/filter-tab components — likely a batch of keys was never added rather than 5 unrelated bugs.

**H3. Confirmed dual-i18n-system architecture bug, reproduced live with hard evidence.**
The codebase has TWO independent language systems: `react-i18next` (the real, primary one — drives nav, most pages, `localStorage['i18nextLng']`) and a second, legacy `LanguageContext.tsx` (`localStorage['language']`, own `dir`-setting effect) that is used ONLY by `LanguageToggle.tsx`, which itself is imported ONLY inside `DynamicSimulationPlayer.tsx` and its 5 simulation sub-interface components (`AnalysisInterface`, `CommunicationInterface`, `DashboardInterface`, `PrioritizationInterface`, `WorkspaceInterface`). Live reproduction: loaded a dynamic simulation session (`/simulations/dynamic/163`) with `i18next lang = ar` already active site-wide — but on THIS page, `document.documentElement.dir` was `ltr` (wrong) and `LanguageContext`'s own storage was stuck on `en`, fully desynced from the rest of the site. The page's own toggle button happened to fix `dir` when clicked, but that's incidental — the two systems can independently drift on every load since nothing keeps them in sync. **This means the entire Dynamic Simulation Player experience (workspace tasks, communication center, analysis interface, prioritization tasks — 6 components) has unreliable/incorrect RTL layout depending on load order**, unrelated to and not fixed by any of the nav-level i18n fixes elsewhere. Fix: delete the second system — migrate `LanguageToggle.tsx` and its 6 consumer components onto `react-i18next`'s `useTranslation()`/`i18n.changeLanguage()`, remove `LanguageContext.tsx` entirely (confirmed zero other consumers).

### 🟡 MEDIUM

**M1. `bundles.difficulty.<level>` i18n key is missing/malformed for most of the catalog.** Confirmed live on `/bundles`: 9 of 14 bundles show the literal broken string `bundles.difficulty.mixed`, and several others show `bundles.difficulty.` with the level name silently dropped entirely (e.g. rendering just "بداية الأعمال" with a dangling empty key prefix visible in the raw DOM). Source: `BundleDetail.tsx` lines 157/277/373/473 all call `t(\`bundles.difficulty.${level}\`, level)` — the fallback (2nd arg) should show the raw level name if the key is missing, but is instead showing the untranslated key path itself, suggesting `bundles.difficulty.mixed` partially exists (enough to suppress the fallback) but resolves to empty/broken content rather than real text. Fix: add proper `bundles.difficulty.beginner/intermediate/advanced/mixed` entries to both `en.json` and `ar.json`.

**M2. "Product Management" domain chip appears duplicated with a broken icon on `/leaderboard` and `/simulations`.** One instance renders correctly with a 📦 emoji; a second, adjacent instance renders the literal text "box" where an icon should be — a lucide-react icon name (`Box`) leaking as raw text instead of resolving to the actual icon component, likely a `{IconComponent}` vs `{iconName}` mix-up in a domain-icon lookup map.

**M3. `profile.oauthComingSoon` and `profile.comingSoon` render as raw untranslated keys on `/profile`** in the "Connected Accounts" (Google OAuth) section — confirmed live, both in Arabic mode.

**M4. Django admin login page (`/admin`) has broken icon rendering** — `arrow_forward`, `arrow_back`, `computer` render as literal Material-Icons ligature text instead of icons, meaning the Material Icons font isn't loading correctly on this specific (Django-templated, not React) page.

### 🟢 LOW / confirmed-working (for completeness — not everything is broken)

- **Core card-learning loop works well and was verified end-to-end**: enrolled in a real course, revealed a card, viewed genuinely well-written knowledge content (clear explanation + working code example + "why it matters"), completed it, watched XP/progress update correctly (0/30→1/30→2/30, 0→20 pts). Verified in both English and Arabic — the Arabic version of the same card was fluent, correctly RTL-aligned, and correctly preserved code/brand names (`print()`, TensorFlow, PyTorch) untranslated per standard bidi convention. This is a strong, working feature.
- **AI Coach (Masar) genuinely works**: sent a real message, received a real Bedrock-generated, contextually relevant response recommending an actual multi-course learning path with correct course names and a simulation suggestion, in fluent Arabic. (Minor: a few English template section-headers like "Why This Path?" leak into the otherwise-Arabic response — likely a static wrapper around the AI output.)
- **Global search, Certificates (empty state), Notifications (empty state), Register, 404 routing, Dashboard, My Learning, Categories (after full load), Course Catalog** — all confirmed working correctly with real data and (mostly) correct translation.
- Dynamic AI simulation session creation itself works (real scenario generation, correct workspace task presented) — only its RTL/i18n layer is broken (see H3).

### Updated course-content Arabic scan methodology note
Earlier reports characterized Arabic course-content quality using file-based/preview-only sampling. This round queried the LIVE production API (not seed files) for all 58 published courses' full titles/descriptions AND a card-content sample per course. Result: title/description translation is genuinely solid platform-wide (0/58 titles or descriptions had scaffolding markers except the 2 flagged in C3/M-adjacent above) — meaningfully better than earlier file-based findings suggested, because apparently the DB was reseeded/cleaned since. The two real problems that survived are C3 (2 specific courses) and H1 (learning_outcomes field, 100% of catalog).

---

## 7d. Updated master backlog additions (Workstream H — this round's findings)

29. **[CRITICAL]** Fix `BundleDetail.tsx` Rules-of-Hooks violation — move `useQuery`/`useMutation` above the early auth-redirect `return`. This single fix unblocks all 14 bundles.
30. **[CRITICAL]** Fix frontend→backend URL mismatches: `LearningPaths.tsx` should call `/onboarding/path/` not `/onboarding/learning-paths/`; `careersApi.fetchMyPath()` should call `/careers/my-goals/` not `/careers/my-path/` (verify exact intended semantics with whoever owns this feature — router basenames vs custom actions may need reconciling either direction).
31. **[CRITICAL]** Manually fix (or regenerate via a corrected pipeline) the corrupted Arabic content in `find-your-why-skills-niche-value-proposition` (title, description, card k4) and `agile-scrum-for-teams` (title). Add a pre-publish validation guard rejecting any `_ar` field containing scaffolding markers.
32. **[HIGH]** Backfill Arabic translation for `learning_outcomes` across all 58 courses — find and fix the pipeline gap first, then backfill in one pass, not 58 manual edits.
33. **[HIGH]** Audit `frontend/src/i18n/ar.json` for missing page-header/stat-label/filter-tab keys — confirmed gaps on Categories, Leaderboard, Simulations, Badges, 404 pages; likely more.
34. **[HIGH]** Migrate `LanguageToggle.tsx` + its 6 consumers (`DynamicSimulationPlayer` and 5 simulation sub-interfaces) off `LanguageContext.tsx` onto `react-i18next`; then delete `LanguageContext.tsx` entirely.
35. **[MEDIUM]** Add missing `bundles.difficulty.*` i18n keys (beginner/intermediate/advanced/mixed) to both language files.
36. **[MEDIUM]** Fix the "Product Management" duplicate/broken-icon ("box" text leak) in the domain-icon lookup used on Leaderboard/Simulations filter chips.
37. **[MEDIUM]** Add missing `profile.oauthComingSoon`/`profile.comingSoon` i18n keys.
38. **[MEDIUM]** Fix Material Icons font loading on the Django admin login template (`/admin`).

---

## 7e. Content/Knowledge Implementation Progress (per `docs/CONTENT_KNOWLEDGE_IMPLEMENTATION_PROMPT.md`)

| Phase | Item | Status | Evidence |
|---|---|---|---|
| 0.1 | Card-count anti-pattern fix (REFACTOR) | ✅ DONE | `MINIMUM_CARDS=35` as floor-only, truncation removed, `_pad_cards` removed, shortfall flagged via `_needs_expansion`/`_card_shortfall` metadata. All 4 sources of truth reconciled (`enhanced_course_generator.py`, `admin_settings_service.py`, `knowledge/models.py`, `knowledge_service.py`). 4/4 blocking tests pass: 20-card course flagged not padded, 60-card course not truncated, exact-35 not flagged. |
| 1.1 | Terminology Engine (EXTEND `TranslationGlossary`) | ✅ DONE | 12 fields added via additive migration `0002_terminology_engine_fields.py`. Render-mode resolver built (`terminology.py`): first-mention→bilingual_parenthetical, repeat→arabic_only, curated english_technical/transliteration respected. 500 real bilingual terms seeded from UNESCO Thesaurus (CC BY-SA 3.0 IGO attribution per entry). 6/6 blocking tests pass. |
| 1.2 | Source Authority (REFACTOR) | ✅ DONE | `authority_tier` + `recency_decay_domain` on KnowledgeSource. New `SourceScoreModifier` model (GRADE-style). QualityStandard extended with `required_minimum_tier`, `recency_penalty_rate`, CEBMa `domain_evidence_profile`. Existing `credibility` untouched. 13/13 blocking tests pass. |
| 1.3 | Concept Graph (BUILD NEW) | Not started | |
| 2.1 | Curriculum Planning (BUILD NEW) | ✅ DONE | `curriculum_planner.py`: LLM-driven scope analysis → computed card count > 35 when scope demands. Deterministic fallback. Floor enforcement via `_adjust_to_floor()`. 7/7 blocking tests pass (advanced=50, intermediate=42). |
| 2.2 | Terminology Resolution (BUILD NEW) | ✅ DONE | `terminology_resolver.py`: queries TranslationGlossary per concept, builds controlled vocabulary prompt block. Mandatory renderings for glossary terms, flexible for unresolved. Integrated into generation pipeline. |
| 2.5 | Native Arabic Generation (REFACTOR) | ✅ DONE | Prompt template rewritten: "accurate translation" → independent native MSA composition. ARABIC COMPOSITION RULES + BILINGUAL COMPOSITION RULE blocks added. `translation/engine.py` explicitly PRESERVED for legacy backfill with documented split. 11/11 blocking tests pass. |
| 2.3 | Domain Validation (EXTEND) | ✅ DONE | `validate_source_authority()` in QualityAssuranceService. Checks cited sources against domain's `required_minimum_tier`. Integrated into `validate_for_publishing`. 4/4 blocking tests pass. |
| 2.4 | Arabic Quality Gate (EXTEND) | ✅ DONE | `arabic_quality_gate.py`: scaffolding detection (block), MT-indicator (warn), length thresholds, terminology consistency vs glossary, G-Eval LLM fluency judge. No CAMeL Tools GPL components. 7/7 tests pass. |
| 2.6 | EN↔AR Parity Checker (BUILD NEW) | ✅ DONE | `parity_checker.py`: compares outcomes count, card AR coverage, type distribution, terminology coverage. Flags for review, does NOT auto-block. 6/6 tests pass. |
| 2.7 | MSA/Dialect Policy (BUILD NEW) | ✅ DONE | `dialect_policy.py`: MSA for courses/assessments, Egyptian colloquial for coach/tutor/nudges. Injected into `ai_service.py`. No CAMeL Tools. 11/11 tests pass. |
| 2.8 | Quality Score dead-loop fix | Not started | |
| 3 | Methodology rules (4 mandatory) | ✅ DONE | `methodology_rules.py`: retrieval practice (quiz per module), spaced practice (concept revisitation), feedback guardrail (rejects person-directed praise without task focus), backward design (objectives↔assessments). 15/15 tests pass. |
| 4 | Model orchestration | Not started | |
| 2.4/2.7 | **LEGAL GATE: CAMeL Tools GPL-2.0** | **BLOCKED** | CAMeL Tools MSA/Egyptian data packages are GPL-2.0. Must NOT import into Django codebase. Requires: (a) isolate behind service boundary, (b) legal sign-off. |

---

## 8. Prioritized backlog — parallelizable workstreams

### Workstream A — Ship blockers (do first, small/independent fixes)
1. Fix `config/settings/__init__.py` prod import path + point CI at real production settings (§1.1)
2. ~~Gate `entrypoint.sh`'s superuser/seed creation behind an explicit env flag, remove hardcoded password (§1.2)~~ ✅ DONE
3. ~~Generate + commit the missing `onboarding` migration (§1.3)~~ ✅ DONE
4. ~~Add security headers at the nginx layer (§1.4)~~ ✅ DONE (incl. real CSP tailored to app's font/asset origins)
5. ~~Make `SECRET_KEY`/`POSTGRES_PASSWORD` hard-fail on missing env in production instead of silently falling back (§1.5)~~ ✅ DONE
6. Add `IsAdminUser` to the three unprotected onboarding viewsets (§1.7)

### Workstream B — Silent failure sweep (mechanical, low-risk, high-value)
7. Add `logger.exception(...)` to every bare `except: pass` touching `EventBus.emit`, `award_xp`, or notification creation (§2.3, full file list given)
8. ~~Fix `core/engines/notifications.py`'s `_send_email` kwarg mismatch (§2.2)~~ ✅ DONE (kwargs fixed + unit test added)

### Workstream C — Dead engine repair
9. Either build `UserSkillProfile`/`JobPosting` models or retire the Career Engine's dead subscriptions (§2.1)
10. Wire `AIInsight.objects.create(...)` somewhere real, or remove the dead read-only endpoints (§2.5)
11. Fix or retire `core/engines/ai_coach.py`'s dead `CoachingSession` reference

### Workstream D — Translation, done right this time
12. Fix `translation/engine.py`'s auto-trigger gap + confirm an `rqworker` actually runs, before any more manual translation work
13. Finish cleaning the 19/44 still-broken `_ar.json` files (re-verify per file, don't batch-trust)
14. ~~Build and wire real ingestion code (mirroring `_apply_arabic`) for all 44 remaining courses~~ ✅ DONE (commit 994a088 — `_apply_arabic()` added to all 44 seed commands + `apply_all_arabic` management command for retroactive bulk application)

### Workstream E — Frontend gaps
15. Directly verify `AdminSimulationGenerator.tsx`, `Simulations.tsx`, `SimulationPlayer.tsx`, `DynamicSimulationPlayer.tsx`, `CareerPaths.tsx`, `Categories.tsx` for real data wiring
16. Build admin CRUD UI for bundles, learning paths, roadmaps, exams, certificates, notifications, config (courses/users are done)
17. Add `aria-label` coverage to CourseDetail/CoursePlayer/Dashboard icon buttons
18. Consolidate the `Masar*` component family; delete `Pricing.old.tsx`; fix `HintButton.tsx`'s raw fetch call
19. Unify simulation state management (bring `DynamicSimulationPlayer` onto XState, or justify why not)

### Workstream F — Cleanup (do anytime, trivial)
20. Delete `views_admin.py.disabled`, `.env.backup`, stale `requirements.txt`
21. Archive the 115+ historical docs, keep this file as the one living plan
22. Decide fate of the 3 untracked root-level self-report files per §7

### Workstream G — Live-site polish bugs (confirmed on edu.usamif.com right now, §7b)
23. Add missing i18n key `bundles.difficulty.mixed` (and audit sibling `bundles.difficulty.*` keys) — currently renders as a raw key on the public Bundles page
24. Fix RTL `dir` attribute not being set to `"rtl"` on the course detail page (`/courses/<slug>`) when Arabic is active — works correctly on Dashboard/Bundles, broken specifically on course detail
25. Add missing Arabic translations for nav/footer keys: "Challenges", "Knowledge Library", "Learning Paths" — every other nav item translates correctly, these three don't
26. Fix untranslated lowercase difficulty token (e.g. `"intermediate"`) leaking as literal text on course detail page — a working correctly-cased badge exists elsewhere on the same page, use that same formatting path
27. Add visible validation error message when the login form is submitted with empty fields — currently fails silently with zero user feedback
28. Locate and test the actual React admin dashboard route on production (not `/admin` which is Django admin) using real admin credentials — verify AdminDashboard/AdminCourses/AdminUsers/AdminSimulationGenerator all work as expected live, not just in local dev

### Workstream H — Admin Control Center directive (2026-08-30/31) — VERIFIED DONE
All items independently re-verified via direct code/DB checks this session, not trusted from summaries:
- Real Group-based roles (`IsInGroup` permission class, used on 3+ real views)
- Enrollment-count backend privacy split (public serializer strips it; admin path keeps it)
- Admin AI confirm-before-write flow + `analyze_weak_courses`/`improve_course` handlers + real LLM fallback (no longer a stub)
- Simulation-generation quality gate wired into `views_admin.py`
- `CourseRequest` manual/auto `generation_mode` + real trigger points in recommendation/ai_service flows
- New admin pages: pricing edit dialog in `AdminBundles.tsx`, `AdminSystemHealth.tsx`, `AdminAuditLog.tsx`, `AdminLeaderboardAnalytics.tsx` — all real, wired to real endpoints, routes added to `App.tsx`
- Leaderboard backend switched `AllowAny` → `IsAuthenticated`, frontend guard added
- `bundle.completed` event parity fixed for both bundle systems (curated `UserBundle` + AI-personalized `CourseBundle`), now hits notifications + analytics + XP for both
- Test suite: 187/187 passing (2 skipped, dead-module reference) — confirmed via direct `manage.py test` run, not trusted from report. Fixed via targeted per-test mock/fixture corrections (patch targets, `APIRequestFactory`, `OneToOneField` reverse-accessor caching bug in `gamification_service.py`), NOT via fixing the 3 underlying SQLite migration issues — those are handled by pre-existing vendor guards / no-op migrations / state-only migrations (confirmed real and adequate, documented below).
- CI Postgres container is misconfigured (sets `DATABASE_URL`, Django reads `POSTGRES_DB` — tests silently run on SQLite in CI). Documented, not yet fixed — low priority since SQLite path is confirmed adequate for current test coverage; **but flagged**: `OnboardingStep.tags` is a Postgres-only `ArrayField` with a latent SQLite incompatibility that would surface the moment any test exercises it (currently none do).

### Workstream I — Simulation content batch 2 (2026-08-31) — VERIFIED DONE
- Added real, playable `SimulationPhase` content (5 phases each, `input_mode='choices'`, full bilingual MSA, verified zero dead-end/orphaned transitions via direct script) for all 12 previously-phase-less cybersecurity templates: `gdpr-basics`, `code-review-basics`, `indicator-analysis`, `vuln-scanning`, `behavioral-analysis`, `malware-analysis`, `soc2-audit`, `arch-review`, `advanced-hunting`, `compliance-audit`, `multi-compliance`, `network-pentest`. Split across 4 seed command files (`seed_cybersecurity_phases_{beginner,intermediate,advanced_a,advanced_b}.py`) to avoid the single-giant-file generation timeout hit on the first attempt.
- Verified via real end-to-end playthrough (real `APIClient` + `force_authenticate`, real AI-evaluated decisions, not mocked) for `gdpr-basics` and `soc2-audit` — both completed all 5 phases correctly, real Bedrock evaluation calls (4-24s each), real scores (78, 74).
- **New finding, NOT caused by this batch — pre-existing and platform-wide**: ALL 15 cybersecurity `SimulationTemplate` rows (the 12 new + the 3 pre-existing `ir-basics`/`web-pentest`/`apt-response`) have an empty `endings` list at the template level. `_select_ending()` in `views.py` correctly returns `None` when `endings` is empty, so every completed session gets a blank `final_grade`/`ending_achieved` despite a real numeric score. This is a template-metadata gap, not a phase-content or transition bug.
- **Second new finding, also pre-existing and platform-wide**: `check_simulation_quality` requires `narrative_prompt_ar` (not just `title_ar`) per phase for "Arabic coverage" scoring. All 15 cybersecurity templates — including the 3 pre-existing ones — score 0% Arabic-narrative coverage and FAIL the quality gate (80-85/100) on this single criterion. Does not block `is_active` or real play (confirmed both work), but blocks a clean pass of the formal quality gate.
29. ~~Add `endings` arrays to all 15 cybersecurity `SimulationTemplate` rows~~ ✅ DONE (2026-08-31) — 45 real bilingual endings applied via `backfill_simulation_endings` management command (fixtures at `api/simulations/fixtures/cybersecurity_content/endings_batch{1,2,3}.json`), idempotent/re-runnable. Fixed a genuine bug found during verification: `views.py::_generate_result` requires `ending['xp_multiplier']` (a different code path than `_select_ending`, which only needed `conditions`/`grade`) — this field was missing from the initial schema and caused a real 500 error on session completion until patched into all 45 endings. Verified via real playthrough (APIClient + force_authenticate, real Bedrock AI evaluation) for `gdpr-basics`, `soc2-audit`, `advanced-hunting` — all 3 now return real `final_grade`/`ending_achieved` instead of blank.
30. ~~Backfill `narrative_prompt_ar` on all cybersecurity `SimulationPhase` rows~~ ✅ DONE (2026-08-31) — all 75 phases across 15 templates now have genuine MSA `narrative_prompt_ar`, applied via `backfill_phase_narrative_ar` management command (fixtures at `api/simulations/fixtures/cybersecurity_content/phase_narratives_ar_batch{1,2,3}.json`), idempotent/re-runnable. Verified: `check_simulation_quality` now reports **PASS at 90-95/100 for all 15/15 templates** (up from FAIL at 80-85/100 before this fix).
31. Repeat the phase-content build for the next simulation domain (AI/ML or data analysis) using the same split-file pattern — **BLOCKED pending §33 verification** (see below).
32. Fix CI: add `POSTGRES_DB` to the job-level `env:` block (not just the service container's) if real Postgres test coverage is wanted; otherwise document that CI genuinely runs SQLite-only and remove the misleading unused Postgres service container.

### Workstream J — Content breadth question (2026-08-31) — NEEDS VERIFICATION AGAINST PRODUCTION
33. **Local dev SQLite currently has only 1 Domain (Cybersecurity) and 15 total `SimulationTemplate` rows.** 10+ other simulation seed commands exist in the codebase (`seed_marketing_simulations`, `seed_ai_ml_simulations`, `seed_data_analysis_simulations`, `seed_entrepreneurship_simulations`, `seed_product_management_simulations`, `seed_uiux_design_simulations`, `seed_soft_skills_simulations`, `seed_freelancing_simulations`, `seed_business_strategy_simulations`, `seed_diverse_types`) and appear real/idempotent (`get_or_create`-based) but are **not referenced anywhere in `entrypoint.sh`, CI, or any deploy script** — confirmed via grep. Only `seed_simulations` (the original cybersecurity 3) and 4 profession/config seed commands run automatically.
    - **NOT YET VERIFIED**: whether this is a local-dev-only gap (production already has these domains seeded from a manual run at some point) or a genuine platform-wide gap (these domains have never existed anywhere, including production).
    - **Required first step before any more simulation content work**: run the domain/template inventory query (see prompt shared with user 2026-08-31) against production's real database and compare to local dev's result above.
    - If production confirms these domains genuinely don't exist: this is likely the single largest completeness gap in the platform — the simulation ENGINE (phases, quality gates, AI evaluation, endings schema, `xp_multiplier`, all now proven solid on cybersecurity) is ready, but ~90% of the advertised subject-matter breadth may have zero real templates behind it.


---

*This document supersedes ad-hoc status/summary files as the project's single source of truth on current state. Update it in place as items complete — do not create parallel "FINAL_STATUS" documents.*
