# 05 — Coverage Matrix: every owner request → where it is implemented

Status: ✅ covered in an EXECUTE part · 🧠 covered as THINK & EXTEND (needs ADR) · ⛔ excluded on purpose (other product / blocked) · 🔒 blocked on owner input.

## A. USAM Education brief (Courses, Content, Discussions, Assessment, Programs, Payments, Admin, Research, Recommendations, Execution)
| Request | Where | Status |
|---|---|---|
| Course catalog → enroll → structured Learning Journey (Intro & objectives, explanation, examples, critical thinking, checks, discussions, exercises, assignments, assessments, final) | P01 A1–A5, P02 | ✅ |
| Sidebar structure + progress per lesson/module + resume + objectives before module + completion conditions configurable + skills gained | P01 A3–A5, P03 A5 | ✅ |
| Assessment linked to taught content | P02 A2–A3 | ✅ |
| Rich self-learning cards (visuals, interactive diagrams, step-by-step, real examples, case studies, simulations, quizzes, concept maps, flashcards, challenges, reflection, problem scenarios, summaries) | P02 A1 (variants) | ✅ |
| Content Design System per domain (programming vs business vs engineering vs marketing) | P02 A5, P10 A4 | ✅ |
| Narrative, logical progression instead of long text | 02 D2, P02 A5 | ✅ |
| Discussions per lesson/module, case-based, share solutions, AI help, linked to objectives | P03 A4b, P02 (discussion variants) | ✅ |
| Assessment system (quick checks, lesson, module, practical, scenario, critical thinking, final) + feedback (why right/wrong, what to review, next step) | P02 A2–A3 | ✅ |
| Courses vs Training Programs (instructor, offline sessions, materials, assignments, completion requirements) | P10 | ✅ |
| Checkout with logo, details, discounts, secure form, success/failure/cancel, auto activation after gateway confirmation, confirmation message | P07 A4, A4b | ✅ (real gateway 🔒) |
| Promo codes (fixed/percent, dates, limits, course groups, specific users, min order, anti-abuse, logging, price preview) | P07 A3 | ✅ |
| Transaction ID `E-YYYY-XXXXXXXX` + separation of internal ref / gateway ref / order id / payment id | 02 A6, P07 A4 | ✅ |
| Server verification, webhook signatures, idempotency, no frontend-only activation, no card storage, hosted checkout, duplicate webhooks, logs, refunds, failed/pending, reconciliation, secrets, connection loss, PCI DSS review | P07 A4, A4b | ✅ |
| Mastercard credentials list (what the owner must provide) | `06_MASTERCARD_GATEWAY_INPUTS.md` | 🔒 |
| Admin: courses, prices, promos, transactions, status, search by IDs, refunds, revenue & promo reports, export, audit, role-based permissions | P06, P07 | ✅ |
| Open-source research with license/quality/compatibility comparison | 03_REPOS_CATALOG, ADRs | ✅ |
| AI Learning Companion | P03 A3 | ✅ |
| Adaptive learning | P02 A4, P03, P05 B5 | ✅ |
| Spaced repetition / active recall | P03 A2 | ✅ |
| Learner analytics dashboard | P03 A5 | ✅ |
| Practical learning (coding playground, business/engineering sims, case studies, projects) | P02 A1, P04, P05 | ✅ |
| Learning quality standards (Bloom, Constructive Alignment, UDL, Active Learning) | P02 A5, 04_RESEARCH | ✅ |
| Phases audit → design → implement → test → deploy → verify, built vs deployed | 01 §3, P09, P12 | ✅ |

