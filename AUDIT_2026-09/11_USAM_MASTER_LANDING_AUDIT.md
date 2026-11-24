# USAM Product Audit — for the USAM Master Ecosystem Landing Page

> **Scope & honesty note.** This report is based on the *actual* E-USAM codebase in
> this repository (backend `backend/`, frontend `frontend/`). Where I state a fact
> it is grounded in code I read. Where I could not fully verify at runtime, I say so.
> Anything forward-looking is explicitly under **RECOMMENDATIONS**.
>
> **Critical finding up front:** this repository contains **exactly ONE** of the four
> products in the intended USAM ecosystem — the **Education / Learning platform**.
> There is **no Career/Jobs platform, no Freelancing platform, and no Kids platform**
> in this codebase. Some *learning-oriented* "career path / roadmap" features exist
> **inside** the education product (they teach toward careers; they are not a jobs
> marketplace). Do not represent this repo as containing all four products.

---

## 1. PROJECT OVERVIEW

| Item | Value (verified) |
|---|---|
| **Project name** | E-USAM (USAM) — internal Django project label `Django-APP`; frontend package `vite_react_shadcn_ts` |
| **Product purpose** | AI-powered, card-based bilingual (EN/AR) **learning platform** — courses, simulations, gamification, AI coaching |
| **Production URL** | `https://edu.usamif.com` (also allows `eusam.com`, `www.eusam.com`) |
| **Frontend framework** | React 18 + TypeScript + Vite 5 |
| **UI system** | Tailwind CSS 3.4 + shadcn/ui (Radix primitives) + framer-motion |
| **Backend framework** | Django 5.2 + Django REST Framework 3.16 |
| **Database** | PostgreSQL in production (SQLite fallback in dev) |
| **Auth** | JWT (SimpleJWT) + dj-rest-auth + django-allauth (email/password, social, MFA); AWS Cognito views also present |
| **AI** | AWS Bedrock with smart model routing (`backend/services/ai_service.py`); Anthropic SDK also a dependency |
| **Async/queue** | django-rq + Redis (Redis also used for cache + rate limiting) |
| **Payments** | `api.payments` app — provider-agnostic; ManualGateway works, Stripe/Paymob/Fawry are adapter stubs |
| **Storage** | django-storages + boto3 (S3-capable); local media in dev |
| **Email** | django-anymail (Brevo/`sib-api-v3-sdk`) |
| **Deployment** | systemd service `eusam-backend` → Gunicorn on `127.0.0.1:8002`; Nginx serves SPA from `/var/www/eusam` and proxies `/api/`, `/admin/`, `/swagger/` to Gunicorn |
| **Env structure** | `config/settings/{base,dev,production}.py`; `DJANGO_SETTINGS_MODULE=config.settings.production` in prod |

**Environments / settings split**
- `config/settings/base.py` — shared settings, `INSTALLED_APPS`, DRF, JWT, Bedrock config.
- `config/settings/dev.py` — `DEBUG=True`, permissive CORS, console email.
- `config/settings/production.py` — SSL hardening, Postgres required, explicit `ALLOWED_HOSTS`/CORS/CSRF.

**Shared with other USAM products (verified):** The only cross-product signal in code is the **shared brand domain `usamif.com`** and a **sibling Nginx vhost `shv.usamif.com`** (a *different* site served from `/var/www/shv`, proxying port 8000 — not part of this codebase). There is **no shared auth service, no shared API gateway, no shared design package** wired into this repo. Any ecosystem-level sharing would be **new work** (see §16 RECOMMENDATIONS).

**Important dependencies (frontend):** `@tanstack/react-query`, `react-router-dom` v6, `framer-motion`, `i18next`/`react-i18next`, `recharts`, `@monaco-editor/react` (code sandbox), `xstate` + `@xstate/react` (simulation state machine), `@xyflow/react` (roadmap/graph), `@dnd-kit/*`, `zustand`, `zod`, `react-hook-form`, `driver.js` (product tour), `sonner` (toasts), `react-helmet-async` (SEO).

**Important dependencies (backend):** `djangorestframework`, `djangorestframework-simplejwt`, `dj-rest-auth`, `django-allauth`, `drf-spectacular` (OpenAPI), `boto3` (Bedrock/S3), `anthropic`, `redis` + `django-rq`, `rdflib` (concept graph), `django-unfold` (admin), `qrcode` + `reportlab` (certificates), `django-modeltranslation`, `django-ratelimit`, `imagekit`.

---

## 2. COMPLETE PAGE INVENTORY

> Source of truth: `frontend/src/App.tsx` (React Router route table). "Exposed from Master Page?" is my recommendation for the future hub.

### Public routes

