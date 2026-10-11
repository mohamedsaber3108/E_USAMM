# USAM Master — Feature Links Catalogue (USAM Education)

> **Purpose.** This document tells the **USAM Master Ecosystem website** how to present and
> deep-link into every major user-facing feature of the **USAM Education** platform
> (this repository). It is generated from the single source of truth
> `frontend/src/lib/featureCatalog.ts`; the machine-readable twin is
> `usam-master-feature-links.json` (same directory).
>
> **Base URL (verified):** `https://edu.usamif.com`
> *Source: `config/settings/production.py` `ALLOWED_HOSTS` + nginx vhost `/etc/nginx/sites-enabled/eusam`.*
>
> **Scope honesty.** This repo is **only** the USAM Education product. The other intended
> ecosystem products (Jobs/Careers marketplace, Freelancing, Kids) are **not** in this
> codebase. Present this as one product and deep-link into the routes below.

---

## How the Master site should link (incl. protected features)

There is **no shared sign-on yet** between the Master site and this platform.

- **Public features** (`access: public`): link **directly** to the `appUrl`. Works logged-out.
- **Protected features** (`access: auth`): link **directly** to the `appUrl` anyway.
  This platform intercepts unauthenticated visitors, sends them to `/login`, preserves the
  intended destination via a **validated** `?redirect=` param, and returns them to the exact
  feature after login.
  - Pattern: `https://edu.usamif.com/login?redirect=<url-encoded-internal-path>`
  - Example: `https://edu.usamif.com/login?redirect=%2Fanalytics`
  - **Safety:** the `?redirect=` value is validated by `frontend/src/lib/safeRedirect.ts` and only
    accepts **internal root-relative paths**. External/protocol-relative URLs are ignored and fall
    back to `/`. The Master site does **not** need to build the redirect itself — the platform adds it.
- **Never** put credentials, tokens, or private user data in URLs.
- **Future:** for a unified cross-product session, add an OIDC identity provider or token hand-off
  (not implemented today — this is a recommendation, not a current capability).

**Verification legend**
- `route-exists` — route declared in `frontend/src/App.tsx`, page component exists; verified by code read + production build. **Not** click-tested in a live browser from the authoring environment.
- `http-200` — returned HTTP 200 from production in this session.
- `browser-tested` — opened/interacted with in a real browser (none claimed unless explicitly tested).

---

## Feature catalogue

Grouped by navigation category (`learn`, `practice`, `guidance`, `progress`, `discover`).

### Learn

| ID | Name (EN / AR) | Overview URL | Direct App URL | Access | Status | Verify |
|---|---|---|---|---|---|---|
| `courses` | Courses / الدورات | `/features#courses` | `/courses` | public | live | route-exists |
| `learning-paths` | Learning Paths / مسارات التعلّم | `/features#learning-paths` | `/learning-paths` | public | live | route-exists |
| `bundles` | Course Bundles / حزم الدورات | `/features#bundles` | `/bundles` | public | **partial** | http-200 |

### Practice

| ID | Name (EN / AR) | Overview URL | Direct App URL | Access | Status | Verify |
|---|---|---|---|---|---|---|
| `practice` | Practice / التدريب | `/features#practice` | `/practice` | public* | live | http-200 |
| `simulations` | Simulations / المحاكاة | `/features#simulations` | `/simulations` | public* | live | http-200 |

### Guidance

| ID | Name (EN / AR) | Overview URL | Direct App URL | Access | Status | Verify |
|---|---|---|---|---|---|---|
| `ai-coach` | Masar — AI Coach / مسار — المدرّب الذكي | `/features#ai-coach` | `/ai-coach` | public | live | route-exists |
| `roadmaps` | Career Roadmaps / خرائط المسار المهني | `/features#roadmaps` | `/careers` | public | live | route-exists |

### Track progress

| ID | Name (EN / AR) | Overview URL | Direct App URL | Access | Status | Verify |
|---|---|---|---|---|---|---|
| `gamification` | XP, Badges & Leaderboard / نقاط الخبرة والشارات | `/features#gamification` | `/leaderboard` | public | live | route-exists |
| `certificates` | Certificates / الشهادات | `/features#certificates` | `/certificates` | public | live | route-exists |
| `analytics` | Learning Analytics / تحليلات التعلّم | `/features#analytics` | `/analytics` | **auth** | live | route-exists |
| `my-learning` | My Learning / تعلّمي | `/features#my-learning` | `/my-learning` | **auth** | live | route-exists |

### Discover

| ID | Name (EN / AR) | Overview URL | Direct App URL | Access | Status | Verify |
|---|---|---|---|---|---|---|
| `knowledge-library` | Knowledge Library / مكتبة المعرفة | `/features#knowledge-library` | `/knowledge` | public | live | route-exists |

\* **public\*** = catalog/browsing is public; the *action* (submit answer / start session) requires sign-in.

