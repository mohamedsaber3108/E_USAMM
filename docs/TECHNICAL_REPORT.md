# E-USAM Technical Report

E-USAM is a bilingual (English and Arabic) learning platform. It combines courses, hands-on practice, career simulations, an AI coach and a full admin console. This report covers the whole platform as it exists in the code today, from the first build to the latest release: what is built and running in production, how it is built, and what comes next. Every number in it was counted from the code repository, and the System Inventory section shows how each one was counted.

## Executive Summary

E-USAM helps learners in the Arabic-speaking world build job skills. A learner picks a course, works through short lessons ("cards"), practises, runs realistic job simulations, earns badges and certificates, and gets guidance from an AI coach called Masar. Staff run the platform from a built-in admin console.

What exists today, all running in production:

- **A full learning product.** Course catalogue, course player, bundles, assessments, certificates with public verification, career roadmaps, learning paths, simulations, a practice area, gamification (XP, badges, streaks, challenges, leaderboard) and a knowledge library.
- **Two languages, right to left included.** The interface, content fields and legal pages work in English and Arabic.
- **An admin console.** 20 admin screens cover users, courses, bundles, pricing, finance, certificates, notifications, learning paths, roadmaps, knowledge, system health, backups, integrations, feature switches and an audit log. An admin AI assistant is available in a read-only mode.
- **Security work done in public view.** Rate limits, origin checks, signed webhooks, role checks on every admin route, staff session limits, one-time refresh tokens and a route-by-route probe test.
- **Careful delivery.** 76 merged pull requests, 824 commits, 1,291 automated tests (1,061 backend, 230 frontend), and a rule that nothing merges without a green check and a review. Anything that touches users, admin, money or data also needs three independent judges.
- **Money is built but not switched on.** The payments layer (orders, ledger, refunds, reconciliation, four provider adapters, currency display) is in the product. No card provider is live. This is deliberate.

The latest main version was deployed and verified in production: the health check reports healthy, with database and cache connected.

The main gaps are listed in the Roadmap and in Technical Risks & Debt. The largest are role-based admin permissions beyond today's staff checks, a separate staging environment, automatic enforcement of the module switches, and the diploma and course-creation engine, which the owner has put on hold.

## System Inventory

Counts below were taken from the code at the version that is live in production. Each row says how it was counted, so a reviewer can repeat it.

| Item | Count | How counted |
|---|---|---|
| Deployable applications | 3 | One React web app, one Django API, one background worker (the worker runs the same backend image) |
| Backend apps (modules) | 20 | Folders under the backend API folder that hold models, views and routes |
| Frontend screens (page files) | 70 | Page files that are not tests: 50 learner, public and sign-in screens and 20 admin screens |
| Frontend routes | 74 | Route entries with a path in the app router, including one catch-all "not found" |
| API routes | 182 explicit, 66 registered viewsets, 161 custom actions | Route lines in the 19 app route files (152) and the project route file (30); viewset registrations; custom actions on viewsets |
| API view classes | 189 | Classes built on the REST framework view and viewset base classes |
| Data models (tables) | 132 | Model classes in the 19 apps that hold models |
| Database migrations | 97 | Migration files in the migration folders |
| Service modules | 35 | Files in the shared services folder |
| Core engine modules | 15 | Files in the core engines folder (events, permissions, localisation, certificates, notifications and others) |
| Request middleware | 13 in the chain, 4 custom files | Entries in the middleware list (2 custom ones sit in the request chain: origin check and rate limit); custom files in the middleware folder (request logging is added only in development settings; a streak-update file exists but is not in the chain) |
| Integrations | 11 | Outside services wired in code: 4 in use (AI models, sign-in, email, exchange rates), 2 social sign-in providers, 4 payment gateways (off), 1 keyed Career API for a sister product |
| Background job functions | 34 | Task functions in 5 task modules plus one email task |
| Scheduled tasks | 8 | Entries in the cron schedule list in the settings |
| Management commands | 142 | Command files: 104 content seeders and 38 repair, audit, import and report commands |
| Automated CI jobs | 3 | Jobs in the pipeline file: backend tests, migration check, frontend tests |
| Automated CI checks | 5 | Migrate, backend tests, migration drift check, frontend tests, TypeScript type check |
| Test files | 111 | 70 backend and 41 frontend |
| Test cases | 1,291 | 1,061 backend test functions and 230 frontend test cases, found by name pattern |
| Languages | 2 | English and Arabic; 1,543 English and 1,555 Arabic text keys |
| Release scripts | 4 | Deploy, rollback, content seeding and production verification scripts |

## Product Overview

### Problem

Learners in Egypt and the wider region face three gaps:

1. Good course material is often only in English, or machine-translated badly.
2. Courses teach theory but give no safe place to practise a real job.
3. Learners get little guidance on what to learn next for the career they want.

Organisations that train people also lack one place to manage courses, prices, learners and reports.

### Solution

E-USAM puts learning, practice, career guidance and administration in one platform:

- Short card-based lessons in English and Arabic, with right-to-left layout.
- Job simulations where the learner makes decisions in a realistic scenario and gets feedback.
- A practice area with problems and a code runner (limited to staff for now).
- Masar, an AI coach that suggests courses and paths. It never enrols a learner by itself.
- Career roadmaps and learning paths that turn a goal into an ordered list of courses.
- An admin console with audit trail, backups view, health view and feature switches.