| Path | Page | Auth | User type | Purpose | Status | Expose from Master? |
|---|---|---|---|---|---|---|
| `/` | Landing | Public | Visitor | Product hero / marketing entry | Implemented | Yes (primary redirect target) |
| `/about` | About | Public | Visitor | Mission / values | Implemented | Optional |
| `/categories` | Categories | Public | Visitor | Browse course domains | Implemented | Yes |
| `/courses` | CourseCatalog | Public | Visitor | Browse/search courses | Implemented | Yes |
| `/courses/:slug` | CourseDetail | Public | Visitor | Course landing + enroll | Implemented | Deep link |
| `/player/:slug` | CoursePlayer | Public* | Learner | Card-based course player | Implemented (enroll-gated per card) | Deep link |
| `/course/:slug/assessment` | CourseAssessment | Public* | Learner | Final assessment | Implemented | No |
| `/pricing` | Pricing | Public | Visitor | Plans/pricing | Implemented | Optional |
| `/faq` | FAQ | Public | Visitor | FAQs | Implemented | Optional |
| `/contact` | Contact | Public | Visitor | Contact form (`/api/v1/contact/`) | Implemented | Optional |
| `/bundles` | Bundles | Public | Visitor | Course bundles | Implemented | Yes |
| `/bundles/:id` | BundleDetail | Public | Visitor | Bundle detail + purchase | Implemented | Deep link |
| `/knowledge` | KnowledgeLibrary | Public | Visitor | Source/citation library | Implemented | Optional |
| `/careers` | CareerPaths | Public | Visitor | **Learning** career roadmaps (not jobs) | Implemented | Yes (as "career learning") |
| `/careers/:slug` | RoadmapDetail | Public | Visitor | Roadmap detail | Implemented | Deep link |
| `/learning-paths` | LearningPaths | Public | Visitor | Curated learning paths | Implemented | Yes |
| `/leaderboard` | Leaderboard | Public | Visitor | Gamification leaderboard | Implemented | Optional |
| `/challenges` | Challenges | Public | Visitor | Gamified challenges | Implemented | Optional |
| `/badges` | Badges | Public | Visitor | Badge catalog | Implemented | No |
| `/certificates` | Certificates | Public | Visitor/Learner | Certificate list | Implemented | Optional |
| `/certificates/verify/:certificate_id` | CertificateVerify | Public | Anyone | Public certificate verification | Implemented | Deep link (employer trust) |
| `/simulations` | Simulations | Public (login to start) | Learner | Simulation catalog | Implemented | Yes |
| `/simulations/:slug` | SimulationDetail | Public | Learner | Simulation detail | Implemented | Deep link |
| `/practice` | Practice | Public (login to submit) | Learner | Practice problem bank | Implemented (seeded, AI-evaluated) | Yes |
| `/solutions` | Solutions (hub) | Public | Visitor | Audience segmentation hub | Implemented (new) | Yes |
| `/solutions/individuals`, `/business`, `/government` | Solutions (audience) | Public | Visitor | Audience landing pages | Implemented (new) | Yes |
| `/masar` | MasarShowcase | Public | Visitor | Masar character/expression showcase | Implemented | No (internal/demo) |
| `/onboarding` | Onboarding | Public | New user | Onboarding flow | Implemented | No |
| `/login`, `/register` | Login / Register | Public | Visitor | Auth (split-panel login redesign) | Implemented | Yes (auth entry) |
| `/verify-email`, `/forgot-password`, `/reset-password/:uid/:token`, `/mfa-verify` | Auth flows | Public | Visitor | Email verify, password reset, MFA | Implemented | No |
| `*` | NotFound | Public | Anyone | 404 | Implemented | No |

\* `/player/*` and assessment are reachable but **enrollment-gated per card** by the backend.

### Authenticated (learner) routes

| Path | Page | Purpose | Status |
|---|---|---|---|
| `/dashboard` | Dashboard | Learner home | Implemented |
| `/my-learning` | MyLearning | Enrolled courses / progress | Implemented |
| `/my-path` | MyCareerPath | Personal roadmap | Implemented |
| `/ai-coach` | AICoach | **Masar** AI chat coach | Implemented |
| `/analytics` | LearningAnalytics | Personal learning analytics | Implemented |
| `/profile`, `/profile/edit` | Profile | Profile + settings | Implemented |
| `/notifications` | Notifications | Notification center | Implemented |
| `/simulations/history` | SimulationHistory | Past simulation sessions | Implemented |
| `/simulations/result/:sessionId` | SimulationResultPage | Simulation result | Implemented |
| `/simulations/play/:slug` | SimulationPlayer | Guided simulation runner | Implemented |
| `/simulations/dynamic/:sessionId` | DynamicSimulationPlayer | Dynamic (AI) simulation runner | Implemented |
| `/career-journey/:sequenceId` | CareerJourney | Sequenced career journey | Implemented |

### Admin / internal routes (separated — do NOT expose from Master Page)

`/admin` (AdminDashboard), `/admin/simulations/generate`, `/admin/challenges`, `/admin/users`, `/admin/knowledge`, `/admin/courses`, `/admin/bundles`, `/admin/certificates`, `/admin/notifications`, `/admin/learning-paths`, `/admin/roadmaps`, `/admin/content-standards`, `/admin/system-health`, `/admin/audit-log`, `/admin/leaderboard-analytics` — all wrapped in `<AdminRoute>`. Plus Django admin at `/admin/` (server) and Swagger at `/swagger/` (staff-only).

---

## 3. FEATURE INVENTORY