## B. Super Admin brief (education + common parts)
| Request | Where | Status |
|---|---|---|
| Admin UI identical to product identity, animations, dark/light, AR/EN | P06 A2, P11 | ✅ |
| Control everything users see (landing page, featured courses, links) | P07 A2, P06 A1 matrix | ✅ |
| Pricing, analytics, segmentation, users, coupons/vouchers, transactions, payments, billing, all user data | P06 A9, P07 | ✅ |
| Control what each user can access (permissions/entitlements) | P06 A9, P07 A3 | ✅ |
| Custom roles composed from hundreds of permissions | P06 A3 | ✅ |
| Admin link change + protection (hidden URL ≠ security) + encryption | P06 A4, A11, 02 A4 | ✅ |
| AI chat/agent in admin, API-pluggable, cheap models | P08 A1, A5 | ✅ |
| Agent designs courses → levels → card games → simulations → practice → bundle → price → publish (after approval) | P08 A2 | ✅ |
| Weekly/monthly agent work on trending topics and course updates | P08 A3, A6 | ✅ |
| Agent performs assigned duties without owner watching | P08 A6 | ✅ |
| Plugins in admin | P06 A10 (module registry) | ✅ |
| Visual analytics, charts, tables, generate full reports (courses, simulations, bundles) | P07 A5, A7 | ✅ |
| Anti-hacking: multiple confirmations for user exports, distributed approvals | P06 A4, A6, A8 | ✅ |
| Track most purchased/enrolled courses, estimations | P07 A5 | ✅ |
| Win-back of users who stopped buying (email, coupon, ask what's missing) | P07 A6 | ✅ |
| Full payment tracking end-to-end, saved cards secured | P07 A4, A4b | ✅ |
| "What we didn't mention" | 99_THINK_AND_EXTEND, P06 A10–A11, P07 A4c | 🧠/✅ |
| Testing section, bug notifications, 404/5xx alerts, page checks | P09 A1–A4 | ✅ |
| Admin notifications + reporting | P06 A7, P08 A6 | ✅ |
| Always-on security mentor, private/self-hosted | P09 A5 | ✅ |
| Certificate templates proposed by AI, owner chooses, same design system | P08 A4 | ✅ |
| Open-source repos as examples, not forced | 03_REPOS_CATALOG | ✅ |
| Career scraping, company/candidate dashboards, Freelancing, Kids, Communities, cross-product SSO | — | ⛔ other projects |

## C. Simulation brief (all domains)
| Request | Where | Status |
|---|---|---|
| Dynamic, changing, AI-interactive engine; not primitive | P04 (deterministic core + AI skin) | ✅ |
| Generalized to every domain, systematic and scientific | 02 S2, P04 A1 kinds, P05 A2, 99 §1 | ✅ |
| Events not in same order; depend on world state, choices, difficulty; some scripted | 02 S5, P04 A2 events | ✅ |
| AI advisors with different views and limits; learner decides | 02 S6, P05 A1 | ✅ |
| What-if laboratory | 02 S7, P04 A3, P05 A1 | ✅ |
| Return to a previous point, test a new hypothesis | 02 S8, P04 A3 | ✅ |
| Debrief: decisions, timing, direct/indirect effects, good/bad, missed opportunities, risks, alternatives, other strategies, skills | 02 S9, P05 A1.6 | ✅ |
| Learner asks "why did it fail / which decision mattered / what if" | P05 A1.6 debrief chat + counterfactual | ✅ |
| 15 gamification systems (quality-based XP, skill trees, career paths, achievements, daily/weekly, random events, boss, fair leaderboards, team missions, tournaments, unlockables, mastery progression, replay, cross-domain) | P05 A3, P03 A4 | ✅ |
| Career progression ladder (Assistant → Director) | P03 A4, P05 A3 | ✅ |
| Competency & Performance Engine (10 competencies) | P04 A4 | ✅ |
| Stealth assessment questions (used data? changed strategy? budget? early detection? repeated error? explained?) | P04 A4 evidence rules | ✅ |
| Rubric-based, explainable, not AI impression | 02 S10, P04 A4, A6 | ✅ |
| Simulation-verified certificates with skills, difficulty, scenarios, score, date, evidence; repeated performance required | 02 S11, P04 A5, P05 A5 | ✅ |
| Open-source engines list, research (MIT, Stanford, etc.) | 03_REPOS_CATALOG, 04_RESEARCH_BASIS | ✅ |
| Compare to existing code, no conflicts; critically review the external proposal | 01 §1, 02 §4, P04 A8 | ✅ |

## D. Earlier decisions in this project
| Item | Where | Status |
|---|---|---|
| Gmail OAuth multi-account sending (no Brevo) | 01 §1, P06 A11 | ✅ |
| Bedrock model routing (cheap vs strong models), Arabic formatting rules for generation | P08 A5, P02 A6 | ✅ |
| Certificate with motivational message, fixed design + dynamic fields, admin-managed | existing + P08 A4 | ✅ |
| Landing page UX fixes (hero, stats, categories, raw i18n key, footer) | P11 A2, P07 A2 | ✅ |
| Fix the broken JS code card ("# Write your code here") | P02 A1 | ✅ |

## E. Audit
| Request | Where | Status |
|---|---|---|
| Full code/security/functional/DB/limits/a11y audit of the whole platform with open-source tools, fixes with proof | `AUDIT.md` + `P00_AUDIT_BASELINE.md`; release gate in P12 | ✅ |

## F. Pricing
| Request | Where | Status |
|---|---|---|
| Initial pricing based on Egyptian market, courses 200–500 EGP, free tier to attract users | P13A §0–§1 | ✅ |
| Packages linked to features, AI (Masar) usage limits, Masar roles | P13A §1.1, P13B A1–A3 | ✅ |
| Bundles, diplomas, offers, discounts, referral, student, win-back | P13A §1.3, §1.5, P13C §5–6 | ✅ |
| Company pricing compared to local market | P13A §1.6, P13C §9 | ✅ |
| Full admin control: prices, packages, features, per-user and per-segment overrides | P13C (all) | ✅ |
| Features that don't exist yet included in the feature catalog | P13B A3 feature registry | ✅ |
| Payment gateway ready with credentials | 06 (env var names) + P07 A4/A4b | ✅ |
| Deep analysis, no conflicts between files | 07_CONSISTENCY_AND_OWNERSHIP | ✅ |
| Pricing edge cases (refunds, upgrades, promos, VAT, abuse…) | 08_PRICING_EDGE_CASES | ✅ (🔒 items need owner) |
| Repos for billing/entitlements evaluated | 03_REPOS_CATALOG (billing), ADR in P13B | ✅ |

## G. Practice & Knowledge (latest request)
| Owner request | Covered in |
|---|---|
| Engine that generates hundreds of practice cases | P14 A1–A3 |
| High-end, all domains (coding + non-coding) | P14 A2 (17 families) |
| Shoulder to shoulder with simulation, no conflict | P14 §1, 07 addendum |
| Repos/libraries/institution ideas | P14, 03 addendum, 04 addendum |
| Linked to pricing & features | P13B + P13A addenda, P13C edits them |
| Amazon/other libraries as backend knowledge base, not learner material | P15 K1–K3, A1–A3, A6 |
| Prepare for future Amazon certificates | P15 K4, A5 Certification Blueprints |
| Review how it's built & correct it | P14 §0, P15 §0 |

| Strong knowledge base fitting existing code, quality, adaptation, benchmark-level | P16 A1–A6 |

| Card as a complete experience, animation, whiteboard-style point-to-point motion | P17 A1–A2 |
| Rules that strengthen AI-generated content | P17 A3 (Card Grammar), 09 §4 |
| Sequenced course with option to see all and return to the path | P17 A6 |
| Arabic/English constant quality | P17 A4 + P16 gate 7 |
| Owner's design/dev references (galleries, superpowers, Playwright, security review) | P17 B5, 09 |

| Activate & wire every feature, add all to packages and admin, go live | P18 A1–A4, §4–§5 |
| Dedicated admin partition for the AI model API keys (strict) | P18 §3 |
