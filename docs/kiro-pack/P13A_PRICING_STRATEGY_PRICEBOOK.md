# P13A — Pricing Strategy & v1 Price Book (USAM Education)

Send with `01_GLOBAL_RULES.md` + `06_MASTERCARD_GATEWAY_INPUTS.md`. This file = business rules + seed data. Implementation of the engine is in `P13B_ENTITLEMENT_ENGINE.md`; the admin control center is in `P13C_ADMIN_PRICING_CONTROL_CENTER.md`; edge cases in `08_PRICING_EDGE_CASES.md`. Order: P13B → P13A (seed) → P13C.

> All prices below are the **initial proposal (v1 price book)**. They are seed data, NOT hard-coded constants. The owner changes every number, feature, quota and package from the admin dashboard. Prices in EGP, VAT treatment to be confirmed by the owner's accountant (default: displayed prices are VAT-inclusive).

## 0. Market basis (Egypt, 2026 references used for positioning)
| Reference | Egypt price | Use in our positioning |
|---|---|---|
| almentor (App Store EG) | 399.99 / month · 799.99 / quarter · 2,399.99 / year | Main Arabic e-learning subscription anchor → our Plus is cheaper, Pro ≈ same with AI + simulations |
| Zedny (launch) | 199 / month (individual, older figure) | Lower bound for Arabic business-skills subscription |
| Coursera Plus (App Store EG) | ≈ 929.99 / month | Premium international anchor |
| ChatGPT Go / Plus (EG, incl. VAT) | 220 / 999.99 per month | Learners compare AI value; our AI is bundled and scoped to learning |
| Netflix EG | 110–270 / month | Everyday-subscription affordability anchor |
| Udemy | localized cheap course prices, frequent sales | Pressure on single-course prices → keep 200–500 with bundles/offers |
| Current code | `COURSE_PRICE_POINTS` = 200…450 EGP | Extend to 200…500 |

Principles: (1) free tier strong enough to attract and prove value; (2) single course 200–500 EGP; (3) subscription priced below almentor for the core tier; (4) AI and simulations are the premium differentiator, metered with fair limits so cost never runs away; (5) annual plans and bundles carry the biggest discounts; (6) students get a verified discount; (7) companies priced per seat, below the cost of one offline training per employee.

## 1. Proposed v1 packages (seed data)

### 1.1 Learner packages
| Feature (key) | Free | Course Purchase (per course) | **USAM Plus** | **USAM Pro** |
|---|---|---|---|---|
| Price | 0 | 200–500 one-time (see §1.2) | **249 / month · 649 / quarter · 1,999 / year** | **449 / month · 1,199 / quarter · 3,599 / year** |
| Free courses (`courses.free`) | ✓ all | ✓ | ✓ | ✓ |
| Paid course preview (`courses.preview`) | first module of every paid course | — | — | — |
| Paid course access (`courses.paid_access`) | ✗ | that course, lifetime | all catalog courses (excl. diplomas & instructor-led) | all catalog courses + 1 diploma track/quarter at 50% off |
| New player, journey, mastery, remediation | ✓ | ✓ | ✓ | ✓ |
| Daily review queue FSRS (`review.daily`) | ✓ 10 items/day | ✓ unlimited for that course | ✓ unlimited | ✓ unlimited |
| Masar AI companion (`ai.masar.messages_per_day`) | 10/day (Guide role, fast model) | 30/day inside the purchased course for 90 days | 50/day (Tutor role) | 150/day (Tutor + Career Coach roles, stronger model share 30%) |
| AI hints & explanations in cards (`ai.hints`) | ✓ (counts toward daily limit) | ✓ | ✓ | ✓ |
| AI grading of short answers/artifacts (`ai.grading_per_month`) | 5 | 30 for that course | 100 | 400 |
| Code labs (Sandpack/Pyodide) (`labs.code`) | ✓ basic | ✓ | ✓ | ✓ + advanced data labs |
| Simulations (`sim.access`) | tutorial scenarios + Daily Challenge | that course's simulations | all packs, easy/standard | all packs, all difficulties, tournaments, cross-domain |
| What-if Lab forecast credits (`sim.forecast_credits_per_run`) | 1 | 3 | 3 | 6 |
| Rewind & branch (`sim.rewind`) | 1/run | ✓ | ✓ | ✓ unlimited |
| AI advisors in simulations (`sim.advisor_consults_per_run`) | 2 | 5 | 6 | 12 |
| Debrief chat (`sim.debrief_chat`) | summary only | ✓ | ✓ | ✓ + downloadable performance report |
| Completion certificate (`cert.completion`) | free courses | ✓ | ✓ | ✓ |
| Simulation-Verified certificate (`cert.sim_verified`) | ✗ | paid add-on (199/track) | paid add-on (149/track) | ✓ included (up to 3 tracks/month) |
| Skill tree & career ladder (`gam.career_ladder`) | ✓ view | ✓ | ✓ | ✓ + career-track recommendations by Masar |
| Leagues, challenges, badges (`gam.*`) | ✓ | ✓ | ✓ | ✓ + Boss challenges & tournaments |
| Discussions (`community.discussions`) | ✓ | ✓ | ✓ | ✓ + "ask an expert" priority queue (if staffed) |
| Learning analytics (`analytics.learner`) | basic | ✓ | ✓ | ✓ full + exportable portfolio |
| Offline/low-bandwidth review (`pwa.offline_review`) | ✗ | ✓ | ✓ | ✓ |
| Support (`support.level`) | community | email | email | priority |