> All URLs above are **relative paths**; prepend the base `https://edu.usamif.com`.
> Overview URLs point at the central Explore page (`/features`) with a per-feature anchor,
> so a single page explains every capability and each card deep-links to its app route.

---

## Per-feature detail

### `courses` — Courses
- **Does:** interactive, card-based lessons (knowledge, quiz, action, discussion, power cards).
- **For:** all learners; relevant to individuals, businesses, government.
- **Overview:** `https://edu.usamif.com/features#courses` · **Use:** `https://edu.usamif.com/courses`
- **Access:** public · **Status:** live · **Related:** bundles, roadmaps, certificates

### `practice` — Practice
- **Does:** practice problems (coding/written/conceptual) graded by AI with feedback + XP.
- **Overview:** `/features#practice` · **Use:** `/practice`
- **Access:** public (submit requires sign-in) · **Status:** live
- **Limitation:** submitting for AI evaluation requires sign-in.

### `simulations` — Simulations
- **Does:** guided + AI-driven scenario simulations (XState-based runner).
- **Overview:** `/features#simulations` · **Use:** `/simulations`
- **Access:** public (start requires sign-in) · **Status:** live

### `ai-coach` — Masar (AI Coach)
- **Does:** conversational AI learning companion; recommendations and next steps, EN/AR.
- **Overview:** `/features#ai-coach` · **Use:** `/ai-coach`
- **Access:** public · **Status:** live

### `roadmaps` — Career Roadmaps
- **Does:** structured **learning** roadmaps toward career skills (graph-based).
- **Overview:** `/features#roadmaps` · **Use:** `/careers`
- **Access:** public · **Status:** live
- **Note:** learning roadmaps, **not** a jobs marketplace.

### `learning-paths` — Learning Paths
- **Does:** curated multi-course sequences.
- **Overview:** `/features#learning-paths` · **Use:** `/learning-paths` · **Access:** public · live

### `bundles` — Course Bundles
- **Does:** grouped courses at a bundle price.
- **Overview:** `/features#bundles` · **Use:** `/bundles` · **Access:** public · **Status:** partial
- **Limitation:** online card payment (Stripe/Paymob/Fawry) **not live**; manual/offline settlement only.

### `gamification` — XP, Badges & Leaderboard
- **Does:** XP, badges, streaks, leaderboard, challenges.
- **Overview:** `/features#gamification` · **Use:** `/leaderboard` · **Access:** public · live

### `certificates` — Certificates
- **Does:** verifiable certificates for completed courses.
- **Overview:** `/features#certificates` · **Use:** `/certificates` · **Access:** public · live
- **Deep link (employer trust):** `/certificates/verify/:certificate_id`

### `knowledge-library` — Knowledge Library
- **Does:** evidence sources + citations with authority/licensing.
- **Overview:** `/features#knowledge-library` · **Use:** `/knowledge` · **Access:** public · live

### `analytics` — Learning Analytics *(auth)*
- **Does:** personal activity/performance insights.
- **Overview:** `/features#analytics` · **Use:** `/analytics`
- **Link via:** `https://edu.usamif.com/login?redirect=%2Fanalytics`

### `my-learning` — My Learning *(auth)*
- **Does:** enrolled courses + progress.
- **Overview:** `/features#my-learning` · **Use:** `/my-learning`
- **Link via:** `https://edu.usamif.com/login?redirect=%2Fmy-learning`

---

## Primary entry points for the Master site

- **Product home:** `https://edu.usamif.com/`
- **Explore all features:** `https://edu.usamif.com/features`
- **Sign up:** `https://edu.usamif.com/register`
- **Sign in:** `https://edu.usamif.com/login`
- **Audience landing pages:** `/solutions`, `/solutions/individuals`, `/solutions/business`, `/solutions/government`

## Do NOT surface (admin/internal)
`/admin/*` (all), `/masar` (character demo), `/onboarding`. These are staff-only or internal.

---

## Verification status (this delivery)

- **Build-checked:** TypeScript `tsc --noEmit` clean; i18n JSON valid; production `vite build` succeeds (routes compile, `/features` chunk emitted). All routes in this catalogue are declared in `frontend/src/App.tsx`.
- **HTTP-checked earlier this session:** `/practice`, `/simulations`, `/bundles`, `/solutions`, `/` returned 200 from `https://edu.usamif.com`.
- **NOT browser-tested from the authoring environment:** live click-through of `/features`, dropdowns, post-login return, and RTL/theme rendering were **not** performed here. Recommended before the Master site goes live: open `/features` and 2–3 `auth` deep links in a real browser (logged-out → login → return), on mobile, in Arabic/RTL, and in dark mode.

## Known limitations / blockers
- **Payments:** online gateways are stubs; only manual settlement works (`bundles` marked `partial`).
- **No shared SSO** across USAM products yet (documented hand-off pattern above).
- **Deploy delivery:** frontend changes only appear after `npm run build` **and** `rsync` to `/var/www/eusam/` on the server, plus a service-worker-busting refresh.
