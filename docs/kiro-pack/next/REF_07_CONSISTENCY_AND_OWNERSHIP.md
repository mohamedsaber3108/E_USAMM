# 07 — Consistency & Ownership (resolves overlaps between phase files)

Read this whenever two phase files seem to touch the same thing. This file is authoritative for "who builds what".

## 1. Ownership map (one owner per capability; others consume it)
| Capability | Owner phase | Consumers (must NOT reimplement) |
|---|---|---|
| Permission catalogue, roles, MFA, audit, approvals, feature flags/kill switches, notifications inbox | P06 | all |
| Course structure, journey, unlock policy (sequential/mastery) | P01 | P02, P10, P13B |
| Card variants, assessments, mastery, quality rules | P02 | P05, P08 |
| LearningEvent, FSRS review, AI companion modes, gamification rules, discussions | P03 | P05, P07, P08 |
| Simulation engine, competency engine, certification rules | P04 | P05, P08, P13B |
| Simulation UX, packs, studio, sim gamification | P05 | P08 |
| Content Studio, CMS, **promo code engine** (`PromoCode`, `PromoRedemption`), orders/transactions center, checkout UX, subscriptions lifecycle UI, invoices, analytics/segments/win-back, reports | P07 | P13A/B/C |
| **Feature/package/price data, entitlement engine, usage quotas, credits** | P13B | P03 (Masar limits), P05 (sim limits), P02 (labs/grading), P04 (cert), P10 (programs), P07 (checkout fulfilment) |
| Pricing business rules + v1 seed | P13A | P13C |
| Pricing admin UI | P13C (inside P06 shell; replaces nothing in `/admin/pricing`, extends it) | — |
| Mastercard Hosted Checkout | P07 A4/A4b + `06_MASTERCARD_GATEWAY_INPUTS.md` | P13B (grant on verified payment) |
| Audit/testing/monitoring | P00, P09, P12 | all |

## 2. Access decision order (every gated request)
1. Authentication.
2. Admin permission (for admin endpoints) — P06.
3. **Entitlement** (`can_access_course` / `has` / `consume`) — P13B. Returns 402 if not entitled.
4. **Learning unlock policy** (sequential/mastery) — P01. Returns 423 if locked pedagogically.
5. Rate limits / abuse controls — P06/P09.
Paid preview: entitlement grants first module as `preview`; unlock policy still applies inside it.

## 3. Resolved overlaps
- P07 A3 "Pricing admin" → narrowed to: promo engine + checkout display. All package/feature/price management lives in P13C.
- P03 A3 AI companion limits and P05 simulation limits → values come from P13B features (`ai.*`, `sim.*`); P03/P05 call `consume()`.
- P04 A5 certificates → issuance checks `cert.sim_verified` entitlement or a paid `cert_fee` order (P13B).
- Two bundle systems exist (`courses.CourseBundle` via `/api/v1/admin/course-bundles`, and `bundles.Bundle` + `BundlePromotion` via `/api/v1/bundles/`). Do not delete either. Build `BundleAdapter` exposing a unified read/price/order interface; new bundles are created through the unified flow (stored in `bundles.Bundle`), legacy `CourseBundle` becomes read-only after migration ADR; promo codes from `BundlePromotion` are honored by the new promo engine.
- `payments.Plan`/`Subscription` stay; `Package.legacy_plan` maps them; subscription periods still use `Subscription`.
- `payments.FinancePermission` → mapped into the P06 catalogue (`pricing.*`, `finance.*`).
- `COURSE_PRICE_POINTS` → admin setting with code fallback (200…500).
- E-USAM `careers` app (career goals/roadmaps for learners) ≠ USAM Career jobs platform. Job scraping, direct apply, company dashboards are NOT built here.
- Naming: brand = USAM in all UI/docs; Masar = AI companion character.

## 4. Execution order (final)
P00 (audit) → P06 ∥ P01 → P02 → P07 (orders, checkout, promo core) → **P13B → P13A (seed) → P13C** → **P15 (KB/RAG) → P16 (Canon + Quality Bar), both before heavy content generation** → **P17 (Card Experience Engine, right after P02 renderers exist)** → P03 → P04 → **P14 (Practice Engine)** → P05 → P08 → P09 → P10 → P11 (continuous) → **P18 (Go-Live full activation; its §3 AI Control partition may start right after P06 because every AI phase depends on it)** → P12 final production verification. P12 also runs after each shippable phase.

