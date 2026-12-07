# ALL-SLICES-PLAN: every remaining requirement of the whole pack (P00 to P18)

Date: 2026-12-07 (after release -6). Main: `9508352`. Live tag: `release-20261207-6` (`613e0b3`). Docs only. Nothing here changes code.

Owner order: count the whole pack, not only the 254 slice-1 tasks. Old status docs were not trusted. Status below comes from the merge history (`git log --merges e33d772..613e0b3`), the files added between tag -3 and tag -6, `git grep` at `613e0b3`, and `git branch -r --no-merged origin/main`. No test was run for this file.

## 1. How tasks are named and counted

- Id = `<phase>-S<slice>-T<nn>` for tasks that are new in this file (slice 2 and later). Slice 1 tasks keep their own plan ids (`P05-T7` and so on) and live in the `docs/decisions/P*-SLICE1-PLAN.md` files. Phase and slice are in the id. The slice number in the id is the slice the plan names; where a plan only says "later", it is `S2`.
- Columns: id, title, done-condition, depends-on, size. Size: S = under half a day, M = about one day, L = several days or needs an owner input first.
- Status words (one task = one count, whatever its size):
  - **live** = code at tag `613e0b3` AND its flag is on live (or it has no flag: staff page, data model, script, doc, test). Flags ON live: `JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `PRACTICE_V2_ENABLED`, `PROGRAMS_ENABLED`. Payments OFF. `KB_PUBLIC_LIBRARY_ENABLED` OFF.
  - **flag off** = code is at tag -6 but the flag that makes it act is off (or the owner has not turned the unit on). Not counted as live. This column is extra to the four the owner named; without it these tasks would have no honest place.
  - **merged, not deployed** = on main `9508352`, not at `613e0b3`.
  - **open PR** = an unmerged branch exists on origin. The open PR numbers are 239 259 263 267 268 270 271 273 274 275 277 278 258 (262 and 266 are contained in merged PRs). This file maps them to tasks by branch name; the number-to-branch pairing was not re-read from GitHub.
  - **not started** = no branch, no code.
- Rule for PART B: a PART B item becomes a task only where an ADR in `docs/decisions` sets it as a slice task. No ADR uses the words "in scope". The ADRs that name a Part B item as a later slice task are ADR-P03-006, ADR-P03-007, ADR-P07-007 (win-back sending, send log, holdout), ADR-P13B-006 (counter benchmark), ADR-P14-004, ADR-P09-001 to 004 (decide, plan), ADR-P11-001 to 003, ADR-P12-005. The other PART B items are listed in section 4 with the reason they are left out.

## 2. Slice 1 status at tag -6 (254 tasks, ids as in the slice plans)

L = live, F = flag off, M = merged not deployed, O = open PR (branch), N = not started.

| Phase | L | F | M | O | N | Task ids |
|---|---|---|---|---|---|---|
| P00 | 4 | 0 | 0 | 0 | 0 | L: R, F01, F02, F03 |
| P01 | 11 | 0 | 0 | 1 | 0 | L: T1 to T11. O: T12 (`feat-p01-t12-pilot-journey`) |
| P02 | 10 | 0 | 0 | 0 | 5 | L: T1 to T9, T15. N: T10 to T14 |
| P03 | 2 | 2 | 3 | 1 | 13 | L: T3, T8. F: T1, T2 (`learning_events` off). M: T5, T9, T20. O: T18 (`feat-leaderboard-optout-ui`). N: T4, T6, T7, T10 to T17, T19, T21 |
| P04 | 9 | 0 | 0 | 0 | 1 | L: T1 to T5, T7 to T10. N: T6 |
| P05 | 6 | 0 | 6 | 0 | 5 | L: T1 to T6. M: T7, T8, T9, T11, T12, T16 (T16 partly: presentation seed in -6, advisors seed on main). N: T10, T13, T14, T15, T17 |
| P06 | 8 | 1 | 0 | 0 | 1 | L: T1, T2, T4 to T9. F: T10 (MFA code live, `ADMIN_MFA_REQUIRED` off). N: T3 |
| P07 | 2 | 5 | 0 | 2 | 6 | L: T6, T9. F: T2, T7, T8, T10, T12. O: T11 (`feat-p07-t11-order-expiry`), T14 (`feat-p07-t14-payment-result-pages`). N: T1, T3, T4, T5, T13, T15 |
| P08 | 2 | 3 | 0 | 2 | 3 | L: T1, T9. F: T2, T4, T5. O: T3, T6 (`feat-p08-t3-t6-agent-gate-budget`). N: T7, T8, T10 |
| P09 | 7 | 0 | 0 | 0 | 2 | L: T1, T2, T3, T5, T6, T8, T12. N: T4, T7 |
| P10 | 5 | 0 | 0 | 0 | 1 | L: T1, T2, T3, T4, T6. N: T5 |
| P11 | 1 | 0 | 0 | 0 | 2 | L: T11. N: T9, T10 |
| P12 | 10 | 2 | 0 | 0 | 1 | L: T1 to T8, T10, T12. F: T9 (rq unit), T11 (timer), both owner-run on the host. N: T13 |
| P13A | 1 | 0 | 0 | 0 | 12 | L: T1 (via `billing` 0005). N: T2 to T13. 17 owner pricing inputs wait |
| P13B | 2 | 2 | 0 | 0 | 3 | L: T1, T2. F: T3, T4 (engine acts only behind `entitlements.enforce`). N: T5, T6, T7 |
| P13C | 11 | 0 | 0 | 3 | 8 | L: T1, T2, T5 to T10, T14, T16, T17. O: T11, T12, T18 (`feat-admin-user-packages`). N: T3, T4, T13, T15, T19 to T22 |
| P14 | 11 | 0 | 0 | 3 | 1 | L: T1 to T11. O: T12, T13, T14 (`feat-p14-next`, `feat-p14-t13-ratings`). N: T15 |
| P15 | 7 | 2 | 1 | 0 | 1 | L: T1, T2, T4, T5, T7, T10, T11. F: T3, T8. M: T6. N: T9 |
| P16 | 7 | 0 | 0 | 0 | 1 | L: T1 to T7. N: T8 |
| P17 | 0 | 4 | 5 | 2 | 6 | F: T1 to T4 (`EXPERIENCE_ENGINE_ENABLED` off). M: T5, T6, T7, T9, T10. O: T8, T13 (`feat-p17-guided-explore`). N: T11, T12, T14 to T17 |
| P18 | 6 | 4 | 0 | 3 | 3 | L: T1, T2, T3, T6, T9, T15. F: T4, T5, T8, T10 (vault off). O: T11, T12, T13 (`feat-p18-t11-t13-ai-routing-kill`, `feat-p18-t12-budgets`). N: T7, T14 (ADR-P18-008 says skip Redis), T16 |
| Total | 122 | 25 | 15 | 17 | 75 | 254 |

Caveats: the L/F split is a judgement. A staff page or data model with no flag is counted live. A library that nothing calls yet is counted flag off. P18 T4, T5, T8, T10 would be live if `AI_CREDENTIALS_MASTER_KEY` and `AI_VAULT_ENABLED` were set; they are not. P18 T1 of the old AI-control plan (step-up) is P18 T7 here and stays N; the full plan's T1 is the same work.

## 3. Slice 2 and later: new tasks (362)

St: N = not started (default). L, F, M, O as in section 1. Sources: the "Slice 2 and later" paragraph and the "Out of slice 1" table of each `P*-SLICE1-PLAN.md`, PART A of each pack file in `docs/kiro-pack`, and the ADRs named in the Depends column.

### P00 (2)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P00-S2-T01 | Run the AUDIT.md release-gate profile before each release | Profile result is attached to each `docs/releases/RELEASE_*.md` | P12 T4 | S | N |
| P00-S2-T02 | Re-audit built vs visible after each phase batch | One dated audit file per batch, claims checked against code | none | M | N |

### P01 (6)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P01-S2-T01 | Lesson start screen (objectives, Bloom verb, time) and end screen (takeaways, mastery, next lesson) | vitest EN and AR, RTL class guard green | P01 T11 | M | N |
| P01-S2-T02 | Review mode toggle: flip-grid of completed lessons | Toggle shows completed cards only; test | P01 T11 | M | N |
| P01-S2-T03 | Mobile sidebar as bottom sheet (`ui/drawer.tsx` exists) | Sidebar opens as sheet under 768 px; test | P01 T11 | S | N |
| P01-S2-T04 | Player accessibility: focus per card, ARIA live for feedback, keys left/right/Enter | axe check passes on LearnPlayer | P11 T10 | M | N |
| P01-S2-T05 | `/player/:slug` redirects to `/learn/:slug` when `structure_version=2` | Legacy courses still open in the old player; test | P01 T12 | S | N |
| P01-S2-T06 | Playwright smoke: open pilot, finish a lesson, reload, resume | Spec green on staging | P09-S2-T03 | M | N |

### P02 (12)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P02-S2-T01 | Knowledge variants: visual_explainer, worked_example, case_study, concept_map | Each has a JSON schema and a renderer; EN/AR | P02 T9 | L | N |
| P02-S2-T02 | Quiz variants: predict, categorize, fill_blank, short_answer (AI rubric), spot_the_error | Grader per variant, tier per ADR-P02-001 | P02 T2 | L | N |
| P02-S2-T03 | Action variants: scenario (XState), build_artifact, sketch | Renderers behind lazy load; dependency entries in `DEPENDENCIES.md` | P05 T12 dependency ADR | L | N |
| P02-S2-T04 | Discussion variants: reflection, debate, peer_review, ai_socratic | Saved text, no answer key in payload | P03-S2-T08 | M | N |
| P02-S2-T05 | Power variants: boss_challenge, flashcard_deck, skip_if_known | Registry entries and tests | P03 T10 to T13 | M | N |
| P02-S2-T06 | Feedback contract in the UI: why, link back to teaching card, next step | Payload has `next_step` and `mastery_delta`; UI shows it | P02 T4 | M | N |
| P02-S2-T07 | Confidence-based marking UX (ADR-P02-002) | Confidence 1 to 4 captured without extra click on correct paths | P02 T10 | M | N |
| P02-S2-T08 | Skip-if-known diagnostic pre-check at course start | Concepts with p >= 0.85 mark worked examples optional | P02 T8 | M | N |
| P02-S2-T09 | Final assessment draws items by objective coverage (each objective >= 2 items) | `CourseAssessment` blueprint test | P02 T12 | M | N |
| P02-S2-T10 | Question bank (`QuestionItem` or `Card.is_bank_item`, new ADR) and >= 3 variants per objective | Bank rows with objective, concept, bloom, difficulty | P02 T12 | L | N |
| P02-S2-T11 | Server-side code grading runner for certificate-relevant scores (ADR-P02-001 tier 2) | Hidden tests never reach the client; runner limits tested | P14-S2-T01 | L | N |
| P02-S2-T12 | Rebuild pilot courses with variants and prove the mastery gate with remediation | Gate test: bad lesson blocked, remediation path shown | P02 T12, T13 | M | N |

### P03 (16)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P03-S2-T01 | Skill tree API and page (React Flow) from `Concept` and `ConceptMastery` | Renders from real data, EN/AR | P02 T8 | L | N |
| P03-S2-T02 | Career ladder from `ProfessionProfile` and `careers` | Ladder page reads real rows | P04 T7 | L | N |
| P03-S2-T03 | Achievements as evidence rules | Rule on `LearningEvent` awards one badge once | P03 T1, T2 | M | N |
| P03-S2-T04 | Challenge types: daily review, seeded simulation | Challenge row completes from the event | P03 T13, P05 T14 | M | N |
| P03-S2-T05 | Weekly leagues: `League`, `LeagueMembership`, rq reset (ADR-P03-006) | Groups of about 30, promotion and relegation test | P03 T8 | L | N |
| P03-S2-T06 | 30-day retention test after completion (ADR-P03-002) | Job creates one test item set per completed course | P03 T10 to T13 | M | N |
| P03-S2-T07 | Learner analytics page extension | Page shows review adherence, mastery, time | P03 T1 | M | N |
| P03-S2-T08 | Discussions app: threads, replies, reports | CRUD with permission and tests | P06 T2 | L | N |
| P03-S2-T09 | Discussion moderation queue | Reported post reaches queue; audit row | P03-S2-T08 | M | N |
| P03-S2-T10 | AI helper in threads | Answers cite the course; budget used | P03-S2-T08, P08 T1 | M | N |
| P03-S2-T11 | Team missions | Roles share one outcome | P05-S2-T20 | L | N |
| P03-S2-T12 | Reminder policy service: caps, quiet hours (ADR-P03-007) | Policy tests; frequency numbers are owner inputs | P03 T13 | M | N |
| P03-S2-T13 | Review reminder job | Job honours the policy | P03-S2-T12 | M | N |
| P03-S2-T14 | Rubric grading with anchors for companion (ADR-P03-004) | Anchored levels 0 to 4 stored | P02-S2-T02 | M | N |
| P03-S2-T15 | Companion mode selection in free chat | Mode set by server rules | P03 T16 | S | N |
| P03-S2-T16 | Simulation leaderboards keyed by seed and difficulty (ADR-P03-006) | Boards never mix seeds | P05 T14 | M | N |

### P04 (15)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P04-S2-T01 | Kind `queue_ops` | Equation fixtures and determinism test | P04 T3 | L | N |
| P04-S2-T02 | Kind `population` | Segment adoption and churn fixtures | P04 T4 | L | N |
| P04-S2-T03 | Kind `stakeholders` | NPC numeric state fixtures | P04 T4 | L | N |
| P04-S2-T04 | Kind `investigation` | Hidden cause and clue graph tests | P04 T4 | L | N |
| P04-S2-T05 | Kind `workspace` | Artifact scored by tests and rubric | P04 T4 | L | N |
| P04-S2-T06 | `attribution.py` (decision effect by re-run) | Effect per decision on a fixture | P04 T3 | M | N |
| P04-S2-T07 | `expert.py` expert policies for comparison | Expert wins >= 80% on reference definition | P04 T9 | M | N |
| P04-S2-T08 | `npc.py` advisor dialogue with knowledge scope | Prompt holds only scoped variables; injection test | P04 T6 | M | N |
| P04-S2-T09 | `rubric.py` anchored grading | Levels 0 to 4 with anchors | P04 T6 | M | N |
| P04-S2-T10 | Remaining 6 evidence rules (repeated_error, explanation_quality, advisor_use_quality, risk_coverage, outcome_vs_expert, improvement_between_attempts) | Each rule has a fixture log test | P04 T7 | L | N |
| P04-S2-T11 | Expression linter and author spec (ADR-P04-001) | Linter rejects non-whitelisted names | P04 T3 | M | N |
| P04-S2-T12 | AI rival policy (ADR-P04-006) | Rival never changes state outside rules | P04-S2-T08 | M | N |
| P04-S2-T13 | Snapshot retention job (ADR-P04-005) | Old snapshots pruned by rule | P04 T2 | S | N |
| P04-S2-T14 | 1,000-tick benchmark; SimPy only if it fails (ADR-P04-003) | Benchmark result recorded | P04 T3 | S | N |
| P04-S2-T15 | Definition publish gate: balancing report blocks publish | Publish refused on failing report | P04 T9 | M | N |

### P05 (25)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P05-S2-T01 | Marketing pack scenarios 2 and 3 | Playable, balanced, EN/AR | P04-S2-T02, T03 | L | N |
| P05-S2-T02 | Pack 2 Startup and Business Ops | 3 scenarios with expert policy and rubric | P04 T4 | L | N |
| P05-S2-T03 | Pack 3 Finance and Investment | Same gate as pack 2 | P04 T4 | L | N |
| P05-S3-T04 | Pack 4 Sales and Negotiation | Same gate | P04-S2-T03 | L | N |
| P05-S3-T05 | Pack 5 Project Management | Same gate | P04-S2-T01 | L | N |
| P05-S3-T06 | Pack 6 Operations and Support | Same gate | P04-S2-T01 | L | N |
| P05-S3-T07 | Pack 7 Software Incident Response | Same gate; Gate pack | P04-S2-T04, T05 | L | N |
| P05-S3-T08 | Pack 8 Data Analysis Case | Same gate | P04-S2-T04, T05 | L | N |
| P05-S3-T09 | Pack 9 cross-domain (1, 2, 4 on a shared bus) | Shared bus test | P05-S2-T01, S3-T04 | L | N |
| P05-S2-T10 | Weekly Challenge with leaderboard | Same seed for all; board by seed and difficulty | P05 T14 | M | N |
| P05-S2-T11 | Tournaments with brackets (admin set) | Bracket test | P05-S2-T10 | M | N |
| P05-S2-T12 | Skill trees and career paths for simulations | Level unlock needs verified competency | P03-S2-T01, T02 | M | N |
| P05-S2-T13 | Studio editor: variables, equations, linter, live chart | Edit and save a draft definition | P04-S2-T11 | L | N |
| P05-S2-T14 | Studio causal map and playtest mode | Debug overlay shows hidden variables | P05-S2-T13 | L | N |
| P05-S2-T15 | Studio versioning, diff and per-scenario analytics | Sessions keep pinned version | P05-S2-T13 | M | N |
| P05-S2-T16 | Studio AI generation (ADR-P05-007) | Draft stays draft; balancing runs | P05-S2-T13, P08 T2 | L | N |
| P05-S2-T17 | Expert-policy comparison in debrief | Same seed comparison shown | P04-S2-T07 | M | N |
| P05-S2-T18 | Indirect effects in debrief | Uses `attribution.py` | P04-S2-T06 | M | N |
| P05-S3-T19 | Workspace tab dependency ADR and Monaco, Sandpack, Pyodide, Excalidraw | `DEPENDENCIES.md` entries; lazy load | owner OK | L | N |
| P05-S3-T20 | Team missions (ADR-P05-008) | Async roles share a cross-domain outcome | P05-S3-T09 | L | N |
| P05-S2-T21 | Black swan events and Boss challenges | Hard and expert only | P04 T4 | M | N |
| P05-S2-T22 | Unlockable tools and mastery-based difficulty | Unlock after evidence, not time | P04 T7 | M | N |
| P05-S2-T23 | Simulation limits through P13B `sim.*` and `consume()` | Free tier keeps tutorial and Daily Challenge | P13B T4, P13B-S2-T03 | M | N |
| P05-S3-T24 | Packs for the remaining course domains | One hero scenario per domain | P05-S2-T02 | L | N |
| P05-S2-T25 | Playwright EN/AR run to debrief | Spec green | P09-S2-T03 | M | N |

### P06 (19)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P06-S2-T01 | Seed about 250 permissions from the capability matrix | Seed idempotent; matrix test | P06 T1 | L | N |
| P06-S2-T02 | Role builder UI, assignment with reason and expiry | Create, clone, compare, assign | P06 T6 | L | N |
| P06-S2-T03 | Allowed/denied matrix test for every admin endpoint; escalation and self-approval tests | Test lists every endpoint | P06 T3 | L | N |
| P06-S2-T04 | Admin notifications channel (severity, category, dedup, status) | Inbox shows and acks | P06 T9 | M | N |
| P06-S2-T05 | Export controls: rq job, reason, step-up, watermark, signed link | Download audited | P06 T7 | L | N |
| P06-S2-T06 | User directory and detail tabs | Masked PII by default | P06 T2 | L | N |
| P06-S2-T07 | User actions: suspend, force logout, reset progress, re-issue certificate | Each needs permission, reason, audit | P06-S2-T06 | M | N |
| P06-S2-T08 | `AdminModule` registry drives sidebar | Module hidden if disabled or health fails | P06 T9 | M | N |
| P06-S2-T09 | Kill-switch flags with reason and notification | Toggle audited | P06 T5 | S | N |
| P06-S2-T10 | Field encryption helper; GmailAccount tokens encrypted | Round trip test | P18 T4 | M | N |
| P06-S2-T11 | Email accounts admin page | Add, disable, test send | P06-S2-T10 | M | N |
| P06-S2-T12 | Integrations page: rotation status, no values | Status only | P06 T9 | S | N |
| P06-S2-T13 | Admin idle timeout, session list and revoke, new-device alert | Tests per rule | P06 T10 | M | N |
| P06-S2-T14 | Configurable admin URL prefix and auth rate limits | Setting read from env | none | S | N |
| P06-S2-T15 | Staff offboarding action | Sessions and grants revoked | P06 T6 | S | N |
| P06-S2-T16 | Audit UI filters and export | Export audited and gated | P06 T4 | M | N |
| P06-S2-T17 | Wire approval policies: bulk export, refund, price change, mass publish, role escalation (ADR-P06-007) | Each action creates a request | P06 T7 | M | N |
| P06-S2-T18 | Header: command palette, env badge, bell, approvals counter, theme | Persisted to admin profile | P06 T9 | M | N |
| P06-S2-T19 | Admin design components: DataTable, DetailDrawer, StepUpDialog, states | Used by 3 pages; tests | P06 T9 | M | N |

### P07 (31)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P07-S2-T01 | Content Studio course tree editor (dnd-kit, phase badges, variant picker) | Reorder saved; bilingual side by side | P06 T9, P02 T1 | L | N |
| P07-S2-T02 | Course statuses draft, review, scheduled, published, archived with version history and diff | Restore works; publish runs quality checks | P16 T5 | L | N |
| P07-S2-T03 | Bulk actions with audit and approval above threshold | Approval row above N items | P06-S2-T17 | M | N |
| P07-S2-T04 | Question bank manager | List, flag, edit items | P02-S2-T10 | M | N |
| P07-S2-T05 | Media library with required alt text | Upload without alt refused | none | M | N |
| P07-S2-T06 | Course versioning for enrolled learners with migration report | Learners stay on their version | P07-S2-T02 | L | N |
| P07-S2-T07 | Landing section registry (schedule, history, bilingual) | Sections reorder and schedule | P06 T9 | L | N |
| P07-S2-T08 | `Landing.tsx` reads sections with static fallback | No visual regression snapshot | P07-S2-T07 | M | N |
| P07-S2-T09 | Missing i18n key CI check and fix of `landing.topics.viewAll` | CI fails on a missing AR key | P09 T2 | S | N |
| P07-S2-T10 | Link governance: block `javascript:`, open redirects | Validator tests | P07-S2-T07 | S | N |
| P07-S2-T11 | Promo codes: batch generation, stacking rule, impact preview, brute-force limit | Race-safety test passes | P07 T7 | M | N |
| P07-S2-T12 | Mastercard hosted checkout adapter (owner inputs first) | Sandbox E2E green; payments stay off | `06_MASTERCARD_GATEWAY_INPUTS.md` | L | N |
| P07-S2-T13 | Webhook framework: signature, replay window, idempotent, dead-letter | Out-of-order test | P07 T5 | L | N |
| P07-S2-T14 | Payment funnel events | Events from pricing to receipt | P03 T1 | M | N |
| P07-S2-T15 | Finance dashboards by course, promo, period | Numbers match ledger | P07-S2-T21 | L | N |
| P07-S2-T16 | Daily reconciliation job | Mismatch makes an alert | P07-S2-T13 | M | N |
| P07-S2-T17 | Saved cards through gateway tokens only | No PAN or CVV stored; PCI note | P07-S2-T12 | L | N |
| P07-S2-T18 | Subscriptions admin and dunning schedule | Past-due list; retry plan | P07 T1 | L | N |
| P07-S2-T19 | Bilingual PDF invoices and receipts | Downloadable by learner and admin | P07 T12 | M | N |
| P07-S2-T20 | Abandoned order reminder email (consent-aware) | Email once per order | P07 T11 | M | N |
| P07-S2-T21 | Analytics read models (nightly and incremental) | Freshness stamp per widget | P07 T15 | L | N |
| P07-S2-T22 | Dashboards with drill-down and comparison period | Widget links to metric definition | P07-S2-T21 | L | N |
| P07-S2-T23 | Course analytics: funnel, drop-off heatmap, hardest items | Page reads read models | P07-S2-T21 | M | N |
| P07-S2-T24 | Segment builder (AND/OR, saved) | Preview count matches query | P07-S2-T21 | L | N |
| P07-S2-T25 | Built-in win-back segments | 5 segments with reasons shown | P07-S2-T24 | M | N |
| P07-S2-T26 | Win-back campaign flow: draft, audience preview, approval, send (Gmail/SES, ADR-P07-007) | Send log, consent, frequency cap, unsubscribe | P07-S2-T25, P08-S2-T06 | L | N |
| P07-S2-T27 | Campaign tracking with 10% holdout | Uplift vs holdout reported | P07-S2-T26 | L | N |
| P07-S2-T28 | Report builder and schedule | Saved template emailed weekly | P06-S2-T05 | L | N |
| P07-S2-T29 | Five prebuilt reports | Each renders and exports | P07-S2-T28 | M | N |
| P07-S2-T30 | Metric dictionary admin page | Every widget links a definition | P07 T15 | S | N |
| P07-S2-T31 | Consent and unsubscribe handling with the legal app | Unsubscribed user never mailed | P07-S2-T26 | M | N |

### P08 (25)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P08-S2-T01 | Docked admin chat in every page, EN/AR, page-aware | Chat knows page and permissions | P06 T9, P08 T3 | L | N |
| P08-S2-T02 | Agent loop: plan, preview, approve, execute in rq, verify, report | Never says done before DB check | P08 T2, T5 | L | N |
| P08-S2-T03 | Read tools (courses, analytics, drop-off, revenue, segments, masked learner) | Each tool checks the human's permission | P08 T2 | L | N |
| P08-S2-T04 | `draft_simulation_definition` | Draft passes balance job | P05-S2-T16 | M | N |
| P08-S2-T05 | `draft_bundle` with price suggestion from internal rules only | No invented market data | P13C T8 | M | N |
| P08-S2-T06 | `draft_campaign` | Draft only | P07-S2-T26 | M | N |
| P08-S2-T07 | `draft_report` | Draft only | P07-S2-T28 | M | N |
| P08-S2-T08 | Reversible write tools (create unpublished, translate draft, new revision) | Never overwrites | P08 T2 | M | N |
| P08-S2-T09 | Sensitive write tools behind approval and step-up | Publish needs approval row | P06-S2-T17 | M | N |
| P08-S2-T10 | Trends: approved external source list with source and date (ADR-P08-005) | Owner-approved list only | P08 T8 | M | N |
| P08-S2-T11 | Search-query log | Stored without user text identity | P08 T8 | M | N |
| P08-S2-T12 | Content calendar suggestion | Calendar from ranked opportunities | P08-S2-T10 | M | N |
| P08-S2-T13 | Course health job: stale content, weak completion, bad questions | Report row per course | P08 T8 | M | N |
| P08-S2-T14 | Weekly trends schedule with ranked opportunities and evidence | Drafts only when admin enables | P08-S2-T10 | M | N |
| P08-S2-T15 | Agent duties model and page (A6) | Duty has schedule, tools, budget cap | P08 T6 | L | N |
| P08-S2-T16 | Duty: daily platform digest | Notification arrives | P08-S2-T15 | M | N |
| P08-S2-T17 | Duty: daily content health | Notification arrives | P08-S2-T15 | M | N |
| P08-S2-T18 | Duty: weekly trends report | Report saved | P08-S2-T15 | M | N |
| P08-S2-T19 | Duty: weekly win-back candidates and drafts | Drafts await approval | P08-S2-T15, P07-S2-T25 | M | N |
| P08-S2-T20 | Duty: weekly simulation health | Balance drift report | P08-S2-T15, P04 T9 | M | N |
| P08-S2-T21 | Duty: monthly education report | PDF via report builder | P08-S2-T15, P07-S2-T28 | M | N |
| P08-S2-T22 | Certificate designer: 3 to 5 proposals, preview with sample data, approve, version | Versioned template, verify page works | P08 T9, T10 | M | N |
| P08-S2-T23 | Certificate revoke and reissue flows with audit | Revoked code fails verify | P08-S2-T22 | M | N |
| P08-S2-T24 | Arabic intent tests for the agent | 20 Arabic briefs parse | P08 T2 | S | N |
| P08-S2-T25 | Practice and KB tools (`draft_practice_templates`, KB search) | Draft only | P14-S2-T08, P15 T7 | M | N |

### P09 (18)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P09-S2-T01 | Trivy and Semgrep in CI | Fails on high or critical unless ADR | none | M | N |
| P09-S2-T02 | `pip-audit` and `npm audit` triage gate | Gate with allow-list | none | S | N |
| P09-S2-T03 | Playwright suite on staging (ADR-P09-004): signup, enroll, lesson, review, sim, checkout sandbox, admin MFA | Suite green | P12-S2-T01 | L | N |
| P09-S2-T04 | Playwright synthetic runner with a dedicated account | Never touches real payments or learners | P09-S2-T03 | L | N |
| P09-S2-T05 | Internal broken-link crawler | Crawl report | P09-S2-T04 | M | N |
| P09-S2-T06 | Raw i18n key detector in synthetic checks | Detects a planted key | P09-S2-T04 | S | N |
| P09-S2-T07 | Results to `TestRun` and `CheckResult`; failures open an Issue and a notification | Dedup and severity | P12 T5 | M | N |
| P09-S2-T08 | Quality and Issues center page | List, owner, recurrence, run check now | P09-S2-T07 | L | N |
| P09-S2-T09 | Security mentor detection rules and schedule | Rule fires on simulated brute force | P06 T4 | L | N |
| P09-S2-T10 | Pre-approved automatic containment policy | Time-limited, audited | P09-S2-T09 | M | N |
| P09-S2-T11 | System health: CPU, disk, slow queries, queues, TLS expiry, cron, backup age | Page shows each | P09 T1 | M | N |
| P09-S2-T12 | Incident model and page | Timeline, owner, follow-ups | P06 T9 | M | N |
| P09-S2-T13 | Release health per deploy | Page per release sha | P12 T8 | S | N |
| P09-S2-T14 | Bundle size budget in CI | CI fails over budget | none | S | N |
| P09-S2-T15 | Backup restore drill automation, RPO and RTO (ADR-P09-003) | Drill result recorded | none | M | N |
| P09-S2-T16 | OWASP ZAP baseline scans on staging (ADR-P09-002) | Scheduled run report | P12-S2-T01 | M | N |
| P09-S2-T17 | Metrics stack decision and first dashboards (ADR-P09-001) | Decision recorded; one dashboard | none | S | N |
| P09-S2-T18 | CSP report-only then enforced; security headers | Report-only live, enforce after a clean week | none | M | N |

### P10 (15)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P10-S2-T01 | Capstone item type that points at a simulation template, with the gate | Program completes only after the capstone | P10 T2, P04 T5 | M | N |
| P10-S2-T02 | Diploma sim-verified rule replaces the T4 stub | Rule uses `SimulationCertificate` | P04 T8, P13B T6 | M | N |
| P10-S2-T03 | Program certificate PDF with Arabic text, verify route, email | PDF renders Arabic; verify page works | owner font decision, P10 T4 | L | N |
| P10-S2-T04 | Admin program builder (tree, order, preview) | Create and publish a program in the admin shell | P06 T9, P10 T1 | L | N |
| P10-S2-T05 | Paid programs: `Bundle.program` FK, order, grant on verified payment | Grant only after verified payment | P07 T10, P13B-S2-T09 | L | N |
| P10-S2-T06 | `ProgramSession` with pre-work links and materials | Session CRUD, EN/AR | P10 T1, P06 T2 | M | N |
| P10-S2-T07 | Attendance, manual then QR (slice 2 ADR) | Attendance percent feeds completion rules | P10-S2-T06 | M | N |
| P10-S2-T08 | Assignments with rubric, instructor grading queue, AI pre-grade as suggestion | Grade by instructor only | P10-S2-T06 | L | N |
| P10-S2-T09 | Instructor view: roster, attendance, grading queue, cohort analytics | Needs instructor permission | P06-S2-T01, P10-S2-T07 | L | N |
| P10-S2-T10 | Spaced review items after a session | Items created once per session | P03 T12 | M | N |
| P10-S2-T11 | Recipe consumer: generation prompt follows `lesson_recipe` | Generated course matches recipe | P10 T5, P02 T13 | M | N |
| P10-S2-T12 | Recipe in Studio defaults and quality check | New lesson starts from recipe | P07-S2-T01 | M | N |
| P10-S2-T13 | Cohort leaderboard and team missions (ADR-P10-005 Part B) | Board per cohort | P05-S3-T20 | L | N |
| P10-S2-T14 | `completion_rules` keys for attendance, assignment, final assessment | Validator allows them once sessions exist | P10-S2-T07 | S | N |
| P10-S2-T15 | Combined "my certificates" list and public program verify route (ADR-P10-002) | One list for course, sim and program certificates | P10 T4 | M | N |

### P11 (11)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P11-S2-T01 | Landing redesign through CMS sections (hero, count-up stats, categories, footer logo) | No layout shift; LCP under 2.5 s on 4G | P07-S2-T08 | L | N |
| P11-S2-T02 | Consistency pass on Player, Review, Sim command center, Debrief, Skill tree, Career | One card system; reduced-motion fallback | P03-S2-T01 | L | N |
| P11-S2-T03 | axe-core checks in Playwright for key pages | Zero serious violations | P09-S2-T03, P11 T10 | M | N |
| P11-S2-T04 | RTL screenshot tests EN/AR for key pages | Snapshots committed | P09-S2-T03 | M | N |
| P11-S2-T05 | Lazy load Monaco, Sandpack, Pyodide, Excalidraw, React Flow, Recharts; image optimisation | Route chunks smaller; budget green | P09-S2-T14 | M | N |
| P11-S2-T06 | Empty and error states with next actions; remove "coming soon" text | Static scan finds none | P18-S2-T39 | M | N |
| P11-S2-T07 | Motion language of 3 to 4 patterns tied to learning events (ADR-P11-001) | Patterns documented and used in 3 places | P11 T9 | M | N |
| P11-S2-T08 | Onboarding tour with driver.js for Player and sim center (ADR-P11-002) | Tour once per user; skippable | P01 T11 | M | N |
| P11-S2-T09 | UX consistency audit (ADR-P11-003 slice 2): top 15 fixes by impact and effort | Ranked list file | none | M | N |
| P11-S2-T10 | Fix the top 15 audit items | One PR per cluster | P11-S2-T09 | L | N |
| P11-S2-T11 | Admin pages use tokens only; guard test | Token guard test green | P11 T9 | M | N |

### P12 (10)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P12-S2-T01 | Staging environment and deploy to staging | Staging runs `main`; migrations pass | owner host decision | L | N |
| P12-S2-T02 | Docker cutover (ADR-P12-001) | Runbook rehearsed on staging; owner approves | P12 T12, P12-S2-T01 | L | N |
| P12-S2-T03 | Full Playwright suite plus manual checklist on staging, EN/AR, desktop and mobile | Result attached to release report | P09-S2-T03 | M | N |
| P12-S2-T04 | Progressive flag enable: staff, 10%, 100% with monitoring between | Procedure plus rollout flag evidence | P06 T5 | M | N |
| P12-S2-T05 | Repo command that prints each flag name and PASS or FAIL, never values (ADR-P12-005) | Command output lists 13 flags | P18-S2-T30 | S | N |
| P12-S2-T06 | Rollback rehearsal on staging | Rehearsal log | P12-S2-T01 | M | N |
| P12-S2-T07 | Production smoke with the synthetic account, browser steps | Smoke green; no raw keys | P09-S2-T04 | M | N |
| P12-S2-T08 | Synthetic table cleanup after 30 days, cron lock, minimum interval (ADR-P12-003) | Old rows pruned | P12 T5 | S | N |
| P12-S2-T09 | Release report template with evidence and owner decisions | Used by one release | P12 T4 | S | N |
| P12-S2-T10 | 24 h post-release watch with thresholds and alert | Alert test | P12 T8 | M | N |

### P13A (9)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P13A-S2-T01 | Student verification model and flow (ADR-P13A-004) | Verified student gets the student price row | owner input OI-6, legal | L | N |
| P13A-S2-T02 | Referral model and rewards | One reward per referral | P07 T7, P13B T6 | L | N |
| P13A-S2-T03 | Upgrade credit | Credit applied once on upgrade | P13B T5 | M | N |
| P13A-S2-T04 | Win-back promotion rows | Code usable in win-back campaign | P07-S2-T26 | M | N |
| P13A-S2-T05 | Seed launch promotions after P07 T7 | Seed idempotent; stays draft | P07 T7, P13A T8 | M | N |
| P13A-S2-T06 | Course tier auto-suggest from hours and simulation count | Suggest only, never writes price | P13A T2 | M | N |
| P13A-S2-T07 | Organisation prices as seats (data file rows into org tables) | Seat price rows load | P13B-S2-T13 | M | N |
| P13A-S2-T08 | Display currency for packages (ADR-P13A-005) | Shown as indicative with source and time | P13A T6 | M | N |
| P13A-S2-T09 | Pricing edge cases from `08_PRICING_EDGE_CASES.md`: price lock, grandfathering, grace | Each case has a test | P13B-S2-T10 | L | N |

### P13B (18)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P13B-S2-T01 | Wire AI workspace chat, hint, evaluate to `ai.*` consume and enrollment check | 402 body; flag off keeps today's behaviour | P13B T4 | M | F (PR 261, at -6) |
| P13B-S2-T02 | Wire `ai_coach` chat, help, tutor | Same | P13B T4 | M | N |
| P13B-S2-T03 | Wire simulations start (legacy and v2) | Free tutorial still open | P13B T4 | M | M (`0d5fcc9`, main only) |
| P13B-S2-T04 | Wire practice submit (`practice.items_per_day`) | Limit tested | P13B T4 | S | N |
| P13B-S2-T05 | Wire sandbox execute | Limit tested | P13B T4 | S | N |
| P13B-S2-T06 | Wire certificate issue to `cert.*` | Entitlement checked | P13B T6 | S | N |
| P13B-S2-T07 | `enroll` and `content` call `can_access_course` | Behaviour equals today with flag off | P13B T3 | M | N |
| P13B-S2-T08 | Fix subscription-only price-0 enrol case after a staging count | Count recorded; fix tested | P13B-S2-T07 | S | N |
| P13B-S2-T09 | Purchase wiring: `Order.item_type` package and credits; `grant_package` on verified payment | Grant once per verified payment | P07 T10, P13B T6 | L | N |
| P13B-S2-T10 | Revoke on refund and certificate revoke (owner and legal window) | Revoke test; owner sets window | P13B-S2-T09 | M | N |
| P13B-S2-T11 | `backfill_legacy_userpackages` (dry run first) | Idempotent | P13B T3 | S | N |
| P13B-S2-T12 | Scheduled package versions with P13A and P13C | Version goes live on date | P13C T7 | M | N |
| P13B-S2-T13 | Organisation tables: `OrgAccount`, `OrgSeat`, `OrgAdmin` | Seat holder gets entitlements | P13B T3 | L | N |
| P13B-S2-T14 | Usage counter benchmark and Redis cache decision (ADR-P13B-006) | Benchmark recorded; cache only if needed | P13B T4 | M | N |
| P13B-S2-T15 | Frontend `useEntitlements`, meters, upsell modal | Shows meter and upsell on 402 | P13B T7 | L | N |
| P13B-S2-T16 | Grace days and downgrade rules | Rule tests from edge cases 6 to 10 | owner input | M | N |
| P13B-S2-T17 | Verified-email rule for free AI use | Rule tested | owner input | S | N |
| P13B-S2-T18 | Free-tier tutorial scenarios and Daily Challenge always open | Test | P05-S2-T23 | S | N |

### P13C (14)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P13C-S2-T01 | Overview KPIs and alerts | Reads MRR, churn, cost per package | P07-S2-T21, P13B T4 | L | N |
| P13C-S2-T02 | Course pricing rules screen: impact preview, bulk re-price, schedule, approval | Approval above owner threshold | P13C T22, P13C T6 | L | N |
| P13C-S2-T03 | Bundles and programs unified screen | One list | P07 T9, T10 | L | N |
| P13C-S2-T04 | Offers and promotions screen | Create offer; audit | P07 T7 | L | N |
| P13C-S2-T05 | Student discount queue and referral screen | Queue works | P13A-S2-T01, T02 | L | N |
| P13C-S2-T06 | Credits screen | Packs and ledger view | P13B T5 | M | N |
| P13C-S2-T07 | Segments and segment actions | Action on a saved segment | P07-S2-T24 | L | N |
| P13C-S2-T08 | Organisations screen | Seats list | P13B-S2-T13 | L | N |
| P13C-S2-T09 | Experiments (off by default, legal note) | Price test needs approval | legal review | L | N |
| P13C-S2-T10 | Pricing simulator, read-only (ADR-P13C-005) | No number under 30 orders | P07-S2-T21 | L | N |
| P13C-S2-T11 | Rounding tests: ceiling, 249 stays 249, AR digits | Tests listed in ADR green | P13C T3 | S | N |
| P13C-S2-T12 | Per-feature kill switch | Flag column `kill_switch` read | P06-S2-T09 | S | N |
| P13C-S2-T13 | Migrate-subscribers-now notice | Email wording from legal | owner and legal | M | N |
| P13C-S2-T14 | VAT-inclusive display (edge case 21) | Accountant confirms split | owner input | S | N |

### P14 (21)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P14-S2-T01 | Isolated code runner (Judge0 CE or Piston, separate container) and server grading | Escape tests fail to escape; hidden tests never returned | owner decision (cost, host) | L | N |
| P14-S2-T02 | Family `sql_query` (sql.js plus server SQLite check) | Result-set equality grader | P14 T4 | M | N |
| P14-S2-T03 | Families `numeric_calc` and `expression` (SymPy) | New dependency entry; tolerance grader | P14 T4 | M | N |
| P14-S2-T04 | Families `chart_read` and `diagnosis_logs` with seeded generators | Same seed same instance | P14 T3 | M | N |
| P14-S2-T05 | Families `case_micro_decision`, `writing_task`, `estimation_fermi` (AI rubric) | Rubric levels stored; budget used | P14 T4, P08 T1 | L | N |
| P14-S2-T06 | Family `design_critique` (hotspots) | Key stays on server | P14 T4 | M | N |
| P14-S2-T07 | Family `flashcard_recall` linked to FSRS | Review item per card | P03 T10 | S | N |
| P14-S2-T08 | Mutation check in the validator (A3) | Wrong solutions must fail a test | P14 T7 | M | N |
| P14-S2-T09 | Nightly `ItemStats` refresh and retire or repair flags | Items flagged under p 0.15 or over 0.97 | P14 T13 | M | N |
| P14-S2-T10 | Adaptive selection, band 0.70 to 0.85, behind `PRACTICE_ADAPTIVE` (ADR-P14-004) | Selection test on simulated learners | P14 T13, T14 | L | N |
| P14-S2-T11 | Modes: Daily Drill and Skill Sprint | Streak-eligible drill | P14-S2-T10 | M | N |
| P14-S2-T12 | Course Practice link inside the Player | Link from lesson to items | P01 T11 | S | N |
| P14-S2-T13 | Exam Prep mode from a certification blueprint | Timed mock | P15 T10 | M | N |
| P14-S2-T14 | Interview Prep mode | Coding, case, behavioural rubric | P14-S2-T05 | M | N |
| P14-S2-T15 | Boss Set, Kata Ladder, Fix-the-bug Friday, Challenge of the Day | Same seed for all on Challenge | P14-S2-T10 | M | N |
| P14-S2-T16 | Solution gallery (opt-in, anonymised) | Opt-in test | P14-S2-T01 | M | N |
| P14-S2-T17 | Learner practice analytics (Elo per concept, weakest concepts) | Page reads real data | P14 T13 | S | N |
| P14-S2-T18 | XP and achievements through P03 rules | No XP for revealed solutions | P03 T4 | S | N |
| P14-S2-T19 | Practice Studio: tests editor, AI bulk generate, review queue, item analytics, sets builder | Human review before publish | P14 T10, P08 T7 | L | N |
| P14-S2-T20 | Wire `practice.*` entitlements | Limits tested | P13B-S2-T04 | S | N |
| P14-S2-T21 | Runner sandbox escape and hidden-test leak tests | Tests green | P14-S2-T01 | M | N |

### P15 (6)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P15-S2-T01 | URL and PDF ingestion jobs (rq), scheduled re-ingest | Refuses `metadata_only`; respects robots and terms | P15 T6 | L | N |
| P15-S2-T02 | Duplicate and near-duplicate detection on ingest | Duplicate chunk not stored | P15-S2-T01 | M | N |
| P15-S2-T03 | Hybrid retrieval (keyword plus vector) and rerank | Recall test beats keyword only | P15 T9 | L | N |
| P15-S2-T04 | Learner-facing sources panel on cards and course page | Shows citations; no `metadata_only` text | P15 T8 | M | N |
| P15-S2-T05 | KB Manager screens: rights queue, chunk preview, test retrieval | Staff-only, audited | P15 T11 | M | N |
| P15-S2-T06 | Public library activation check (`KB_PUBLIC_LIBRARY_ENABLED` stays OFF until owner) | Check list passes before any flip | P15 T3 | S | N |

### P16 (15)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P16-S2-T01 | `KnowledgeAsset` model (ADR-P16-005) | Additive migration up, down, up | P15 T4 | M | N |
| P16-S2-T02 | Asset drafting from chunks, human review before approve | Draft stays draft | P16-S2-T01, P08 T2 | L | N |
| P16-S2-T03 | Per-objective asset quota check (gate 5 input) | Gate reports pass or fail | P16-S2-T01 | S | N |
| P16-S3-T04 | Claim-level grounding (gate 1) | Statement share measured | P15 T7 | L | N |
| P16-S3-T05 | Faithfulness judge (gate 2) | Score stored, judge named | P16-S3-T04 | L | N |
| P16-S3-T06 | Overlap guard as gate 3 | Gate uses P15 T8 guard | P15 T8 | M | N |
| P16-S4-T07 | Quality Index field and course page badge behind a flag | Badge only when scored | P16-S3-T05 | M | N |
| P16-S4-T08 | Golden sets and nightly CI regression | Regression run on prompt change | P16 T4 | L | N |
| P16-S4-T09 | Monthly freshness job (cron or rq) | Re-score and repair tickets | P16 T4 | M | N |
| P16-S4-T10 | Admin tabs: canon heatmap, rights queue, repair queue, golden sets | Tabs read real rows | P15-S2-T05 | L | N |
| P16-S4-T11 | Expert panel and practitioner validation bonus | Bonus used by authority score | P16-S4-T10 | M | N |
| P16-S4-T12 | Learner "wrong or outdated" report opens a KB ticket | Fix flows to dependent cards | P15 T4 | M | N |
| P16-S4-T13 | Gate 6 assessment quality (needs P14) | Gate reads item stats | P14-S2-T09 | M | N |
| P16-S4-T14 | Gate 8 accessibility of generated media | Alt text and captions checked | P17-S2-T12 | M | N |
| P16-S4-T15 | Gate 10 outcomes and switch `QUALITY_BAR_MODE` to enforce | Pilot passes; flag flip recorded | P09-S2-T13 | M | N |

### P17 (21)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P17-S2-T01 | Block `code_walkthrough` | vitest EN/AR | P17 T10 | M | N |
| P17-S2-T02 | Block `math_plot` | Same | P17 T10 | M | N |
| P17-S2-T03 | Block `data_story` reveal | Same | P17 T10 | M | N |
| P17-S2-T04 | Block `what_if_slider` | Uses forecast API | P05 T9 | M | N |
| P17-S2-T05 | Block `compare_split` | Same | P17 T10 | M | N |
| P17-S2-T06 | Block `timeline` | Same | P17 T10 | M | N |
| P17-S2-T07 | Block `hotspot_image` | Same | P17 T10 | M | N |
| P17-S2-T08 | Block `analogy_bridge` | Same | P17 T10 | M | N |
| P17-S2-T09 | Block `character_moment` | Same | P17 T10 | M | N |
| P17-S2-T10 | Block `sketchnote_summary` | Same | P17 T10 | M | N |
| P17-S2-T11 | Scene Studio drag editor and op timeline | Edit without JSON | P17 T15 | L | N |
| P17-S2-T12 | Narration and captions, `cards.narration` entitlement (ADR-P17-006) | Captions always on; voice cached | owner Polly decision | L | N |
| P17-S2-T13 | Side-by-side EN/AR mode | Toggle test | P17 T10 | M | N |
| P17-S2-T14 | Meaning judge and back-translation parity (reports `not_run` until built) | Judge result stored | P17 T3 | M | N |
| P17-S2-T15 | Arabic native generation with P15 grounded generator | Generator prompt change tested | P15 T8 | L | N |
| P17-S2-T16 | Playwright snapshots per block, EN and AR | Snapshots green | P09-S2-T03 | M | N |
| P17-S2-T17 | Two more pilot scenes (business with `what_if_slider`, soft skill with `character_moment`) | Fixtures pass checks | P17-S2-T04, T09 | M | N |
| P17-S2-T18 | Today's path and `skip_if_known` (ADR-P17-005) | Path from mastery | P02-S2-T08 | M | N |
| P17-S2-T19 | Beat events into `LearningEvent` | One event per beat | P03 T1, P17 T7 | S | N |
| P17-S2-T20 | Frontend dependency approvals one by one (rough.js, perfect-freehand, Mafs, shiki, lottie or Rive) | Entry per dependency with licence and size | owner | S | N |
| P17-S2-T21 | `cards.*` keys added to the P13B registry seed | Seed test lists them | P13B T2 | S | N |

### P18 (53)
Source: `P18-FULL-PLAN.md` (42 tasks) and its flag activation sequence S0 to S18. The number in `P18-S2-Tnn` is the full-plan task number. Full-plan tasks T1, T14, T15, T17, T19, T23 are the same work as slice-1 P18 T7, T13, T13, T16, T12, T15 and are not counted twice. Full-plan T13 and T16 are in the open branch `feat-p18-t11-t13-ai-routing-kill`.

| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P18-S2-T02 | `check_ai_vault` command | Fails without key; prints counts only | none | S | N |
| P18-S2-T03 | `reencrypt_ai_vault` (dry run default) | Rotate with old and new key | P18-S2-T02 | M | N |
| P18-S2-T04 | `StaffMFAState.encrypted_totp_key` field | Up, down, up on Postgres | PR 140 | S | N |
| P18-S2-T05 | Enrolment stores the TOTP key with `secret_box` (ADR-P18-007) | DB holds placeholder, not the key | P18-S2-T04 | M | N |
| P18-S2-T06 | `encrypt_staff_totp_keys` command | Second run changes nothing | P18-S2-T05 | M | N |
| P18-S2-T07 | Scrubber patterns and leak sweep test | Canary secret never appears | none | M | N |
| P18-S2-T08 | `is_primary`, `rotation_due_at`, `AITaskRoute.paused` fields | Constraint blocks a second primary | none | M | N |
| P18-S2-T09 | Resolver picks the primary first; set-primary endpoint | Order test with a never-rotated row | P18-S2-T08 | M | N |
| P18-S2-T10 | Postgres test run for T08, T09 and the MFA lock | Result in TESTING.md | P18-S2-T09 | S | N |
| P18-S2-T11 | Probe and discovery use `ai_credentials.resolve()` | Vault-only key counts as configured | none | M | N |
| P18-S2-T12 | Email to all Super Admins after each vault write | Mail failure never fails the write | P18 T7 | M | N |
| P18-S2-T13 | Routes read API with effective chain | Chain equals code default when no row | P18 T11 | S | O |
| P18-S2-T16 | Soft reset of a route | Row stays; code chain used | P18-S2-T13 | S | O |
| P18-S2-T18 | Budgets API | Validation and audit | P18 T7 | M | N |
| P18-S2-T20 | Usage board read API | Totals and ids only, no prompts | P08 T1 | M | N |
| P18-S2-T21 | `/admin/security` MFA enrol pages | Recovery codes shown once | PR 140 | M | N |
| P18-S2-T22 | Step-up modal retry once | Test | P18-S2-T21 | S | N |
| P18-S2-T24 | Credentials tab | Secret field cleared after submit | P18-S2-T09, T22 | M | N |
| P18-S2-T25 | Test, Discover and Model Routing tabs | Keyboard reorder | P18-S2-T13, T16 | M | N |
| P18-S2-T26 | Budgets, Kill switches and Rotation tabs; shared "AI is paused" message | Message in EN and AR | P18-S2-T20 | L | N |
| P18-S2-T27 | Django admin for vault models, no secret field | Add refused | none | S | N |
| P18-S2-T28 | Launch-state API (read only) | Super admin only | none | M | N |
| P18-S2-T29 | Launch-state card on feature flags page | Pass and fail rows | P18-S2-T28 | S | N |
| P18-S2-T30 | `go_live_preflight --flag NAME` | PASS or FAIL per flag | P18-S2-T28 | M | N |
| P18-S2-T31 | Provider adapter interface behind `AI_MULTI_PROVIDER_ENABLED` | Private IP and redirect refused | P08 T1 | L | N |
| P18-S2-T32 | Adapter openai and openai_compatible | Fake-server tests | P18-S2-T31 | M | N |
| P18-S2-T33 | Adapter anthropic (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T34 | Adapter google_gemini (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T35 | Adapter azure_openai (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T36 | `feature_switches.py` map of `PlatformSettings.feature_*` | Every field mapped | P13B-S2-T12 | M | N |
| P18-S2-T37 | `audit_feature_wiring` report mode | Finds a planted gap | P18-S2-T36 | M | N |
| P18-S2-T38 | `--strict` mode and allow-list | Fails on a missing wire | P18-S2-T37 | M | N |
| P18-S2-T39 | Static scan: no `coming soon`, `TODO`, `lorem`, `mock` in shipped paths | Scan finds a planted word | none | S | N |
| P18-S2-T40 | `docs/LAUNCH_STATE.md` and a test that every flag is listed | Test fails on an unlisted flag | P18-S2-T28 | S | N |
| P18-S2-T41 | Playwright role matrix (Free, Plus, Pro, Org, Super Admin), EN and AR | No 404, 500 or raw key | P09-S2-T03, P18-S2-T38 | L | N |
| P18-S2-T42 | Two-client hot rotation test | Both clients rebuild | P18-S2-T09 | S | N |

Activation steps (owner or Lead runs them; each is a task because the pack gate needs the state, not only the code). All need the deploy sheet, a backup first, and the rollback in `P18-FULL-PLAN.md` section 5.

| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P18-S2-A01 | S1 set `AI_CREDENTIALS_MASTER_KEY` on the server | `check_ai_vault` PASS | P18-S2-T02, owner | S | N |
| P18-S2-A02 | S2 `ORIGIN_CHECK_MODE` log to enforce after 7 clean days | No real client blocked | P09 T4 | S | N |
| P18-S2-A03 | S3 `ADMIN_MFA_REQUIRED=true` | Two super admins enrolled, break-glass tried on staging | P18-S2-T04 to T06, T21 | M | N |
| P18-S2-A04 | S4 first credential added, tested, discovered | Audit row and alert mail seen | P18-S2-T12 | S | N |
| P18-S2-A05 | S5 `AI_VAULT_ENABLED=true` | Probe shows `source: vault` | P18-S2-A01, A03, T11 | S | N |
| P18-S2-A06 | S6 `AI_MULTI_PROVIDER_ENABLED=true` | Owner names providers; adapters pass | P18-S2-T32 | S | N |
| P18-S2-A07 | S7 `AI_BUDGET_V2_ENABLED=true` | 7 days of usage rows match | P18 T12, P18-S2-T20 | S | N |
| P18-S2-A08 | S8 `AI_VAULT_STRICT=true` | 7 days with no fallback warning | P18-S2-A05 | S | N |
| P18-S2-A09 | S9 kill-switch drill on staging | Paused message in EN and AR | P18 T13 | S | N |
| P18-S2-A10 | S10 `ENTITLEMENTS_ENFORCE=true` | Wiring tasks merged; strict matrix green | P13B-S2-T01 to T07, P18-S2-T38 | M | N |
| P18-S2-A11 | S11 `JOURNEY_V2_ENABLED=true` | Done: ON live | none | S | L |
| P18-S2-A12 | S12 `KB_GROUNDING_ENABLED=true` | KB chunks ingested; overlap test passes | P18-S2-A05 | S | N |
| P18-S2-A13 | S13 `SIM_ENGINE_V2_ENABLED=true` | Done: ON live | none | S | L |
| P18-S2-A14 | S14 `ORDER_REF_V2`, `PROMO_ENGINE_V2`, `RECEIPTS_ENABLED`, one at a time, manual provider only | Checkout walk-through | P07 T2, T7, T12 | M | N |
| P18-S2-A15 | S15 `PUBLISH_FLOOR_MODE=block` | Pilot catalogue passes the 35-card floor | P16 T8 | S | N |
| P18-S2-A16 | S16 `PAYMENTS_ENABLED` (HARD STOP: sandbox E2E and Mastercard inputs first) | Owner decision | P07-S2-T12 | M | N |
| P18-S2-A17 | S18 Bedrock IAM role, last | Staging proof with env keys unset | owner, all above stable 7 days | M | N |

Not a task: S17 `KB_PUBLIC_LIBRARY_ENABLED` stays OFF by design (pack section 5).

## 4. PART B items left out, with the reason

| Item | Reason |
|---|---|
| P01 B1 to B4 (materialised progress already decided; Bloom colours; goal and weekly budget; "you are here") | ADR-P01-003 decided B1. The others have no ADR that sets a slice task. |
| P02 B2 item-analysis dashboard | ADR-P02-006: later, not scheduled. |
| P04 B (PySD, SimPy, Mesa) | ADR-P04-002 import only; ADR-P04-003 benchmark task is P04-S2-T14; ADR-P04-004 Mesa deferred. |
| P05 B1 domain proposals | ADR-P05-008 lists decisions for later; the packs are P05-S3-T24. |
| P06 B1 passkeys | ADR-P06-002 chooses staff TOTP first; no slice task set. |
| P07 B Metabase, org seats, listmonk | ADR-P07-007: not in slice 1 or 2. Seats are P13B-S2-T13. |
| P08 B LiteLLM, golden briefs | No ADR sets a slice task. |
| P17 B1 to B5 | ADR-P17-007: later, nothing scheduled. |

## 5. Whole-pack counts at tag -6 (slice 1 plus slice 2 and later)

| Phase | Total | Live | Flag off | Merged, not deployed | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 0 | 1 | 6 |
| P02 | 27 | 10 | 0 | 0 | 0 | 17 |
| P03 | 37 | 2 | 2 | 3 | 1 | 29 |
| P04 | 25 | 9 | 0 | 0 | 0 | 16 |
| P05 | 42 | 6 | 0 | 6 | 0 | 30 |
| P06 | 29 | 8 | 1 | 0 | 0 | 20 |
| P07 | 46 | 2 | 5 | 0 | 2 | 37 |
| P08 | 35 | 2 | 3 | 0 | 2 | 28 |
| P09 | 27 | 7 | 0 | 0 | 0 | 20 |
| P10 | 21 | 5 | 0 | 0 | 0 | 16 |
| P11 | 14 | 1 | 0 | 0 | 0 | 13 |
| P12 | 23 | 10 | 2 | 0 | 0 | 11 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 1 | 0 | 19 |
| P13C | 36 | 11 | 0 | 0 | 3 | 22 |
| P14 | 36 | 11 | 0 | 0 | 3 | 22 |
| P15 | 17 | 7 | 2 | 1 | 0 | 7 |
| P16 | 23 | 7 | 0 | 0 | 0 | 16 |
| P17 | 38 | 0 | 4 | 5 | 2 | 27 |
| P18 | 69 | 8 | 4 | 0 | 5 | 52 |
| Total | 616 | 124 | 26 | 16 | 19 | 431 |

Check: 124 + 26 + 16 + 19 + 431 = 616. Slice 1 alone: 254 tasks, 122 live (48.0%). Slice 2 and later: 362 tasks, 2 live (P18 activation of two flags already on). Whole pack: 124 of 616 = 20.1% live.

Sizes of the 362 new tasks: S 66, M 196, L 100.

## 6. What was not checked

- No test, build or server was run for this file. Status of each slice-1 task is a reading of merge names, added files and `git grep` at `613e0b3`; where a task spans several PRs it is counted at the state of its latest piece.
- Open PR numbers were not re-read from GitHub. Open work is mapped to tasks by branch name.
- P00, P13A pack Part A and P15 pack Part A were read for scope only through the slice plans and ADRs, not line by line. Items found only in those pack files may be missing from section 3.
- The slice-1 L/F split is a judgement (see section 2 caveats).