| Feature | What it does | Where (route) | Who | Backend dep | Status |
|---|---|---|---|---|---|
| **Global search** | Search courses/content | Navbar `GlobalSearch` → `/api/v1/search/` | All | `api.core.global_search` | Implemented |
| **Course catalog + filters** | Browse/filter/search courses by domain, difficulty | `/courses`, `/categories` | All | `api.courses` | Implemented |
| **Card-based course player** | Knowledge/quiz/action/discussion/power cards; optional chart/table/diagram visual elements | `/player/:slug` | Learner | `api.courses`, `api.ai_workspace` | Implemented |
| **AI card evaluation** | AI grades submissions, gives feedback + XP | In player (AIWorkspace) | Learner | `/api/v1/workspace/<card>/evaluate/` | Implemented |
| **Code sandbox** | In-browser code run for coding cards/practice | Player, Practice | Learner | `/api/v1/sandbox/execute/` | Implemented |
| **Practice problem bank** | Standalone AI-evaluated practice; XP via gamification | `/practice` | Learner | `api.practice` | Implemented (5 seeded problems) |
| **Simulations** | Guided + dynamic AI scenario simulations (XState machine) | `/simulations/*` | Learner | `api.simulations` | Implemented (mature) |
| **Career/learning roadmaps** | Learning roadmaps toward careers (graph via `@xyflow/react`) | `/careers`, `/my-path`, `/career-journey/:id` | All / Learner | `api.careers` | Implemented |
| **Learning paths** | Curated multi-course paths | `/learning-paths` | All | `api.careers`/`onboarding` | Implemented |
| **Bundles** | Grouped course purchases | `/bundles`, `/bundles/:id` | All | `api.bundles` | Implemented |
| **Gamification** | XP, levels, badges, streaks, leaderboard, challenges | `/leaderboard`, `/badges`, `/challenges` | Learner | `api.gamification`, `services/gamification_service.py` | Implemented |
| **Certificates** | Issue + public verify (QR/PDF) | `/certificates`, `/certificates/verify/:id` | Learner/Public | `api.courses` (certs) | Implemented |
| **AI Coach (Masar)** | Conversational learning coach | `/ai-coach` | Learner | `api.ai_coach` | Implemented |
| **AI Companion (Masar floating)** | Floating guide + contextual nudges | Global overlay | All | `api.ai_coach`, `useSmartNudges` | Implemented |
| **Knowledge library** | Evidence sources + citations + license | `/knowledge`, admin | All/Admin | `api.knowledge` | Implemented |
| **Notifications** | In-app notifications | `/notifications` | Learner | `api.notifications` | Implemented |
| **Progress tracking** | Course/card progress, enrollment status | `/my-learning`, `/dashboard` | Learner | `api.courses` (enrollment/progress) | Implemented |
| **Learning analytics** | Personal analytics dashboards | `/analytics` | Learner | `api.analytics` | Implemented |
| **Profile & settings** | Profile, prefs, language, learning style/pace, MFA | `/profile` | Learner | `api.users` | Implemented |
| **Onboarding + product tour** | Guided onboarding + driver.js tour | `/onboarding`, global | New user | `api.onboarding` | Implemented |
| **Payments / checkout** | Order + transaction lifecycle; entitlement grant | Bundle/course purchase | Learner | `api.payments` | Partial (ManualGateway works; Stripe/Paymob/Fawry stubs) |
| **Arabic engine / translation** | Bilingual content, translation pipeline, quality gate | Global (EN/AR) | All | `api.translation`, `api.core.engines.arabic_engine` | Implemented |
| **Admin AI ops** | Admin AI chat, course/simulation generation, content standards, system health, audit log | `/admin/*` | Admin | `api.admin_ai`, `api.courses` generators | Implemented |
| **Uploads / media** | Course images, avatars (imagekit optimization) | Various | Learner/Admin | imagekit + storages | Implemented |
| **Contact form** | Marketing contact | `/contact` | Public | `/api/v1/contact/` | Implemented |
| **Subscriptions / wallets** | — | — | — | — | **Not found** (no subscription or wallet model) |
| **Jobs / applications / freelancing / services / messaging** | — | — | — | — | **Not found** (not in this codebase) |

---

## 4. USER TYPES / ROLES

The `User` model (`api/users/models.py`) is **email-based** and does **not** define product roles/user-types. Access control is via Django's `is_staff`/`is_superuser` and enrollment/ownership, plus a `permissions` engine (`api.core.engines`, referenced as `permissions v2.0.0`). Frontend guards are `ProtectedRoute` (authenticated) and `AdminRoute` (staff).

**Roles that actually exist:**

| Role | Entry point | Onboarding | Dashboard | Features | Permissions |
|---|---|---|---|---|---|
| **Visitor (anonymous)** | `/` | — | — | Browse courses/bundles/simulations catalog, previews, certificate verify, Solutions | Public read + preview cards |
| **Learner (authenticated)** | `/login` → `/dashboard` | `/onboarding` + tour, profile prefs (language/pace/style) | `/dashboard`, `/my-learning` | Full learning: courses, player, practice, simulations, AI coach, gamification, certificates, analytics | Own data + enrolled content |
| **Admin/staff** | `/login` → `/admin` | — | `/admin` (AdminDashboard) | Content generation, users, knowledge, courses, bundles, certificates, system health, audit log | `is_staff`/`is_superuser` + permissions engine |

**Roles that do NOT exist in code (despite ecosystem intent):** job seeker, freelancer, employer, company, parent, child, government/organization as *distinct role types*. Note: `/solutions/business` and `/solutions/government` are **marketing pages only** — there is no business/government account type, dashboard, or data model behind them.

---

## 5. USER JOURNEYS (verified from routes/components)

1. **Visitor → Learner**
   `/` → `/register` → email verify (`/verify-email`) → `/onboarding` (prefs + tour) → `/dashboard`.
2. **Browse → Enroll → Learn**
   `/courses` → `/courses/:slug` → enroll → `/player/:slug` (cards) → AI evaluates action cards → XP/badges → `/course/:slug/assessment` → certificate.
3. **AI-guided learning**
   Any page → Masar floating companion / `/ai-coach` → ask question / get nudge → recommended course or path → feature route.