## Addendum — Practice Engine (P14) & Knowledge Base (P15)
| Concern | Owner | Consumers |
|---|---|---|
| Practice items, templates, graders, code runner, Elo, practice modes | P14 (extends existing `practice` app; legacy `PracticeProblem` kept as static template) | P02 player links, P04/P05 debrief recommendations, P10 programs |
| Simulation scenarios / whole-task | P04/P05 only | P14 reads competency gaps, never writes simulation state |
| Concepts, ConceptMastery, FSRS | P02/P03 | P14 writes evidence with low weight via the same service |
| Knowledge sources, chunks, embeddings, rights, blueprints | P15 (extends `knowledge` app) | P02 generation, P08 agent tools, P14 template drafting, P05 studio |
| Public `/knowledge` route | P15 puts it behind flag `kb.public_library` (default OFF); never deleted | — |
| Feature keys `practice.*`, `kb.*`, `exam_prep.*` | registered in P13B, priced in P13A addendum, edited in P13C | P14, P15 |
Conflict rules: practice never awards simulation certificates; simulation-verified certificates still need ≥3 scenarios. Practice XP goes through the P03 rules engine only. RAG grounding never copies source text into learner content (overlap guard) and never ingests sources marked `metadata_only`.

## Addendum — P16
| Concern | Owner | Consumers |
|---|---|---|
| Canon registry (`kb_canon.yaml`, `seed_knowledge_canon`), `KnowledgeAsset`, QualityStandard seeds | P16 (extends `knowledge`; reuses `source_authority_service`, never replaces it) | P02, P05, P08, P14 |
| Quality Bar gates & Quality Index | P16 defines; P09 monitors & dashboards | publish flows in P02/P05/P14 |
Rule: no generator publishes content that fails the Quality Bar; admin override requires reason + audit log.

## Addendum — P17
| Concern | Owner | Notes |
|---|---|---|
| Card families, variants, scoring, mastery | P02 | unchanged |
| Inside-card experience (beats, blocks, scene spec, Scene Studio) | P17 | optional `experience` layer; cards without it render as before |
| Player shell, one-card-at-a-time | P01 | P17 adds Guided Path / Explore / Return-to-path on top |
| Card Grammar & bilingual parity checks | P17 defines; enforced inside P16 Quality Bar gates 5 & 7 | |
| TermBase (`knowledge.Term`) | P17 creates; P15/P16 generators must use it | |
| Design tokens / DESIGN.md | P11 | P17 scene styles read tokens only |

## Addendum — P18
| Concern | Owner |
|---|---|
| Feature wiring audit (`audit_feature_wiring`), launch-state register, go-live checklist | P18 |
| AI credentials vault, model routing (`AITaskRoute`), AI budgets, AI kill switches | P18 §3 (extends `admin_ai`/`core`; code `FALLBACK_CHAINS`/`TASK_BUDGETS` stay as defaults) |
| `PlatformSettings.feature_*` ↔ registry mapping (`services/feature_switches.py`) | P18 A2; P13B enforces |

## Addendum — P19
P19 extends `api/programs` (P10). It owns: Cohort, CohortMember, ProgramMaterial, ProgramVersion, ImportBatch, the Mailbox adapter over `core.GmailAccount`, Templates/Automations/Approval Center, program-scoped Assignment/Submission, attendance, at-risk, Sponsor, proposals. It reuses P07, P13, P15/P16, P01/P17, P14, P18 and the certificate models — never forks them. Order: after release 10; slices 1+2 in parallel.

## Addendum — P20 + ADR
P20 owns the platform-wide Learner 360, presence, segments, Mailbox adapter (over `core.GmailAccount`), templates, automations, campaigns, inbox + AI replies, Approval Center, outbox, and cross-content AI assessments with visibility control. P19 consumes P20 and never builds parallel email or tracking. The ADR rejects stack changes (NestJS, Next.js, Moodle, Keycloak, LiteLLM, BullMQ, Temporal). It adds: a staging environment, licence scanning + SBOM, the outbox pattern, and optional Langfuse.

## Addendum — P21/P22
P21 owns LectureDeck, DeckCard, the live interaction blocks, LiveSession/LiveResponse, the Django Channels real-time layer, and the presenter/console/audience/self-study modes. It reuses P17 cards and renderers. No slides or PowerPoint export anywhere. P22 extends the existing Masar (`ai_coach`). There is one assistant voice; Masar's proactive messages go through the P20 Approval Center or automations, never a parallel sender.

## Addendum — P23
P23 owns the Explanation Pattern Library, the Element Kit v2 blocks, the domain packs, the richness score (an added gate inside the P16 Quality Bar), the exemplar gallery and the diagram style system. All blocks follow the P17 contract (JSON spec, deterministic, EN/AR). Generators in P02/P17/P19/P21 must call the pattern selector.

## Addendum — P24/P25/P26
- P24 owns the single People Import Service (used by Users, Courses, Programs, Campaigns, and the Copilot), mailbox roles/pools/schedules (on top of P20 Mailbox), the promo visibility switches, and free-form pricing (`pricing.enforce_price_points` default OFF).
- P25 owns the new engine kinds, the v3 experience layer, the playtest harness, the migration of all v1 simulations, and the instructor/multiplayer modes (using the P21 real-time layer).
- P26 extends `AdminAIChatView` + AgentPlan/AgentToolCall with write tools that call the real services. It never adds a parallel pipeline and never bypasses quality gates or approvals.