### Target users

| User | What they do |
|---|---|
| Learner | Browses, enrols, studies, practises, earns certificates |
| Career changer | Uses roadmaps, simulations and the AI coach to choose a path |
| Staff / administrator | Manages courses, prices, users and content, and watches platform health |
| Employer or outside service | Reads course and enrolment data through a keyed, read-only Career API |
| Visitor | Reads public course pages, checks a certificate code, reads legal pages |

### Main user journeys

1. **Visitor to learner.** Land on the home page, browse courses or bundles, register (email or Google or GitHub), verify email, finish onboarding questions, receive a suggested path.
2. **Learning.** Open a course, study cards in order or freely (the course's learning mode decides), take the assessment, receive a certificate with a verification code.
3. **Practice.** Open a simulation or practice problem, answer, receive feedback and XP.
4. **Guidance.** Ask Masar a question, see suggestions, pick a career roadmap.
5. **Admin.** Sign in, open the admin console, change a course status or a price, review users, read the audit log, check health and backups.

## Feature Catalog

### Accounts and sign-in

| Feature | What it does | Value |
|---|---|---|
| Email registration and login | Sign-up, login, logout, password reset | Basic access, with rate limits against guessing |
| Cognito sign-in flow | Register, verify email, resend code, login, MFA verify, forgot and reset password | Managed identity with multi-factor support in the flow |
| Google and GitHub login | Social sign-in endpoints | Faster sign-up |
| Staff sessions | Staff sessions end 12 hours after sign-in, whatever the refresh activity | Limits damage from a stolen session |
| Sign out everywhere | Learner can end all their sessions; an admin can end a user's sessions (audited) | Account recovery and safety |
| One-time refresh tokens | A refresh token works once; the old one is blacklisted on rotation | A stolen token stops working after the next refresh |
| User profile | Profile page, address, personalisation fields for Masar | Personal experience |

### Courses and learning

| Feature | What it does | Value |
|---|---|---|
| Course catalogue | Domains, categories, search, sort, course cards with price and level | Easy discovery |
| Course detail and player | Lessons, modules and cards with progress tracking | Core learning experience |
| Learning modes | A course can be guided (cards open in order) or free; staff can switch the mode; the player tells the learner when the mode changes | Fits both beginner and expert learners |
| Continue where you stopped | A card on the home screen resumes the last course | Fewer drop-offs |
| Assessments | Per-course assessment: start, submit, results, generate questions | Proves learning |
| Certificates | Templates, issue, download, public verification page by code | Credential with trust |
| Reviews | Learners rate and review courses | Social proof |
| Bundles | Groups of courses sold or enrolled together, with promotion codes and landing display | Higher value offers |
| SEO course pages | Server-rendered course pages, RSS feed, JSON-LD data, sitemap | Search visibility |
| Course requests | Learners can request a course | Demand signal |
| Pricing ladder | Course prices come from a fixed list of whole-EGP price points; display in EGP, USD, SAR, AED | Clear, consistent prices |

### Practice and simulations

| Feature | What it does | Value |
|---|---|---|
| Simulations | Templates, phases, tasks, sessions, results, feedback, versions | Safe rehearsal of a real job |
| Dynamic simulations | AI-assisted scenarios played in a session | Fresh scenarios |
| Career journeys and sequences | Ordered simulations that form a journey | Clear career progression |
| Recommendations | Suggests next simulations with reasons | Guided next step |
| Practice problems | Problem list, detail, submit, history; a practice standard that marks replies without a score as "unevaluated" | Honest scoring |
| Code runner | Runs Python and JavaScript with a time limit and output limit; limited to staff by default | Safe while isolation is not yet in place |

### AI coach (Masar)

| Feature | What it does | Value |
|---|---|---|
| Coach chat | Conversation with server-saved history and a clear "unavailable" state | Continuity |
| Suggestions | Course suggestions that never enrol the learner automatically | Learner stays in control |
| Tutor help and workspace | Per-card chat, hint, evaluate and history | Help at the point of need |
| Insights and nudges | Study patterns, smart nudges | Retention |
| Privacy | Personal data is masked before text goes to the AI provider | Data protection |
| Cost control | Daily AI cost cap and a health probe with a daily limit | Predictable spend |

### Careers and paths

| Feature | What it does | Value |
|---|---|---|
| Career goals and roadmaps | Goals, roadmaps, stages and milestones, with admin editing | Turns a goal into steps |
| Learning paths | Ordered course lists, onboarding path from questions | Personalised start |
| My path | A learner's own path page | Progress at a glance |
| Career API | Read-only, keyed and rate-limited course and enrolment lookup for an outside service | Lets a sister product reuse course data |

### Gamification

| Feature | What it does | Value |
|---|---|---|
| XP | XP transactions, with protection against double awards | Fair rewards |
| Badges | Badge catalogue with rarity | Motivation |
| Challenges | Personal and global challenges with participants | Community energy |
| Streak and weekly goal | Daily streak and weekly goal widgets | Habit building |
| Leaderboard | Public ranking | Competition |

### Knowledge, translation and legal

| Feature | What it does | Value |
|---|---|---|
| Knowledge library | Sources, tags, collections, citations, quality standards, concepts and relationships, source licence | Trustworthy, traceable content |
| Translation tools | Glossary, course and bulk translation, terminology and Arabic quality gates | Good Arabic, not word-for-word |
| Legal centre | Policies with versions, acceptance record, consent purposes, cookie categories and preferences, processors list | Compliance |
| Privacy centre | Privacy requests with an event trail | Data subject rights |
| Cookie consent banner | Stores the visitor's choice | Compliance |

### Onboarding and experience

| Feature | What it does | Value |
|---|---|---|
| Onboarding questions and tour | Questions, path, a configurable product tour | Faster first success |
| Landing page | A short, skippable intro and animated sections | Strong first impression |
| Motion system | Shared motion settings, page transitions, reduced-motion support | Polish with accessibility |
| Accessibility | Skip link in both languages, focus moves to the main area after a page change, labelled live regions | Usable with keyboard and screen readers |
| Right-to-left support | Logical CSS, bidirectional text handling | Real Arabic experience |
| Self-hosted fonts and official logo | Fonts and brand image come from the platform itself | Speed and privacy |
| Installable app prompt | Progressive web app prompt | Mobile convenience |
| Global search and command palette | Site-wide search; Ctrl+K palette in the admin console | Speed for staff |

### Payments (built, not switched on)

| Feature | What it does | Value |
|---|---|---|
| Orders and checkout | Order creation, line items, currency validation | Foundation for selling |
| Ledger and transactions | Double-entry style ledger entries and transaction records | Auditable money trail |
| Refunds and reconciliation | Refund workflow and reconciliation records | Finance control |
| Webhooks | Provider events checked by signature before anything is written; repeat events ignored | Safe automation |
| Provider adapters | Manual (offline, staff confirms), Stripe, Paymob, Fawry, a bank gateway | Choice once the owner picks a provider |
| Plans and subscriptions | Data model for plans and subscriptions | Ready for recurring revenue |
| Exchange rates | Admin-managed rates with a stale-rate fallback, optional sync from a public rate source | Correct display prices |
| Finance console | Overview, transactions, refunds, reconciliation, finance permissions | Staff finance view |

No card provider is configured in production. Learners cannot pay by card today.

### Admin console

| Screen | What it does |
|---|---|
| Dashboard and analytics | Platform totals, user growth, course performance, leaderboard analytics |
| Users | List, detail, timeline, notes, time-limited feature grants, access control, revoke sessions |
| Courses | List including drafts, publish and archive, learning mode, Archived badge |
| Bundles and certificates | Manage bundles, promotions, certificate templates |
| Pricing | Validated price edits, bulk edits, summary, exchange rates, USD surcharge setting; all audited |
| Finance | Overview, transactions, refunds, reconciliation |
| Notifications and learning paths | Send notices, manage paths and roadmaps |
| Knowledge and content standards | Manage sources and quality rules |
| Simulation generator | Create simulations with a preview-then-confirm step |
| Challenges | Manage global challenges |
| System health | Fixed, safe error text for each check |
| Backups | Shows recorded backups |
| Integrations | Shows which outside services are configured, by name only |
| Feature switches | A list of 11 modules with on/off and a reason |
| Audit log | Searchable record of admin actions |
| Admin AI assistant | Read-only chat: list courses, analytics, weak-course analysis, course quality report, previews of a course, bundle or roadmap; kill switch; every tool argument is checked |
| Command palette | Ctrl+K to jump anywhere |
| Monthly report | A generated platform report |

### Every screen, by area

The router has 74 routes. Several routes share one screen, and one showcase page file is not linked into the router.

| Area | Screens |
|---|---|
| Public and marketing | Landing page; About; Contact; FAQ; Features; Pricing; Solutions overview plus three audience pages (individuals, business, government); Legal centre (index and one page per policy); "Not found" page |
| Accounts and sign-in | Login; Register; Verify email; Forgot password; Reset password; Multi-factor verify; Onboarding questions; Profile and profile edit; Privacy centre |
| Learning | Learner dashboard; My learning; Categories; Course catalogue; Course detail; Course player; Course assessment; Checkout; Bundles list and bundle detail; Certificates list; Public certificate verification; Learning analytics; Knowledge library |
| Careers and paths | Career paths; Roadmap detail; My career path; Learning paths |
| Simulations and practice | Simulation list; Simulation detail; Simulation player; Dynamic simulation player; Simulation result; Simulation history; Career journey; Practice area |
| Engagement | AI coach; Leaderboard; Challenges; Badges; Notifications |
| Admin console (20) | Dashboard; Users; Courses; Bundles; Certificates; Notifications; Learning paths; Roadmaps; Knowledge; Challenges; Simulation generator; Content standards; Leaderboard analytics; Finance; Pricing; System health; Backups; Integrations; Feature switches; Audit log |

### Roles and what each can do

| Role | Can do |
|---|---|
| Visitor (not signed in) | Read public pages, the catalogue, course and bundle pages, the leaderboard, badges and legal pages; verify a certificate code |
| Learner (signed in) | Everything above plus enrol, study, take assessments, run simulations and practice, earn XP, badges and certificates, manage profile, privacy requests and sessions |
| Staff | Open the 20 admin screens; write actions are checked again on the server; the code runner is limited to staff |
| Superuser | Staff rights plus the actions the server reserves for superusers; the exact split is enforced in server code and covered by a route permission matrix test |
| Finance permission holder | Finance console actions, granted separately from staff status |
| Outside service with a key | Read-only course and enrolment lookup through the Career API |

### Frontend design and behaviour

- **Components.** 118 component files: 49 base building blocks (dialogs, tables, tabs, forms, menus and more), the rest built for the product (course cards, the player, simulation screens in 6 interaction styles (analysis, communication, dashboard, narrative, prioritisation, workspace), admin shell, Masar character, tour engine, widgets).
- **State.** Server data is cached with React Query. Six shared contexts hold sign-in, theme, currency, cookie consent, achievements and the product tour. Simulations run on an explicit state machine. Nine small hooks cover swipe, nudges, tour, sorting and similar needs.
- **Responsive design.** Mobile styles, a swipe hook, a mobile-detection hook and an installable app with an offline page and a service worker.
- **Localisation.** English and Arabic with 1,543 and 1,555 text keys. Direction switches to right-to-left, layouts use logical CSS, and prices and dates follow the chosen language.
- **Design system.** Shared colour, spacing and motion tokens, light and dark themes, an official logo component, self-hosted fonts and a loading-skeleton set.

### Background work, notifications and files

| Area | What exists |
|---|---|
| Background jobs | 34 task functions in 5 modules plus one email task, run by a worker through the Redis queue: AI work (assessment scoring, path generation, assignment evaluation, quiz variants), analytics (course and user statistics, platform metrics, weekly report, activity tracking), course generation (generate, publish, batch), gamification (XP, badges, daily challenges, streaks, challenge checks) and notifications (digest, reminders, re-engagement, completion email, new course announcement) |
| Scheduled tasks | 8 entries: daily course expansion, daily auto-publish of quality courses, platform metrics every 4 hours, weekly analytics report, daily streak warnings, weekly digest, daily re-engagement scan, and an AI health probe every 5 minutes. They are defined in code; whether the host scheduler runs each one is not recorded in the repository |
| In-app notifications | A notification centre with 7 types (course, achievement, reminder, system, social, streak, promotion) and per-user preferences |
| Email | Sent through the managed email service. Five email types are logged (notification, digest, promotional, transactional, re-engagement) with seven delivery states from pending to failed. An email log table keeps the trail |
| SMS and push | No SMS provider is wired. The service worker has a push handler, but the backend has no push sender, so push is not in use |
| Files and media | Image and file fields for course thumbnails, covers, media, certificate backgrounds, logos, signatures and generated certificate PDFs; static files are served by the web server; certificates carry a QR code |

## Development Journey

The build ran in five phases. The phases follow the pull request history on main (76 merged pull requests, 824 commits).

**Phase 1: Foundation.** An earlier team built the base: Django and React project, courses and cards, AI coach, dark mode, legal and privacy completion, the EGP-based payment foundation, and a neutral user experience. Seven pull requests from that team are merged.

**Phase 2: Core Product.** The platform grew into 20 backend apps: careers, gamification, simulations, bundles, knowledge, translation, onboarding, sandbox, practice, legal and admin AI. Most of the data model was shaped in this phase.

**Phase 3: Expansion.** Course cards and sorting, SEO pages, a Career API for a sister product, AI cost cap, AI personal-data masking, server-side coach history, admin AI previews, and the admin pages for backups, integrations and feature switches.

**Phase 4: Hardening.** A long run of security and quality pull requests: sandbox limited to staff, bundle enrolment needing payment, public routes reviewed, admin permission gaps closed, personal bundle privacy, auth rate limits, admin privilege escalation closed, bad input returning clean errors instead of crashes, webhook signature checked first, origin check, promo redemption fix, route permission matrix tests, and user and auth tests. Later rounds added public write endpoint throttles, staff session limits, one-time refresh tokens, tool-argument checks for the admin AI and a probe test that visits every route.

**Phase 5: Production.** The admin shell with grouped menu and environment bar, command palette, audit log viewer, guarded deploy and rollback scripts, official logo, self-hosted fonts, motion tokens, page transitions, a skippable landing intro, guided learning mode, "continue where you stopped", admin user timeline and notes, the practice standard and a deployment that was checked live.

## Enhancements & Changes

### UX

- Official logo on every page; self-hosted fonts.
- Motion tokens, page transitions, and loops that stop under reduced motion.
- Skippable landing intro; skip link and focus move after navigation, in English and Arabic.
- Logical CSS so Arabic layouts mirror correctly; bidirectional email display in admin.
- Course cards and sort control; "continue where you stopped" card; Back navigation fix.
- Learning mode change notice in the player; Archived badge in admin courses.
- Admin shell with grouped menu, environment bar and command palette.

### Performance

- Every page is loaded on demand (lazy loading); the build splits code per page.
- Health check is exempt from request throttling so the container check never reports a false failure.
- Admin feature-flag race condition fixed; exchange rates are cached for a short time.
- Image optimisation component and one-year static file caching.

### Security

- Origin check for cookie-authenticated writes (log, enforce or off).
- Client-IP based throttles behind a trusted proxy setting; contact form limits.
- Webhook signature checked before any write; promo redeem fixed; bundle enrolment requires payment.
- Admin escalation closed; permission gaps closed; admin tool arguments validated; CSRF on admin chat.
- Staff sessions end after 12 hours; refresh tokens rotate and work once; sign out everywhere.
- Health errors show fixed text, never internal details.

### Data

- Course prices restricted to a whole-EGP price list, with a database validation migration.
- XP transactions made idempotent.
- Order money backfilled into minor units with a ledger.
- Admin user notes and time-limited feature grants stored with audit.
- Practice standard migration adds fields so unscored replies are marked unevaluated.

### Integrations

- Read-only Career API with its own key and rate limits.
- AI health probe with a daily call cap.
- Exchange-rate sync from a public rate source.
- Provider adapters for four payment gateways (not switched on).

### Operations

- Guarded deploy script (dry run by default, host check, backup-age check, fast-forward only, health check) and a code-only rollback script.
- Worker runs under the same package tool as the app; health check fixed.
- Closeout checklist and remaining-work register kept in the repository.

## Architecture

The platform has a React single-page frontend, a Django REST backend, a PostgreSQL database, a Redis cache and queue, a background worker, and managed AWS services for AI, sign-in and email.

```mermaid
flowchart LR
  U[Learner or admin browser] --> P[Reverse proxy and TLS]
  P --> F[Static React app]
  P --> B[Django REST API]
  B --> D[(PostgreSQL)]
  B --> R[(Redis cache and queue)]
  R --> W[Background worker]
  W --> D
  B --> AI[AI model service]
  B --> ID[Managed sign-in service]
  B --> M[Email service]
  B --> FX[Public exchange-rate source]
  CAPI[Sister product] -->|keyed read-only| B
```

How the parts connect:

- The browser loads the built React app as static files. The app calls the API under one path prefix.
- The proxy handles HTTPS and sends API calls to the backend container.
- The backend is organised as 20 apps (courses, simulations, payments, legal and so on) plus a shared services layer of 35 modules and a core layer of 14 engine modules (events, permissions, localisation, certificates and others).
- Custom middleware handles the origin check and rate limits on every request.
- Slow work (AI generation, notifications, analytics, gamification) goes to five background task modules, run by a worker through the Redis queue.
- Sensitive operations write to an audit trail.
- Request flow: browser -> proxy -> API middleware (security headers, language, origin check, CSRF, sign-in, rate limit) -> view -> service module -> database or cache. Long work leaves the request through the queue.

### API groups

Counts are explicit route lines and registered viewsets in each app's route file. A registered viewset expands to list, detail and custom action routes.

| Group (backend app) | Explicit routes | Viewsets | What it serves |
|---|---|---|---|
| Courses | 42 | 7 | Catalogue, course detail, cards, enrolment, assessments, certificates, bundles' course side, pricing, learning mode, Career API, SEO |
| Users and sign-in | 17 | 1 | Register, login, logout, refresh, Cognito flow, social sign-in, profile, sessions |
| Admin AI and operations | 18 | 0 | Admin assistant, users, health, backups, integrations, feature switches, audit log, reports |
| Legal and privacy | 11 | 0 | Policies, acceptance, consent, cookies, privacy requests, processors |
| Payments | 10 | 2 | Orders, webhooks, ledger and refund views, exchange rates, finance console |
| AI coach | 8 | 5 | Coach chat, history, suggestions, insights, nudges |
| Gamification | 7 | 7 | XP, badges, challenges, streaks, leaderboard |
| Onboarding | 6 | 4 | Questions, tour, paths |
| Simulations | 6 | 12 | Templates, sessions, results, dynamic play, journeys, risk mitigation |
| Marketing | 5 | 0 | Landing content, welcome messages |
| AI workspace | 4 | 0 | Per-card tutor chat, hints, evaluation |
| Analytics | 4 | 3 | Learning analytics, platform analytics |
| Practice | 4 | 0 | Problems, submissions, history |
| Translation | 4 | 1 | Glossary, translation tools |
| Sandbox | 2 | 0 | Code runner |
| Bundles | 1 | 5 | Bundles, promotions |
| Careers | 1 | 7 | Goals, roadmaps, stages, milestones |
| Knowledge | 1 | 8 | Sources, tags, collections, citations |
| Notifications | 1 | 4 | Notifications, preferences, email log |
| Project route file | 30 | 0 | Health check, admin site, schema, and includes of the groups above |

## Technology Stack

| Technology | Why it fits |
|---|---|
| Python 3.12, Django 5.2, Django REST framework | Mature, secure by default, fast to build admin-heavy products |
| PostgreSQL 15 | Reliable relational data for money, users and courses |
| Redis 7, django-rq | Cache, throttling counters and a simple job queue |
| JWT in secure HTTP-only cookies (SimpleJWT, dj-rest-auth, allauth) | Tokens are not readable by page scripts |
| AWS Cognito, SES, Bedrock | Managed sign-in, email and AI models, so the team does not run them |
| React 18, TypeScript, Vite | Fast builds and typed code |
| Tailwind CSS, Radix UI, shadcn-style components | Consistent, accessible building blocks |
| React Query, Zustand, XState | Server data caching, light state, explicit state machines for simulations |
| Framer Motion | Motion with reduced-motion support |
| i18next | English and Arabic with direction switching |
| Recharts, React Flow | Charts and roadmap diagrams |
| Monaco editor | Code editing in the practice area |
| Vitest, Testing Library | Frontend tests |
| Django test runner | Backend tests |
| Docker, Docker Compose | Same container image everywhere |
| uv | Fast, locked Python dependencies |
| gunicorn, WhiteNoise | Production web server and static files |
| ReportLab, qrcode | Certificates with QR verification |
| drf-spectacular | API schema, available to staff only |

## Infrastructure & Deployment

- **Hosting model.** A single Linux virtual machine on a major cloud provider. A reverse proxy terminates HTTPS, serves the built frontend as static files and forwards API calls.
- **Containers.** Four long-running services run as containers: the web backend, a background worker, the database and the cache. Each has a restart policy. The backend and database have health checks.
- **Frontend.** Built with Vite on the server and copied into the proxy's static folder. A copy of the previous build is kept for rollback.
- **Process management.** The container runtime restarts services. The repository also holds a guarded deploy and rollback script pair written for a service-manager setup.
- **Environments.** One production environment. There is no separate staging environment yet (see Roadmap).
- **CI/CD.** A pipeline definition in the repository runs on every change to main and every pull request, with 3 jobs: (1) backend tests, which starts a PostgreSQL 15 and a Redis 7 service, installs dependencies, applies migrations, runs the full backend test suite and checks that no model change is missing a migration; (2) a migration check on a separate database; (3) frontend tests, which install dependencies, run the test suite and run the TypeScript type check. Because hosted pipeline runs have not been reliable on the owner account, the team uses a local gate: tests and checks run before review. Releases are manual and run by the owner from a written sheet.
- **Release process.** Each release has a sheet with: take a backup first, check for runtime version changes, list migrations, update code by fast-forward only, build, restart, run live checks, and an undo block that returns to the tagged previous version.
- **Backups.** A database dump is taken before each release. The admin console shows recorded backups, and the deploy script refuses to run if the newest recorded backup is too old.
- **Rollback.** Code rollback is a script that checks out the earlier version and rebuilds. Migrations are never reversed automatically; the script warns about this and prints how to check.
- **Monitoring.** A public health endpoint reports status, database and cache. The admin console has a system health page, an AI health probe with a daily call cap, and a monthly report. There is no external alerting service yet.
- **Reverse proxy and TLS.** A proxy configuration file is kept in the repository. It terminates HTTPS, serves the built frontend and passes the real client address to the backend, which trusts it only from the proxy.
- **Logging.** The backend writes application logs to the container output. A request-logging layer is added in development settings only.
- **Security scanning.** No scanner runs inside the pipeline. A frontend package audit and a full-history scan for key-like text were run by hand and are recorded under Technical Risks & Debt.
- **Safety nets.** A safety tag marks the version before the closeout work so it can be restored.

## Data Model Overview

The platform has 132 model classes in the 20 apps. The main groups:

| Group | Main entities |
|---|---|
| Users | User, profile, address, session-valid-after marker |
| Courses | Domain, category, course, module, lesson, card, enrolment, card progress, review, media, certificate and template, bundle, assessment, question, attempt, course request |
| Simulations | Domain specialisation, AI config, template, phase, task, world, session, result, career journey, journey simulation, sequence, user journey, recommendation, version, feedback |
| Practice | Practice problem, practice attempt |
| Gamification | Badge, user badge, XP transaction, challenge, user challenge, global challenge, participant, daily streak, weekly goal |
| Careers | Career goal, roadmap, stage, milestone, user skill profile, job posting |
| Knowledge | Source, tag, collection, citation, quality standard, audit, concept, concept relationship, course concept map |
| Payments | Order, transaction, webhook event, ledger entry, refund, reconciliation record, plan, subscription, finance permission, exchange rate, pricing settings |
| Legal | Policy, policy version, acceptance, consent purpose and record, cookie category, definition and consent, privacy request and events, processor, retention rule, legal audit log |
| AI and admin | Coach session, insights, nudges, study sessions, learning patterns, AI usage per day, backup record, feature flag, user notes and grants, audit log |
| Platform | Platform settings, onboarding steps and tours, notifications and email logs, marketing content, translation glossary |

Key relationships:

- A **user** enrols in a **course**; a course has **modules, lessons and cards**; card progress is stored per user and card.
- A **bundle** groups courses; an **order** points to a course or bundle and owns **transactions, ledger entries and refunds**.
- A **career roadmap** has stages and milestones that point to courses.
- A **simulation session** belongs to a user and a template and produces a result.
- A **policy** has versions; a user accepts a version.
- Admin actions write **audit** rows.

The database holds 97 migrations across 19 apps. By app: courses 21, simulations 10, users 9, payments 8, knowledge 6, onboarding 6, admin AI 5, gamification 5, legal 5, careers 4, AI coach 3, core 3, practice 3, bundles 2, notifications 2, translation 2, AI workspace 1, analytics 1, marketing 1. The sandbox app has no tables.

**Caching and storage.** Redis serves as the cache (rate-limit counters, exchange rates and short-lived results) and as the job queue. PostgreSQL holds all records. Uploaded and generated files (images, media, certificate PDFs) go through Django's file storage. OWNER: check where production media files are stored (the repository sets a media folder only for development).

**Seed data.** 104 seed commands load courses, simulations, career journeys, badges, marketing text and terminology. They are re-runnable content loaders, not part of the schema.

## Integrations & Third-party Services

| Service | Use | State |
|---|---|---|
| AWS Bedrock | AI coach, simulation feedback, course drafting | In use |
| AWS Cognito | Sign-in, verification, password reset, MFA flow | In use |
| AWS SES | Transactional email | In use |
| Google and GitHub | Social sign-in | Built |
| Public exchange-rate source | Display-price conversion, with manual rates as fallback | In use |
| Stripe, Paymob, Fawry, a bank gateway | Card and local payments | Built, not switched on |
| Career API consumer | A sister product reads course and enrolment data | Built, key-protected |
| Redis | Cache, throttling, job queue | In use |
| Object storage and email-provider libraries | Declared as dependencies for media and email | Available |

**How the parts are wired.** The browser app talks only to the backend API, using cookie-based tokens. The backend calls the AI model service, the sign-in service and the email service with server-side credentials that never reach the browser. Payment providers call the backend through signed webhooks (built, not switched on). The sister product calls the Career API with a key. The worker reads jobs from Redis and writes to PostgreSQL. No SMS provider is wired.

## Security & Data Protection

- **Authentication.** Tokens live in secure, HTTP-only, same-site cookies. Access tokens last 60 minutes; refresh tokens last 30 days, rotate and work once. Staff sessions end after 12 hours.
- **Roles.** Learner, staff and superuser, plus finance permissions and time-limited feature grants. A route permission matrix test and a probe that calls every route as an anonymous visitor guard against open routes. Admin escalation and permission gaps were closed in review.
- **Input and request safety.** Origin check on cookie-authenticated writes; CSRF protection; throttles per client IP behind a trusted proxy setting; bad input returns a clean 400; contact form fields are length-limited and header injection is blocked.
- **Money.** Webhook signature is checked before any write; events are deduplicated; the ledger records every movement; prices are validated against a fixed price list.
- **AI safety.** Personal data is masked before sending text to the AI provider. The admin AI is read-only through an allow-list, has a kill switch and validates every argument the model proposes.
- **Code runner.** Limited to staff by default because it runs without operating-system isolation (see Risks).
- **Data handling.** Legal policies are versioned; consent, cookie choices and privacy requests are recorded. Health and error responses never show internal details.
- **Transport.** HTTPS redirect, HSTS with preload, secure cookies, no-sniff and frame denial headers, strict CORS list in production.
- **Secrets.** Secrets come from environment variables only; the repository holds example files with names, not values. A scan of the full git history was run on paths only and recorded; hits are unverified and need owner follow-up (see Risks).
- **Audit.** Admin actions are written to an audit table with an insert-only test, and a viewer in the admin console.
- **Dependency scanning.** A package audit of the frontend has been run and reported findings that are waiting for triage (see Risks).

## Performance & Scalability

- **Frontend.** Pages and heavy components load on demand. Static files are cached for a long time. Fonts are self-hosted.
- **Backend.** One gunicorn-served app container with Redis caching. Database indexes are defined on busy tables through migrations. Health checks are cheap and unthrottled.
- **Background work.** AI generation and notifications run off the request path through a queue.
- **Cost control.** AI calls have a daily cap and a probe limit; pricing conversions are cached.
- **Scalability.** Today the system runs on one machine. The design allows growth by adding backend replicas behind the proxy, because sessions are cookie-based tokens and state is in PostgreSQL and Redis. This has not been load-tested. Load tests and a staging environment are in the Roadmap.

## Quality & Engineering Practices

- **Tests.** 70 backend test files with 1,061 test functions, and 41 frontend test files with 230 test cases. Together: 111 test files and 1,291 tests. They cover route permissions, auth and sessions, webhooks and money, pricing, learning modes, feature flags, admin tools, PII masking, SEO, motion and reduced motion, and accessibility behaviour.
- **Automated checks.** A migration drift check (no model change without a migration), a frontend type check and the backend and frontend test jobs are defined in the pipeline file and are run locally as the gate. ESLint is configured for the frontend.
- **Code review.** Every change goes through a pull request and a reviewer who reads the whole diff. Review rounds are recorded on the pull request.
- **The gate.** A change merges only with a green check and a review. Anything that touches users, admin, money or data also needs three independent judges (security, engineering and product). Feature flags and payments stay off until the owner decides.
- **Safe change rules.** Branches are updated from main by merge, never by rewriting history; no direct pushes to main; no runtime version bumps without telling the owner first.
- **Documentation.** A closeout checklist, a remaining-work register, a verify-commands sheet, migration policy and a public-endpoints list live in the repository.

## Scale of the Work

| Measure | Count |
|---|---|
| Commits on main | 824 |
| Merged pull requests | 76 (7 from the earlier team, 69 since; 3 of those are documentation-only) |
| Backend apps | 20 |
| Model classes | 132 |
| Database migrations | 97 |
| Backend service modules | 35 |
| Core engine modules | 14 |
| Background task modules | 5 |
| URL routes | 152 in app route files, 30 in the project route file, 66 viewset registrations and 161 custom viewset actions |
| Frontend routes | 74 |
| Frontend page files | 70 (20 of them admin screens) |
| Frontend component files (not tests) | 118 (49 of them base UI building blocks) |
| Test files / tests | 111 / 1,291 |
| Hand-written code lines (Python, TypeScript, TSX; not migrations, backups or docs) | 187,852 |
| Languages | 2, with right-to-left support |

E-USAM is a large build, not a prototype. It has a complete learner product, a full admin console, a money layer with a ledger, a legal and privacy layer, an AI layer with cost and safety controls, and more than a thousand automated tests. The infrastructure is real: containers with health checks, a guarded release process with backup, rollback and live checks, and a review gate that kept security fixes and features moving together.

## Key Facts at a Glance

| Fact | Value |
|---|---|
| Backend apps | 20 |
| Migrations | 97 |
| Frontend routes | 74 |
| Admin screens | 20 |
| Screens (page files) | 70 |
| API routes (explicit / viewsets / custom actions) | 182 / 66 / 161 |
| Data models | 132 |
| Background job functions / scheduled tasks | 34 / 8 |
| CI jobs | 3 |
| Feature-switch modules | 11 |
| Admin console API routes | 18 |
| Languages | English, Arabic (right to left) |
| Display currencies | EGP, USD, SAR, AED (EGP is the stored base) |
| Test files / tests | 111 / 1,291 |
| Merged pull requests | 76 |
| Commits | 824 |
| Payment provider adapters | 4 (plus offline manual), none switched on |
| Production health | Healthy, database and cache connected |
| Payments | Built, off |
| Course-creation engine | On hold |

## Current Status

**Production for the core learning product and admin console. Payments are built and switched off. Some admin and AI modules are partial.**

Honest line: learners can study, practise and earn certificates today; they cannot pay online, module switches are recorded but not yet enforced, and several planned admin modules are not built.

| Area | Status |
|---|---|
| Learning, practice, simulations, gamification, certificates | Production |
| English and Arabic interface | Production (a full Arabic content audit is not recorded as finished) |
| Admin console (20 screens) | Production |
| Admin AI assistant | Production, read-only |
| Payments | Built, not switched on |
| Module feature switches | Partial: stored and shown, not enforced |
| Code runner | Production, staff only |
| Course-creation engine and diplomas | On hold by the owner |

## Roadmap

Planned next steps, taken from the remaining-work register. None of these is part of the production system today.

**Platform and operations**
- Free storage headroom on the production machine.
- A staging environment, a tested backup restore, external monitoring and load tests.
- A CI pipeline that runs reliably, then one local gate as policy.
- Remove old access and keys left from the earlier team.

**Security**
- Idle timeout and session revoke on password reset; MFA setting at the identity provider.
- Triage of the frontend package audit.
- Remaining silent-error clean-up and an AI service split.
- Secret handling and licence register.

**Admin**
- Permission registry and role model with a step-up check for risky actions.
- Enforcement of the module switches and an AI usage board.
- Further admin modules on real data: KPI dashboards, event catalogue, inbox, content management, course versions, instructor module, XP rules, scheduled AI reports.
- Admin AI agent platform beyond read-only.

**Product**
- Notes, bookmarks and favourites in the player.
- Brand tokens, empty states, onboarding tour polish, catalogue filters.
- Practice in every domain; moving Practice fully into Education; rebuilt simulation engine.
- AI coach modes: Socratic guard, path engineer, retention and mastery tracking.
- Organisations (business accounts), instructor role and program types.

**Money (owner decisions)**
- Choose a payment provider and switch payments on; card gateway set-up; price and discount rules.

**On hold**
- Diploma and course-creation engine, until the owner sends product specifications.

**Quality**
- Accessibility scans, browser journey tests, route smoke tests, AI evaluation gate, recovery tests and right-to-left QA.

## Technical Risks & Debt

- **Single machine.** One virtual machine hosts everything. A failure means an outage. Storage headroom on it is low and needs attention.
- **No staging.** Changes are checked locally and then released to production. A staging environment is on the roadmap.
- **Migrations do not roll back.** Rollback restores code only. A bad migration needs a manual fix from the backup.
- **Pipeline reliability.** Hosted pipeline runs have not been dependable on the owner account; a local gate stands in.
- **Code runner isolation.** It runs a subprocess with a time and output limit but no operating-system isolation, so it is staff-only. It needs a container sandbox before opening it to learners.
- **Module switches not enforced.** The switch list records state but features do not read it yet.
- **Type and lint baselines.** The frontend type check and lint have known errors on main from earlier work. They are tracked for burn-down.
- **Dependency findings.** A frontend package audit reported vulnerabilities, including some rated high or critical, that are not yet triaged.
- **Old credential.** A credential was found in old docs and is being rotated.
- **Legacy files.** The repository still holds many historical planning documents and old migration backups that make it harder to navigate.
- **Admin roles.** Admin access relies on staff flags and a few permission groups. A full permission registry is not built.
- **Unverified in the browser.** Some recent visual changes (skip link, Archived badge, right-to-left screens) have only been checked by tests and code review, not by a full browser pass.
- **Payments untested live.** Provider adapters have unit tests but have never processed a real payment.