4. **Practice loop**
   `/practice` → pick problem → solve (sandbox or written) → submit → AI evaluation + XP → retry/next.
5. **Simulation**
   `/simulations` → `/simulations/:slug` → `/simulations/play/:slug` (guided) or `/simulations/dynamic/:sessionId` (AI) → `/simulations/result/:sessionId`.
6. **Career/roadmap learning**
   `/careers` → `/careers/:slug` (roadmap) → start → `/my-path` / `/career-journey/:sequenceId`.
7. **Purchase**
   `/bundles/:id` or course → checkout (`/api/v1/payments/checkout/`) → ManualGateway settle → `CourseEnrollment` granted.
8. **Admin content generation**
   `/login` (staff) → `/admin` → `/admin/courses` or `/admin/simulations/generate` → AI generation → content standards/QA → publish.

---

## 6. NAVIGATION AUDIT

**Primary navbar** — `frontend/src/components/Navbar.tsx`. Renders a different set by auth state.

*Public (logged-out) navbar:* Home, **Solutions ▼** (dropdown: Individuals / Businesses / Government + "Explore all"), About, Categories, Bundles, Simulations, FAQ, Contact. Right side: Global search, language toggle (EN/ع), theme toggle, Sign In, Get Started.

*Authenticated navbar:* Dashboard, My Learning, Simulations, **Practice**, Categories, Bundles, **Masar** (AI coach, `/ai-coach`), Leaderboard. Right side: search, language, theme, profile, logout. (Solutions dropdown is now also shown per the latest change.)

**Mobile navigation:** hamburger drawer mirroring the above with a Solutions section for logged-out users.

**Footer:** `frontend/src/components/Footer.tsx` — platform links, description, "all systems operational" indicator (content per i18n).

**Functionality/quality flags:**
- **Solutions dropdown** — history of not opening (Radix navigation-menu viewport issue), rebuilt as a self-contained click/hover popover with a solid panel. **Verify live after deploy.**
- `/badges`, `/masar` — real pages but low value for the Master hub (internal/demo).
- `/careers` label can **mislead** in an ecosystem context: it is *learning roadmaps*, not a jobs marketplace. **Rename to "Career Learning" / "Roadmaps"** when presented at ecosystem level to avoid clashing with a future Jobs product.
- No navigation item points to a non-existent page (all routes resolve). Audience nav items (`/solutions/*`) are marketing-only — accurate as "solutions," but they do **not** represent distinct product capabilities yet.

---

## 7. DESIGN SYSTEM AUDIT

**Source of tokens:** `frontend/src/index.css` (CSS variables, HSL) + `frontend/tailwind.config.ts`. Values below are copied from code.

**Colors (light mode, HSL):**
- background `180 15% 97%`, foreground `180 70% 13%`
- card `0 0% 100%` / card-foreground `180 70% 13%`
- popover `0 0% 100%`
- **primary (deep teal) `178 70% 13%`**, primary-foreground `0 0% 100%`
- secondary `180 15% 92%`
- muted `0 0% 95%` / muted-foreground `0 0% 40%`
- accent `180 20% 92%`
- destructive/error `0 84% 60%`
- success `160 84% 39%`
- warning `38 92% 50%`
- info `217 91% 60%`
- border/input `180 12% 88%`, ring `178 70% 13%`
- **radius `0.75rem`**
- USAM brand: `--deep-teal 178 70% 13%`, `--accent-teal 178 45% 70%`, `--light-gray 0 0% 95%`, `--pure-black 0 0% 0%`, `--medium-gray 0 0% 78%`
- Card-type accents: red `0 84% 60%`, green `160 84% 39%`, blue `217 91% 60%`, yellow `45 93% 47%`, black `0 0% 10%`
- Dark mode overrides exist (primary flips to a lighter teal `178 55% 70%`, backgrounds to deep teal-black).

**Typography:** Google Font **Cairo** (weights 400/500/600/700) imported in `index.css` — chosen for strong Arabic support. Tailwind default sizing scale; headings/body via utility classes.

**Reusable components (`frontend/src/components/ui/*`, shadcn/Radix):** button, card, input, textarea, label, form, select, dropdown-menu, navigation-menu, hover-card, popover, dialog/alert-dialog, tabs, badge, table, alert, toast + sonner, tooltip, progress, accordion, avatar, checkbox, switch, radio-group, slider, scroll-area, separator, menubar, carousel (embla), command (cmdk), skeleton/`LoadingSkeletons`. Custom: `MasarCharacterFull`, `MasarIcon`, `MasarCompanion`, `CardVisualElement`, `CodeSandbox`, `AIWorkspace`, `GlobalSearch`, `SolutionsMenu`, `SEO`, `TourEngine`.

**Visual language:** rounded (radius 0.75rem, many `rounded-2xl`), soft shadows, teal gradients (`from-primary to-teal-600`), framer-motion transitions (fade/slide/spring), hover scale micro-interactions, RTL-aware via i18n direction. Icons: **lucide-react**. Illustration/character: **Masar** SVG (redesigned "guide orb"). Charts: **recharts**.

**Responsive:** Tailwind breakpoints (`sm/md/lg/xl`), `hidden md:flex` desktop nav + mobile drawer, `min-h-screen` layouts, container padding utilities.

---

## 8. BRAND ASSETS (with paths)