Masar roles (admin-configurable per package): **Guide** (navigation, motivation, simple explanations) · **Tutor** (hint ladder, Socratic, grading) · **Career Coach** (skill gaps, next course/simulation, career-track planning). Learners never get admin-agent tools.

### 1.2 Course price tiers (one-time, lifetime access)
| Tier | Typical scope | Price (EGP) |
|---|---|---|
| Essentials | ≤ 6 h, 1 simulation | **200–250** |
| Professional | 6–15 h, 2–3 simulations | **300–350** |
| Advanced | 15–30 h, capstone simulation | **400–450** |
| Specialization | 30 h+, multiple simulations + verified-cert eligibility | **500** |
Allowed price points (configurable): 200, 250, 300, 350, 400, 450, 500. Course pricing tier suggested automatically from duration/simulations; admin overrides.

### 1.3 Bundles, diplomas, programs
| Product | Rule / price |
|---|---|
| Any 3 courses | −25% auto-bundle |
| Any 5 courses | −35% auto-bundle |
| Career Track bundle (e.g. Marketing Assistant → Manager) | sum −30%, includes the track's simulation-verified certificate |
| Diploma (4–6 courses + capstone simulation) | 1,200–2,500 one-time; 3 monthly installments of +5% if gateway supports installments |
| Instructor-led Training Program | 1,500–4,000 per participant (by hours); early-bird −15% |
| Simulation-Verified certification (stand-alone) | 199 per track (3 scenario attempts included); Plus 149; Pro included |

### 1.4 AI credits (top-up wallet)
| Pack | Credits | Price |
|---|---|---|
| Small | 100 | 49 |
| Medium | 300 | 129 |
| Large | 1,000 | 349 |
Credit costs (configurable): Masar message (fast model) 1 · stronger-model message 4 · AI grading 3 · simulation advisor consult 2 · debrief chat message 1. Credits are used only after the package's daily/monthly allowance is exhausted. Credits expire after 12 months.