| Asset | Path |
|---|---|
| Logo (light) | `frontend/public/logo-light.svg` |
| Logo (dark) | `frontend/public/logo-dark.svg` |
| Logo (generic) | `frontend/public/logo.svg` |
| Favicon (ico) | `frontend/public/favicon.ico` |
| Favicon (svg) | `frontend/public/favicon.svg` |
| PWA manifest | `frontend/public/manifest.json` |
| Offline page | `frontend/public/offline.html` |
| Placeholder image | `frontend/public/placeholder.svg` |
| robots.txt | `frontend/public/robots.txt` |
| Service worker | `frontend/public/sw.js` |
| **Masar character (mascot)** | `frontend/src/components/MasarCharacterFull.tsx` (SVG, redesigned) |
| **Masar logo-mark / compass icon** | `frontend/src/components/MasarIcon.tsx` (`MasarIcon`, `MasarIconCompact`, `MasarIconLarge`) |
| Font | **Cairo** via Google Fonts (imported in `frontend/src/index.css`) |
| Confetti (celebration) | `react-confetti` (dependency) |

No Lottie animations found. Marketing/brand assets are also served via `api.marketing` (`/api/v1/marketing/brand-assets/`).

---

## 9. AI FEATURES

**Core engine:** `backend/services/ai_service.py` — **AWS Bedrock** with task-based model routing + fallback chains. Providers/models in code:
- Frontier: `anthropic.claude-3-5-sonnet-20241022-v2:0`, `amazon.nova-pro-v1:0`
- Standard: `amazon.nova-lite-v1:0`, `meta.llama3-3-70b-instruct-v1:0`
- Cheap: `amazon.nova-micro-v1:0`, `amazon.nova-lite-v1:0`
- Embeddings: `amazon.titan-embed-text-v2:0`, `cohere.embed-english-v3`
- Shadow candidate: `2024.12.karnak-40b-v1.0` (custom pilot)
- Default: `AI_MODEL` env, fallback `amazon.nova-lite-v1:0`

`anthropic` SDK is also a dependency (direct Anthropic path may exist alongside Bedrock).

| AI feature | Purpose | User | UI entry | Backend endpoint | Model routing | Status |
|---|---|---|---|---|---|---|
| **Masar AI Coach** (chatbot/assistant) | Conversational learning guidance | Learner | `/ai-coach`, floating companion | `api.ai_coach` (`/api/v1/ai-coach/…`) | `LEARNING_COACH`/`TUTOR_RESPONSE` (nova-lite→micro) | Implemented |
| **AI Workspace evaluation** (assistant) | Grade card submissions, feedback, hints, XP | Learner | Card player AIWorkspace | `/api/v1/workspace/<card>/{chat,evaluate,hint}/` | `EVALUATION` | Implemented |
| **Practice evaluation** (assistant) | Grade practice submissions bilingually | Learner | `/practice` | `/api/v1/practice/problems/<id>/submit/` | `EVALUATION` | Implemented |
| **Course generation** (generation) | Generate courses/cards | Admin | `/admin/courses` | course generators (`services/course_generator.py`) | `COURSE_GENERATION`/`ENHANCEMENT` | Implemented |
| **Assessment generation** (generation) | Generate assessments | Admin | admin | `ASSESSMENT_GENERATION` | Implemented |
| **Simulation AI** (agent-like) | Narrative, evaluation, hints, debrief, world/template gen | Learner/Admin | `/simulations/*`, `/admin/simulations/generate` | `api.simulations` | `SIMULATION_*` tasks | Implemented (mature) |
| **Path / bundle recommendation** (recommendation) | Recommend paths/bundles | Learner | dashboard/coach | `PATH_RECOMMENDATION`, `BUNDLE_RECOMMENDATION` | Implemented |
| **Smart nudges / re-engagement** (automation) | Contextual nudges | Learner | floating companion | `REENGAGEMENT`, `useSmartNudges` | Implemented |
| **Arabic engine** (generation/quality) | Translate + quality-gate bilingual content | System/Admin | global | `api.translation`, `arabic_engine`, `arabic_quality_gate` | routing per task | Implemented |
| **Admin AI chat / ops** (agent) | Admin operations assistant | Admin | `/admin` | `api.admin_ai` (`/api/v1/admin/…`) | routed | Implemented |
| **Sandbox search / diagnostics / card formatting** | Content ops | System/Admin | internal | `SANDBOX_SEARCH`, `DIAGNOSTIC_QUESTIONS`, `CARD_FORMATTING` | cheap tier | Implemented |

**Auth/fallback:** AI endpoints require auth (learner or staff as appropriate). The service has explicit **fallback chains** per `TaskType` (frontier→standard→cheap) and graceful degraded responses on failure (verified in practice/workspace views). Prompts/system instructions live inside the service and per-app view modules (e.g., `ai_workspace/views.py`, `templates.py`); versioned prompts exist via `api.knowledge` `PromptVersion`. Context sources: course/card content, user progress, enrollment, knowledge sources.

---

## 10. AI GUIDE / CHARACTER — "Masar"