### 1.5 Discounts & offers (seed promotions)
- Launch: first month of Plus **99 EGP** (instead of a card-on-file trial, until gateway tokenization is confirmed).
- Annual plans: ≈ 33% off monthly (built into prices above).
- Students (verified academic email or student ID review): **−40%** on Plus/Pro.
- First purchase: −20% on any single course (one per user).
- Referral: referrer gets 100 AI credits + 1 free month after friend's first paid order; friend gets −20%.
- Seasonal campaigns (Ramadan, back-to-school, new year): admin-created promo codes, capped margin.
- Win-back: up to −30% (configured max) offered by the win-back engine (P07 A6), approval required.
- Upgrade path: course buyers get the price of their last course (within 30 days) credited toward a Plus annual plan.

### 1.6 Organizations (companies & universities)
| Plan | Seats | Price (per seat / year) | Includes |
|---|---|---|---|
| Team | 5–49 | **1,499** | Pro features, admin team dashboard, progress reports |
| Business | 50–249 | **1,199** | + custom learning paths, cohort simulations, competency reports |
| Enterprise / University | 250+ | custom (floor 900) | + custom scenarios, SSO later, invoicing, dedicated support |
Rationale: below one offline training per employee and below almentor annual individual (2,399.99). Requires the B2B seat model (P07 B4) — implement data model now, sales via invoice/manual until seat checkout is built.

## 2. PART A — EXECUTE (seed the v1 price book)
1. Create a data migration / management command `seed_price_book_v1 [--dry-run]` that inserts (idempotently, never overwriting admin edits — skip existing keys) every FeatureDefinition, Package, PackagePrice, PackageFeature, credit pack, credit cost, course price tier, bundle rule and seed promotion listed in §1, all with `status=draft`.
2. Owner reviews in the admin Pricing Center (P13C) and publishes (approval flow). Nothing goes live from code.
3. Extend allowed course price points to 200…500 by moving `COURSE_PRICE_POINTS` into the admin-managed setting (keep `settings.COURSE_PRICE_POINTS` and `DEFAULT_PRICE_POINTS` as fallback; do not break `payments/pricing.py` validators — add 500 to the default tuple).
4. Map existing data: existing paid courses keep their current price; existing `payments.Plan` rows map to Packages via adapter; existing `bundles.Bundle` and `courses.CourseBundle` prices and `bundles.BundlePromotion` codes keep working (see `07_CONSISTENCY_AND_OWNERSHIP.md`).
5. Public `/pricing` page reads packages from the API (no hard-coded prices).

## 3. PART B — THINK & EXTEND
 — THINK & EXTEND
1. Validate v1 prices after 60 days with real data (conversion, churn, AI cost/user); propose adjustments with evidence.
2. Propose installment options via the bank/gateway (if supported) for diplomas.
3. Propose a "pay what you can" scholarship programme with sponsor companies (CSR) without cannibalizing paid tiers.
4. Propose regional pricing for non-Egyptian learners (display FX is ready; settlement in EGP) — owner decision.
5. Note: "direct job application" features belong to USAM Career, not this platform; do not add them here.

## Addendum (P14/P15) — Practice & Exam Prep in the price book (admin-editable seeds)
| Feature | Free | Course buyer (that course) | USAM Plus 249 | USAM Pro 449 | Org seat |
|---|---|---|---|---|---|
| `practice.items_per_day` | 10 | 30 (course items) | 100 | unlimited (fair-use 300) | per org policy |
| `practice.families` | mcq, numeric, code_trace | + course families | all except interview | all | all |
| `practice.server_grading` | browser preview only, 5 scored code runs/day | yes (course) | yes | yes | yes |
| `practice.exam_prep` | sample mock (10 Q) | — | 1 blueprint mock/month | unlimited mocks | yes |
| `practice.interview_prep` | — | — | — | yes | add-on |
| `practice.ai_review` | 3/month | 20/month | from AI credits | from AI credits | pooled |
| `practice.solution_gallery` | view only | yes | yes | yes | yes |
**Exam Prep pack** (one-time, per certification blueprint, 12-month access): seed 299 EGP (range 249–399), included in Pro. Bundles with the related course(s) via P07 promo/bundle engine. Label: "aligned with the public exam guide", no vendor logos until a partnership exists (P15 K4).