| Attribute | Reality in code |
|---|---|
| **Name** | Masar (مسار = "path") |
| **Role** | AI learning companion / coach / guide |
| **Personality** | Educational, encouraging mentor (nudge copy rewritten to educational tone, EN+AR) |
| **Visual identity** | Redesigned SVG "guide orb" — `MasarCharacterFull.tsx` (14 expressions, 10 poses, blink/gesture animations); compass/path logo-mark in `MasarIcon.tsx` |
| **Chat UI** | `/ai-coach` (full chat) + `MasarCompanion` floating widget (launcher + greeting + nudges + FAQ panel for logged-out) |
| **Where it appears** | Login (branded panel), AI Coach page, floating companion (global), Practice/Workspace avatars, WelcomeOverlay, MasarShowcase, Suggestions |
| **Before login** | Yes — floating companion shows a FAQ/greeting panel for anonymous visitors (does not require auth to greet) |
| **After login** | Yes — full conversational coach + contextual nudges tied to learner state |
| **What it knows** | Course/card content, learner progress, recommendations (via backend context) |
| **What it can do** | Answer questions, recommend courses/paths, evaluate submissions, hint, nudge |
| **What it cannot do (verified absence)** | It has **no** knowledge of jobs, freelancing, or kids products (they don't exist here); it does not place users into a jobs marketplace |
| **Hand-off** | Routes users to `/courses`, `/practice`, `/simulations`, `/my-path` via CTAs/nudges |

**For the Master Page:** Masar is the natural **ecosystem AI guide candidate**, but today it only knows the **education** product. Extending it to route across all four products is **new work** (RECOMMENDATION).

---

## 11. API / ROUTE MAP (verified from `config/urls.py` + app urls)

> Auth: JWT bearer unless noted public. Secrets omitted.

**System / public**
- `GET /api/v1/health/` — health check — public
- `POST /api/v1/contact/` — contact form — public
- `GET /api/v1/search/` — global search — public
- `GET /sitemap.xml` — SEO sitemap — public

**Auth / user** (`api.users`, dj-rest-auth)
- `POST /api/v1/auth/login/`, `POST /api/v1/auth/logout/`, `POST /api/v1/auth/register/`
- `GET /api/v1/auth/user/` — current user + profile
- password reset / email verify / MFA / social (allauth) / Cognito views
- `GET /api/v1/users/me/dashboard-stats/` — dashboard stats

**Courses / content** (`api.courses`, mounted at `/api/v1/`)
- `GET /api/v1/courses/`, `GET /api/v1/courses/:slug/`
- `GET /api/v1/categories/`, `GET /api/v1/domains/`
- `POST /api/v1/cards/:id/reveal/`, card completion
- `GET /api/v1/enrollments/my-courses/`
- reviews, certificates, course requests

**Feature apps**
- `/api/v1/careers/…` (roadmaps, goals) — mixed public/auth
- `/api/v1/gamification/…` (leaderboard, XP, badges, challenges)
- `/api/v1/ai-coach/chat/` — AI coach — auth
- `/api/v1/workspace/<card>/{chat,evaluate,hint,history}/` — AI workspace — auth
- `/api/v1/practice/{problems/, problems/:id/, problems/:id/submit/, history/}` — practice
- `/api/v1/simulations/…` — simulations (catalog/session/play/result)
- `/api/v1/bundles/…` — bundles
- `/api/v1/knowledge/{sources/, sources/:id/, collections/…}` — knowledge library
- `/api/v1/notifications/…`, `/api/v1/analytics/…`, `/api/v1/onboarding/…`
- `/api/v1/translation/…` — translation/arabic engine
- `/api/v1/marketing/brand-assets/` — brand assets
- `/api/v1/sandbox/execute/` — code execution — auth
- `/api/v1/payments/{providers/, checkout/, orders/, orders/:id/}` — payments — auth
- `/api/v1/admin/…` — admin AI ops — staff

**Docs (staff-only):** `GET /api/schema/`, `GET /swagger/`.

---

## 12. DATABASE / DATA MODEL (entities that actually exist)

- **users:** `User` (email-based), `UserProfile` (language, pace, learning style, gamification fields), `UserAddress`
- **courses:** `Domain`, `CourseCategory`, `Course`, `Module`/`Lesson`, `Card` (+ `details` JSON incl. optional `visualElements`, bilingual `*_ar`), `CourseEnrollment`, `CardProgress`, `CourseReview`, `CourseRequest`, `CourseBundle`, `Certificate`, `CertificateTemplate`
- **careers:** roadmap/goal/roadmap-relationship, `UserSkillProfile`, `JobPosting` *(note: `JobPosting` exists as a careers-learning entity per migration `careers.0004`; it is not a jobs-marketplace app)*
- **gamification:** `XPTransaction`, badges, streaks, levels, challenges
- **knowledge:** `KnowledgeSource` (+ `license`, authority tier, credibility), `SourceCollection`, `SourceTag`, `ContentCitation`, `QualityStandard`, `SourceScoreModifier`, `PromptVersion`, `GenerationAudit`, `Concept`, `ConceptRelationship`, `CourseConceptMap` (RDF concept graph)
- **simulations:** Template/Phase/Session/World/Task models
- **practice:** `PracticeProblem`, `PracticeAttempt`
- **payments:** `Order`, `Transaction`
- **ai_workspace:** `WorkspaceSession`, `CourseTemplate`
- **ai_coach:** conversation/nudge models
- **notifications / analytics / onboarding / translation:** their respective models

**Not present:** subscriptions, wallets, job applications, freelancer/service/project, messaging/chat-between-users, parent/child accounts.

---

## 13. ANALYTICS / TRACKING

- **In-app analytics app** `api.analytics` — logs user activity/metrics; `/api/v1/analytics/activity/` and learner `/analytics` dashboard; admin `/admin/leaderboard-analytics`.
- No third-party analytics provider (GA/Segment/PostHog) is wired in code that I found.

**RECOMMENDATIONS (not existing):** For the Master Page funnel, add ecosystem-level events: `master_view`, `product_card_click{product}`, `product_redirect{product}`, `ai_guide_open`, `deep_link_click{route}`, `signup_start/complete{product}`. Label these as new instrumentation.

---

## 14. MOBILE / RESPONSIVE

- **Breakpoints:** Tailwind defaults (`sm 640`, `md 768`, `lg 1024`, `xl 1280`).
- **Nav:** desktop `hidden md:flex`; mobile hamburger drawer (AnimatePresence), body-scroll lock when open.
- **Responsive components:** grids collapse (`sm:grid-cols-2 lg:grid-cols-3`), containers with responsive padding, `min-h-screen`.
- **RTL:** direction flips with Arabic (`i18n/index.ts` applies direction); logical properties (`start/end`, `rtl:` variants) used in newer components.
- **Known issues (observed this session):** floating Masar greeting bubble clipped off-screen (fixed with width cap); Solutions dropdown open/visibility issues (rebuilt). Verify both live on mobile after deploy.
- **PWA:** manifest + `sw.js` service worker present — **note:** the service worker aggressively caches; hard-refresh/incognito needed to see new deploys.

---

## 15. CURRENT PROBLEMS

**CRITICAL**
- **Deploy delivery gap (process, now understood):** frontend build must be `rsync`'d to `/var/www/eusam`; earlier deploys missed this, so new UI didn't appear. Service worker cache compounds it. — *Fix: always `npm run build && sudo rsync -a --delete dist/ /var/www/eusam/`; test in incognito.*
- **Only 1 of 4 ecosystem products exists.** Career/Jobs, Freelancing, Kids are absent. Master Page must not imply otherwise.

**HIGH**
- **Payments partial:** only ManualGateway functional; Stripe/Paymob/Fawry are stubs. Real online purchase not live.
- **Solutions dropdown reliability:** repeatedly failed to open (Radix viewport / z-index / cache); rebuilt — must be verified live.
- **`pip install -e` on server** failed under Python 3.14 + missing jpeg headers; works only in the venv (3.12) after `ensurepip`. Deploy docs should avoid the system pip path.

**MEDIUM**
- **385 `drf_spectacular` W002 warnings** — many APIViews lack explicit serializers (API-docs noise, not runtime errors).
- **`/careers` naming** misleads at ecosystem level (learning roadmaps vs jobs).
- **nginx cosmetic warning** — `protocol options redefined for [::]:443` from the sibling `shv` vhost (not this product).
- **Conflicting status docs** — multiple `*_SUMMARY/REPORT.md` files historically contradict code; trust code.

**LOW**
- `/masar`, `/badges` low-value public routes.
- `django_ratelimit.W001` Redis-cache-not-officially-supported warning (harmless).
- Duplicate/legacy components removed in recent cleanup (e.g., old `PlatformCharacter`, `SmartAssistant`) — confirm no stale imports remain.

> I did **not** run a live click-through of every route or capture browser console errors in this pass; "dead button/broken link" claims above are limited to what code + this session's screenshots showed. A full runtime QA pass is a **RECOMMENDATION**.

---

## 16. MASTER LANDING PAGE READINESS (for THIS product)

- **Product identity:** USAM Education — an AI-powered, card-based bilingual (EN/AR) learning platform.
- **Core promise:** Learn by doing — bite-sized interactive cards, real practice, and Masar (AI guide) to reach job-ready skills.
- **Target audiences (real):** individual learners; presented (marketing-only) to businesses and government. **Not** jobs/freelance/kids audiences.
- **Main features to present:** Courses & catalog, Card-based player, Practice bank, Simulations, Learning roadmaps, Bundles, Gamification (XP/badges/leaderboard), Certificates (verifiable), Masar AI Coach, Bilingual EN/AR.
- **Major outcomes:** master practical skills, earn verifiable certificates, follow guided roadmaps, practice with AI feedback.
- **AI to present:** **Masar** (education coach) — scope it as the *learning* guide within the ecosystem.
- **Entry point / redirect:** Master Page → `https://edu.usamif.com/` (product home) or `/register`.
- **Deep links (real routes):**
  - Master → USAM Education → Courses → `/courses`
  - → Practice → `/practice`
  - → Simulations → `/simulations`
  - → Roadmaps/Career learning → `/careers`
  - → Bundles → `/bundles`
  - → AI Coach (Masar) → `/ai-coach`
  - → Sign up → `/register`
  - → Certificate verify (employer trust) → `/certificates/verify/:id`

**RECOMMENDATIONS for the ecosystem (new work, not existing):**
- Build the other three products (Jobs, Freelancing, Kids) separately; the Master Page should link out to each product's own domain/app.
- Consider a shared identity/SSO and a shared design-token package so products feel unified — none exists today.
- If Masar becomes the ecosystem guide, give it product-routing awareness (education vs jobs vs freelance vs kids) — currently education-only.
- Rename `/careers` presentation to "Career Learning / Roadmaps" to avoid clashing with a future Jobs product.

---

## 17. MASTER PAGE CONTENT DATA (machine-readable)

```json
{
  "product": "USAM Education",
  "tagline": "Learn by doing, one card at a time.",
  "description": "An AI-powered, card-based bilingual (Arabic & English) learning platform with courses, hands-on practice, simulations, guided roadmaps, gamification, verifiable certificates, and Masar — an AI learning companion.",
  "targetUsers": ["Individual learners", "Businesses (marketing-only today)", "Government (marketing-only today)"],
  "coreOutcomes": [
    "Master practical, job-ready skills",
    "Practice with instant AI feedback",
    "Follow guided learning roadmaps",
    "Earn verifiable certificates",
    "Learn fully in Arabic or English"
  ],
  "features": [
    "Card-based courses", "Practice problem bank", "Simulations",
    "Learning roadmaps", "Course bundles", "Gamification (XP/badges/leaderboard)",
    "Verifiable certificates", "Masar AI coach", "Learning analytics", "Bilingual EN/AR"
  ],
  "aiAgents": [
    {"name": "Masar", "type": "learning coach/guide", "route": "/ai-coach", "provider": "AWS Bedrock (Nova/Claude/Llama routing)"}
  ],
  "importantRoutes": ["/", "/courses", "/practice", "/simulations", "/careers", "/bundles", "/ai-coach", "/register", "/login"],
  "deepLinks": [
    {"label": "Browse Courses", "route": "/courses"},
    {"label": "Practice", "route": "/practice"},
    {"label": "Simulations", "route": "/simulations"},
    {"label": "Roadmaps", "route": "/careers"},
    {"label": "Bundles", "route": "/bundles"},
    {"label": "AI Coach (Masar)", "route": "/ai-coach"},
    {"label": "Verify Certificate", "route": "/certificates/verify/:certificate_id"}
  ],
  "brandColors": [
    {"name": "primary-deep-teal", "hsl": "178 70% 13%"},
    {"name": "accent-teal", "hsl": "178 45% 70%"},
    {"name": "success", "hsl": "160 84% 39%"},
    {"name": "warning", "hsl": "38 92% 50%"},
    {"name": "info", "hsl": "217 91% 60%"},
    {"name": "destructive", "hsl": "0 84% 60%"},
    {"name": "background", "hsl": "180 15% 97%"}
  ],
  "brandAssets": [
    "frontend/public/logo-light.svg",
    "frontend/public/logo-dark.svg",
    "frontend/public/favicon.svg",
    "frontend/src/components/MasarCharacterFull.tsx",
    "frontend/src/components/MasarIcon.tsx"
  ],
  "navigation": [
    "Home", "Solutions", "Courses/Categories", "Bundles", "Simulations",
    "Practice", "Roadmaps (Careers)", "AI Coach (Masar)", "Leaderboard", "About", "FAQ", "Contact"
  ],
  "userRoles": ["Visitor", "Learner", "Admin/Staff"],
  "integrations": [
    "AWS Bedrock (AI)", "PostgreSQL", "Redis + django-rq", "AWS S3 (django-storages/boto3)",
    "Brevo email (django-anymail)", "Payments: Manual (live) + Stripe/Paymob/Fawry (stubs)",
    "AWS Cognito (views present)", "Nginx + Gunicorn (systemd)"
  ],
  "productFamilyNote": "This repository contains ONLY the USAM Education product. Career/Jobs, Freelancing, and Kids products are NOT in this codebase."
}
```

---

## 18. FILE MAP (most important paths)

**Frontend**
- App/router: `frontend/src/App.tsx`
- Entry: `frontend/src/main.tsx`
- Pages: `frontend/src/pages/*` (Landing, CourseCatalog, CoursePlayer, Practice, Solutions, Login, AICoach, Dashboard, MyLearning, CareerPaths, Simulations*, Admin*, …)
- Components: `frontend/src/components/*` (Navbar, Footer, SolutionsMenu, MasarCompanion, CardVisualElement, CodeSandbox, AIWorkspace, GlobalSearch, ProtectedRoute, SEO)
- UI primitives: `frontend/src/components/ui/*`
- Design tokens: `frontend/src/index.css`, `frontend/tailwind.config.ts`
- API client: `frontend/src/api/index.ts`, `frontend/src/api/client.ts`, `frontend/src/api/admin.ts`
- i18n: `frontend/src/i18n/{index.ts,en.json,ar.json}`
- Masar character: `frontend/src/components/MasarCharacterFull.tsx`, `MasarIcon.tsx`
- Simulation machine: `frontend/src/machines/simulationMachine.ts`
- Public assets: `frontend/public/*`

**Backend**
- Settings: `backend/config/settings/{base,dev,production}.py`
- URLs: `backend/config/urls.py`
- Apps: `backend/api/{users,core,courses,careers,gamification,ai_coach,ai_workspace,onboarding,admin_ai,translation,notifications,analytics,marketing,simulations,bundles,knowledge,sandbox,payments,practice}`
- AI service: `backend/services/ai_service.py`, `backend/services/course_generator.py`, `backend/services/gamification_service.py`
- Arabic engine: `backend/api/core/engines/arabic_engine.py`, `backend/services/arabic_quality_gate.py`
- Engine registry/setup: `backend/api/core/engines/setup.py`
- Sitemaps/SEO: `backend/sitemaps.py`

**Config / deploy**
- systemd unit: `eusam-backend.service`
- Docker: `docker-compose.yml`
- CI: `.github/workflows/ci.yml`
- Packaging: `backend/pyproject.toml`
- Agent guide: `AGENTS.md`
- Prior audits: `AUDIT_2026-09/*.md`

---

### FINAL NOTES / LIMITATIONS
- This audit reflects the code as committed on branch `main` at review time. It is **read-only**; no code was changed to produce it.
- The single most important correction for whoever builds the Master Page: **this repo = USAM Education only.** Present it as one product in the ecosystem and deep-link into its real routes above. Treat Jobs/Freelancing/Kids as separate, not-yet-built products.
- I did not perform a live, click-every-route QA or console-error capture in this pass; a runtime QA sweep is recommended before launch.
