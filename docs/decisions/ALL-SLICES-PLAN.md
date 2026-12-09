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
  - **superseded (X)** = a duplicate of a row that does the same work. It stays in the tables with the id that replaces it and is in no count (added 2026-12-08, round 2 of the plan review). In section 3A the letter `MND` means merged, not deployed.
- Rule for PART B: a PART B item becomes a task only where an ADR in `docs/decisions` sets it as a slice task. No ADR uses the words "in scope". The ADRs that name a Part B item as a later slice task are ADR-P03-006, ADR-P03-007, ADR-P07-007 (win-back sending, send log, holdout), ADR-P13B-006 (counter benchmark), ADR-P14-004, ADR-P09-001 to 004 (decide, plan), ADR-P11-001 to 003, ADR-P12-005. The other PART B items are listed in section 4 with the reason they are left out.

## 2. Slice 1 status (254 tasks, ids as in the slice plans)

Refreshed 2026-12-08 against main `cb6840f` (tracker, `docs/decisions/REMAINING-QUEUE.md` has the method). L, F and the old M rows are the tag -6 reading of 2026-12-07. Rows that moved to M since then were found on main with `git log` and `git grep`; the commit or PR is in the Task ids column. No branch is open any more (every earlier O branch is merged), so O is 0; tasks that were O and have no code on main went back to N.

L = live, F = flag off, M = merged not deployed (on main, not live), O = open PR (branch with commits), N = not started.

| Phase | L | F | M | O | N | Task ids |
|---|---|---|---|---|---|---|
| P00 | 4 | 0 | 0 | 0 | 0 | L: R, F01, F02, F03 |
| P01 | 11 | 0 | 1 | 0 | 0 | L: T1 to T11. M: T12 (`6fb28f6c`, `1af3f86f`) |
| P02 | 10 | 0 | 0 | 0 | 5 | L: T1 to T9, T15. N: T10 to T14 |
| P03 | 2 | 2 | 4 | 0 | 13 | L: T3, T8. F: T1, T2 (`learning_events` off). M: T5, T9, T20, T18 (PR 271 `6bcbc365`). N: T4, T6, T7, T10 to T17, T19, T21 |
| P04 | 9 | 0 | 0 | 0 | 1 | L: T1 to T5, T7 to T10. N: T6 |
| P05 | 6 | 0 | 9 | 0 | 2 | L: T1 to T6. M: T7, T8, T9, T11, T12, T16 (T16 partly: presentation seed in -6, advisors seed on main), T10 (`6b98bc9a`), T13 (`31a175b5`), T14 (`b1553f9c`). N: T15, T17 |
| P06 | 8 | 1 | 0 | 0 | 1 | L: T1, T2, T4 to T9. F: T10 (MFA code live, `ADMIN_MFA_REQUIRED` off). N: T3 |
| P07 | 2 | 5 | 2 | 0 | 6 | L: T6, T9. F: T2, T7, T8, T10, T12. M: T11 (PR 239 `e283183b`), T14 (PR 263 `efa0f203`). N: T1, T3, T4, T5, T13, T15 |
| P08 | 2 | 3 | 2 | 0 | 3 | L: T1, T9. F: T2, T4, T5. M: T3, T6 (PR 278 `4409963e`). N: T7, T8, T10 |
| P09 | 7 | 0 | 0 | 0 | 2 | L: T1, T2, T3, T5, T6, T8, T12. N: T4, T7 |
| P10 | 5 | 0 | 0 | 0 | 1 | L: T1, T2, T3, T4, T6. N: T5 |
| P11 | 1 | 0 | 0 | 0 | 2 | L: T11. N: T9, T10 |
| P12 | 10 | 2 | 0 | 0 | 1 | L: T1 to T8, T10, T12. F: T9 (rq unit), T11 (timer), both owner-run on the host. N: T13 |
| P13A | 1 | 0 | 0 | 0 | 12 | L: T1 (via `billing` 0005). N: T2 to T13. 17 owner pricing inputs wait |
| P13B | 2 | 2 | 0 | 0 | 3 | L: T1, T2. F: T3, T4 (engine acts only behind `entitlements.enforce`). N: T5, T6, T7 |
| P13C | 11 | 0 | 6 | 0 | 5 | L: T1, T2, T5 to T10, T14, T16, T17. M: T11, T12 (PR 274 `ebd4d3db`), T18 (PR 274 `098a91d1`), T3 (`b4cc513e`), T4 (`99b871a2`), T13 (`bf065a68`) (PR 307). N: T15, T19 to T22 |
| P14 | 11 | 0 | 3 | 0 | 1 | L: T1 to T11. M: T12 (`practice/v2/history/`), T13 (PR 277 `ad715cfe`), T15 (`b5da7201`). N: T14 (no mastery or event hook found in `practice/`) |
| P15 | 7 | 2 | 1 | 0 | 1 | L: T1, T2, T4, T5, T7, T10, T11. F: T3, T8. M: T6. N: T9 |
| P16 | 7 | 0 | 0 | 0 | 1 | L: T1 to T7. N: T8 |
| P17 | 0 | 4 | 6 | 0 | 7 | F: T1 to T4 (`EXPERIENCE_ENGINE_ENABLED` off). M: T5, T6, T7, T9, T10, T13 (PR 259 `7e858459`). N: T8 (PR 259 built the map in the client, `exploreTree.ts`; the `journey/map/` endpoint is not on main), T11, T12, T14 to T17 |
| P18 | 6 | 4 | 4 | 0 | 2 | L: T1, T2, T3, T6, T9, T15. F: T4, T5, T8, T10 (vault off). M: T11, T13 (`a4488921`, `f97a3cda`), T12 (PR 270 `11442798`), T7 (PR 336: real step-up replaced the stub). N: T14 (ADR-P18-008 says skip Redis), T16 |
| Total | 122 | 25 | 38 | 0 | 69 | 254 |

Caveats: the L/F split is a judgement. A staff page or data model with no flag is counted live. A library that nothing calls yet is counted flag off. P18 T4, T5, T8, T10 would be live if `AI_CREDENTIALS_MASTER_KEY` and `AI_VAULT_ENABLED` were set; they are not. P18 T1 of the old AI-control plan (step-up) is P18 T7 here; it was N at tag -6 and is M since PR 336 (2026-12-08); the full plan's T1 is the same work.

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
| P01-S2-T01 | Lesson start screen (objectives, Bloom verb, time) and end screen (takeaways, mastery, next lesson) | vitest EN and AR, RTL class guard green | P01 T11 | M | M (PR 310, `994d7eda`) |
| P01-S2-T02 | Review mode toggle: flip-grid of completed lessons | Toggle shows completed cards only; test | P01 T11 | M | M (PR 310, `56bce8ee`) |
| P01-S2-T03 | Mobile sidebar as bottom sheet (`ui/drawer.tsx` exists) | Sidebar opens as sheet under 768 px; test | P01 T11 | S | M (PR 310, `4bbec376`) |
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
| P02-S2-T06 | Feedback contract in the UI: why, link back to teaching card, next step | Payload has `next_step` and `mastery_delta`; UI shows it | P02 T4 | M | M (PR 296, `1a79f58c`) |
| P02-S2-T07 | Confidence-based marking UX (ADR-P02-002) | Confidence 1 to 4 captured without extra click on correct paths | P02 T10 | M | M (PR 296, `bd6038b6`) |
| P02-S2-T08 | Skip-if-known diagnostic pre-check at course start | Concepts with p >= 0.85 mark worked examples optional | P02 T8 | M | M (PR 296, `d5e69432`) |
| P02-S2-T09 | Final assessment draws items by objective coverage (each objective >= 2 items) | `CourseAssessment` blueprint test | P02 T12 | M | N |
| P02-S2-T10 | Question bank (`QuestionItem` or `Card.is_bank_item`, new ADR) and >= 3 variants per objective | Bank rows with objective, concept, bloom, difficulty | P02 T12 | L | N |
| P02-S2-T11 | Server-side code grading runner for certificate-relevant scores (ADR-P02-001 tier 2) | Hidden tests never reach the client; runner limits tested | P14-S2-T01 | L | N |
| P02-S2-T12 | Rebuild pilot courses with variants and prove the mastery gate with remediation | Gate test: bad lesson blocked, remediation path shown | P02 T12, T13 | M | N |

### P03 (16)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P03-S2-T01 | Skill tree API and page (React Flow) from `Concept` and `ConceptMastery` | Renders from real data, EN/AR | P02 T8 | L | M (PR 284, `f9f8700b`) |
| P03-S2-T02 | Career ladder from `ProfessionProfile` and `careers` | Ladder page reads real rows | P04 T7 | L | N |
| P03-S2-T03 | Achievements as evidence rules | Rule on `LearningEvent` awards one badge once | P03 T1, T2 | M | M (`4f625ea8`) |
| P03-S2-T04 | Challenge types: daily review, seeded simulation | Challenge row completes from the event | P03 T13, P05 T14 | M | N |
| P03-S2-T05 | Weekly leagues: `League`, `LeagueMembership`, rq reset (ADR-P03-006) | Groups of about 30, promotion and relegation test | P03 T8 | L | M (PR 285, `85270bf7`) |
| P03-S2-T06 | 30-day retention test after completion (ADR-P03-002) | Job creates one test item set per completed course | P03 T10 to T13 | M | N |
| P03-S2-T07 | Learner analytics page extension | Page shows review adherence, mastery, time | P03 T1 | M | M (`23c99b81`) |
| P03-S2-T08 | Discussions app: threads, replies, reports | CRUD with permission and tests | P06 T2 | L | M (PR 287, `2f02304c`) |
| P03-S2-T09 | Discussion moderation queue | Reported post reaches queue; audit row | P03-S2-T08 | M | M (PR 287, `2f02304c`) |
| P03-S2-T10 | AI helper in threads | Answers cite the course; budget used | P03-S2-T08, P08 T1 | M | N |
| P03-S2-T11 | Team missions | Roles share one outcome | P05-S2-T20 | L | N |
| P03-S2-T12 | Reminder policy service: caps, quiet hours (ADR-P03-007) | Policy tests; frequency numbers are owner inputs | P03 T13 | M | M (`ca9d03b3`) |
| P03-S2-T13 | Review reminder job | Job honours the policy | P03-S2-T12 | M | N |
| P03-S2-T14 | Rubric grading with anchors for companion (ADR-P03-004) | Anchored levels 0 to 4 stored | P02-S2-T02 | M | N |
| P03-S2-T15 | Companion mode selection in free chat | Mode set by server rules | P03 T16 | S | N |
| P03-S2-T16 | Simulation leaderboards keyed by seed and difficulty (ADR-P03-006) | Boards never mix seeds | P05 T14 | M | N |

### P04 (15 listed, 7 superseded (X), 8 counted)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P04-S2-T01 | superseded by P25-A1-T2 (kind `queue_ops`). Out of the denominator | none | none | none | X |
| P04-S2-T02 | superseded by P25-A1-T7 (kind `population` is the segment adoption and churn case of `agent_market`; reviewer confirms the mapping). Out of the denominator | none | none | none | X |
| P04-S2-T03 | superseded by P25-A1-T3 (kind `stakeholders` = `stakeholder_roleplay`). Out of the denominator | none | none | none | X |
| P04-S2-T04 | superseded by P25-A1-T4 (kind `investigation`). Out of the denominator | none | none | none | X |
| P04-S2-T05 | superseded by P25-A1-T10 (kind `workspace`). Out of the denominator | none | none | none | X |
| P04-S2-T06 | `attribution.py` (decision effect by re-run) | Effect per decision on a fixture | P04 T3 | M | M (PR 298, `2f9090dd`) |
| P04-S2-T07 | `expert.py` expert policies for comparison | Expert wins >= 80% on reference definition | P04 T9 | M | M (PR 298, `0fbea0bd`) |
| P04-S2-T08 | `npc.py` advisor dialogue with knowledge scope | Prompt holds only scoped variables; injection test | P04 T6 | M | N |
| P04-S2-T09 | `rubric.py` anchored grading | Levels 0 to 4 with anchors | P04 T6 | M | N |
| P04-S2-T10 | Remaining 6 evidence rules (repeated_error, explanation_quality, advisor_use_quality, risk_coverage, outcome_vs_expert, improvement_between_attempts) | Each rule has a fixture log test | P04 T7 | L | N |
| P04-S2-T11 | Expression linter and author spec (ADR-P04-001) | Linter rejects non-whitelisted names | P04 T3 | M | M (PR 298, `37299d44`) |
| P04-S2-T12 | AI rival policy (ADR-P04-006) | Rival never changes state outside rules | P04-S2-T08 | M | N |
| P04-S2-T13 | Snapshot retention job (ADR-P04-005) | Old snapshots pruned by rule | P04 T2 | S | N |
| P04-S2-T14 | superseded by P25-A1-T2 (the 1,000-tick benchmark against SimPy, ADR-P04-003, is part of the `queue_ops` task). Out of the denominator | none | none | none | X |
| P04-S2-T15 | superseded by P25-A5-T3 (publish gate wired to status change). Out of the denominator | none | none | none | X |

### P05 (25 listed, 1 superseded (X), 24 counted)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P05-S2-T01 | Marketing pack scenarios 2 and 3 | Playable, balanced, EN/AR | P25-A1-T7, P25-A1-T3 | L | N |
| P05-S2-T02 | Pack 2 Startup and Business Ops | 3 scenarios with expert policy and rubric | P04 T4 | L | N |
| P05-S2-T03 | Pack 3 Finance and Investment | Same gate as pack 2 | P04 T4 | L | N |
| P05-S3-T04 | Pack 4 Sales and Negotiation | Same gate | P25-A1-T3 | L | N |
| P05-S3-T05 | Pack 5 Project Management | Same gate | P25-A1-T2 | L | N |
| P05-S3-T06 | Pack 6 Operations and Support | Same gate | P25-A1-T2 | L | N |
| P05-S3-T07 | Pack 7 Software Incident Response | Same gate; Gate pack | P25-A1-T4, P25-A1-T10 | L | N |
| P05-S3-T08 | Pack 8 Data Analysis Case | Same gate | P25-A1-T4, P25-A1-T10 | L | N |
| P05-S3-T09 | Pack 9 cross-domain (1, 2, 4 on a shared bus) | Shared bus test | P05-S2-T01, S3-T04 | L | N |
| P05-S2-T10 | Weekly Challenge with leaderboard | Same seed for all; board by seed and difficulty | P05 T14 | M | N |
| P05-S2-T11 | Tournaments with brackets (admin set) | Bracket test | P05-S2-T10 | M | N |
| P05-S2-T12 | Skill trees and career paths for simulations | Level unlock needs verified competency | P03-S2-T01, T02 | M | N |
| P05-S2-T13 | Studio editor: variables, equations, linter, live chart | Edit and save a draft definition | P04-S2-T11 | L | N |
| P05-S2-T14 | Studio causal map and playtest mode | Debug overlay shows hidden variables | P05-S2-T13 | L | N |
| P05-S2-T15 | superseded by P25-A6-T2 (version diff, publish, rollback; sessions keep the pinned version through P25-A0-T2). Out of the denominator | none | none | none | X |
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
| P06-S2-T04 | Admin notifications channel (severity, category, dedup, status) | Inbox shows and acks | P06 T9 | M | M (PR 311, `6fa0cacd`) |
| P06-S2-T05 | Export controls: rq job, reason, step-up, watermark, signed link | Download audited | P06 T7 | L | N |
| P06-S2-T06 | User directory and detail tabs | Masked PII by default | P06 T2 | L | N |
| P06-S2-T07 | User actions: suspend, force logout, reset progress, re-issue certificate | Each needs permission, reason, audit | P06-S2-T06 | M | N |
| P06-S2-T08 | `AdminModule` registry drives sidebar | Module hidden if disabled or health fails | P06 T9 | M | M (PR 311, `3e620858`) |
| P06-S2-T09 | Kill-switch flags with reason and notification | Toggle audited | P06 T5 | S | M (PR 311, `74a44027`) |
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
| P07-S2-T09 | Missing i18n key CI check and fix of `landing.topics.viewAll` | CI fails on a missing AR key | P09 T2 | S | M (PR 295, `e1465c13`) |
| P07-S2-T10 | Link governance: block `javascript:`, open redirects | Validator tests | P07-S2-T07 | S | N |
| P07-S2-T11 | Promo codes: batch generation, stacking rule, impact preview, brute-force limit | Race-safety test passes | P07 T7 | M | M (PR 295, `7bf3aa21`) |
| P07-S2-T12 | Mastercard hosted checkout adapter (owner inputs first) | Sandbox E2E green; payments stay off | `06_MASTERCARD_GATEWAY_INPUTS.md` | L | N |
| P07-S2-T13 | Webhook framework: signature, replay window, idempotent, dead-letter | Out-of-order test | P07 T5 | L | N |
| P07-S2-T14 | Payment funnel events | Events from pricing to receipt | P03 T1 | M | M (PR 295, `dee6387b`) |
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
| P08-S2-T11 | Search-query log | Stored without user text identity | P08 T8 | M | M (PR 314, `f2807b09`) |
| P08-S2-T12 | Content calendar suggestion | Calendar from ranked opportunities | P08-S2-T10 | M | N |
| P08-S2-T13 | Course health job: stale content, weak completion, bad questions | Report row per course | P08 T8 | M | M (PR 314, `5d653f69`) |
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
| P08-S2-T24 | Arabic intent tests for the agent | 20 Arabic briefs parse | P08 T2 | S | M (PR 314, `a36613e0`) |
| P08-S2-T25 | Practice and KB tools (`draft_practice_templates`, KB search) | Draft only | P14-S2-T08, P15 T7 | M | N |

### P09 (18)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P09-S2-T01 | Trivy and Semgrep in CI | Fails on high or critical unless ADR | none | M | N |
| P09-S2-T02 | `pip-audit` and `npm audit` triage gate | Gate with allow-list | none | S | M (PR 294, `e5ccdcd8`) |
| P09-S2-T03 | Playwright suite on staging (ADR-P09-004): signup, enroll, lesson, review, sim, checkout sandbox, admin MFA | Suite green | P12-S2-T01 | L | N |
| P09-S2-T04 | Playwright synthetic runner with a dedicated account | Never touches real payments or learners | P09-S2-T03 | L | N |
| P09-S2-T05 | Internal broken-link crawler | Crawl report | P09-S2-T04 | M | N |
| P09-S2-T06 | Raw i18n key detector in synthetic checks | Detects a planted key | P09-S2-T04 | S | N |
| P09-S2-T07 | Results to `TestRun` and `CheckResult`; failures open an Issue and a notification | Dedup and severity | P12 T5 | M | N |
| P09-S2-T08 | Quality and Issues center page | List, owner, recurrence, run check now | P09-S2-T07 | L | N |
| P09-S2-T09 | Security mentor detection rules and schedule | Rule fires on simulated brute force | P06 T4 | L | N |
| P09-S2-T10 | Pre-approved automatic containment policy | Time-limited, audited | P09-S2-T09 | M | N |
| P09-S2-T11 | System health: CPU, disk, slow queries, queues, TLS expiry, cron, backup age | Page shows each | P09 T1 | M | M (PR 294, `20b7bac0`) |
| P09-S2-T12 | Incident model and page | Timeline, owner, follow-ups | P06 T9 | M | N |
| P09-S2-T13 | Release health per deploy | Page per release sha | P12 T8 | S | N |
| P09-S2-T14 | Bundle size budget in CI | CI fails over budget | none | S | M (PR 294, `de07655c`) |
| P09-S2-T15 | Backup restore drill automation, RPO and RTO (ADR-P09-003) | Drill result recorded | none | M | N |
| P09-S2-T16 | OWASP ZAP baseline scans on staging (ADR-P09-002) | Scheduled run report | P12-S2-T01 | M | N |
| P09-S2-T17 | Metrics stack decision and first dashboards (ADR-P09-001) | Decision recorded; one dashboard | none | S | N |
| P09-S2-T18 | CSP report-only then enforced; security headers | Report-only live, enforce after a clean week | none | M | N |

### P10 (15 listed, 2 superseded (X), 13 counted; T01, T06 and T15 are MND, merged in PR 300 after tag -6)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P10-S2-T01 | Capstone item type that points at a simulation template, with the gate | Program completes only after the capstone | P10 T2, P04 T5 | M | MND |
| P10-S2-T02 | Diploma sim-verified rule replaces the T4 stub | Rule uses `SimulationCertificate` | P04 T8, P13B T6 | M | N |
| P10-S2-T03 | Program certificate PDF with Arabic text, verify route, email | PDF renders Arabic; verify page works | owner font decision, P10 T4 | L | N |
| P10-S2-T04 | Admin program builder (tree, order, preview) | Create and publish a program in the admin shell | P06 T9, P10 T1 | L | N |
| P10-S2-T05 | Paid programs: `Bundle.program` FK, order, grant on verified payment | Grant only after verified payment | P07 T10, P13B-S2-T09 | L | N |
| P10-S2-T06 | `ProgramSession` with pre-work links and materials | Session CRUD, EN/AR | P10 T1, P06 T2 | M | MND |
| P10-S2-T07 | superseded by P19-A8-T3 (attendance model, manual override, QR check-in). Out of the denominator | none | none | none | X |
| P10-S2-T08 | superseded by P19-A7-T1, P19-A7-T3 and P19-A7-T4 (assignments with rubric, grading queue, AI suggestion). Out of the denominator | none | none | none | X |
| P10-S2-T09 | Instructor view: roster, attendance, grading queue, cohort analytics (overlaps P19-A2-T4 and P19-A6-T4; kept as one row, built as those two) | Needs instructor permission | P06-S2-T01, P19-A8-T3 | L | N |
| P10-S2-T10 | Spaced review items after a session | Items created once per session | P03 T12 | M | N |
| P10-S2-T11 | Recipe consumer: generation prompt follows `lesson_recipe` | Generated course matches recipe | P10 T5, P02 T13 | M | N |
| P10-S2-T12 | Recipe in Studio defaults and quality check | New lesson starts from recipe | P07-S2-T01 | M | N |
| P10-S2-T13 | Cohort leaderboard and team missions (ADR-P10-005 Part B) | Board per cohort | P05-S3-T20 | L | N |
| P10-S2-T14 | `completion_rules` keys for attendance, assignment, final assessment | Validator allows them once sessions exist | P19-A8-T3 | S | N |
| P10-S2-T15 | Combined "my certificates" list and public program verify route (ADR-P10-002) | One list for course, sim and program certificates | P10 T4 | M | MND |

### P11 (11)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P11-S2-T01 | Landing redesign through CMS sections (hero, count-up stats, categories, footer logo) | No layout shift; LCP under 2.5 s on 4G | P07-S2-T08 | L | N |
| P11-S2-T02 | Consistency pass on Player, Review, Sim command center, Debrief, Skill tree, Career | One card system; reduced-motion fallback | P03-S2-T01 | L | N |
| P11-S2-T03 | axe-core checks in Playwright for key pages | Zero serious violations | P09-S2-T03, P11 T10 | M | N |
| P11-S2-T04 | RTL screenshot tests EN/AR for key pages | Snapshots committed | P09-S2-T03 | M | N |
| P11-S2-T05 | Lazy load Monaco, Sandpack, Pyodide, Excalidraw, React Flow, Recharts; image optimisation | Route chunks smaller; budget green | P09-S2-T14 | M | N |
| P11-S2-T06 | Empty and error states with next actions; remove "coming soon" text | Static scan finds none | P18-S2-T39 | M | M (PR 286, `4459461b`) |
| P11-S2-T07 | Motion language of 3 to 4 patterns tied to learning events (ADR-P11-001) | Patterns documented and used in 3 places | P11 T9 | M | N |
| P11-S2-T08 | Onboarding tour with driver.js for Player and sim center (ADR-P11-002) | Tour once per user; skippable | P01 T11 | M | N |
| P11-S2-T09 | UX consistency audit (ADR-P11-003 slice 2): top 15 fixes by impact and effort | Ranked list file | none | M | M (PR 286, `947d5691`) |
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
| P12-S2-T09 | Release report template with evidence and owner decisions | Used by one release | P12 T4 | S | M (PR 302, `74701dab`) |
| P12-S2-T10 | 24 h post-release watch with thresholds and alert | Alert test | P12 T8 | M | M (PR 302, `512f01ee`) |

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
| P13B-S2-T02 | Wire `ai_coach` chat, help, tutor | Same | P13B T4 | M | M (PR 304, `610806e6`) |
| P13B-S2-T03 | Wire simulations start (legacy and v2) | Free tutorial still open | P13B T4 | M | M (`0d5fcc9`, main only) |
| P13B-S2-T04 | Wire practice submit (`practice.items_per_day`) | Limit tested | P13B T4 | S | M (PR 304, `aa0b6ae7`) |
| P13B-S2-T05 | Wire sandbox execute | Limit tested | P13B T4 | S | M (PR 304, `09fc2282`) |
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
| P14-S2-T04 | Families `chart_read` and `diagnosis_logs` with seeded generators | Same seed same instance | P14 T3 | M | M (PR 299, `9c770bf2`) |
| P14-S2-T05 | Families `case_micro_decision`, `writing_task`, `estimation_fermi` (AI rubric) | Rubric levels stored; budget used | P14 T4, P08 T1 | L | N |
| P14-S2-T06 | Family `design_critique` (hotspots) | Key stays on server | P14 T4 | M | M (PR 299, `9c770bf2`) |
| P14-S2-T07 | Family `flashcard_recall` linked to FSRS | Review item per card | P03 T10 | S | N |
| P14-S2-T08 | Mutation check in the validator (A3) | Wrong solutions must fail a test | P14 T7 | M | M (PR 299, `b3c4ec15`) |
| P14-S2-T09 | Nightly `ItemStats` refresh and retire or repair flags | Items flagged under p 0.15 or over 0.97 | P14 T13 | M | N |
| P14-S2-T10 | Adaptive selection, band 0.70 to 0.85, behind `PRACTICE_ADAPTIVE` (ADR-P14-004) | Selection test on simulated learners | P14 T13, T14 | L | N |
| P14-S2-T11 | Modes: Daily Drill and Skill Sprint | Streak-eligible drill | P14-S2-T10 | M | M (`8972bd65`, `3caf7403`) |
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
| P15-S2-T04 | Learner-facing sources panel on cards and course page | Shows citations; no `metadata_only` text | P15 T8 | M | M (PR 305, `f5d3072c`) |
| P15-S2-T05 | KB Manager screens: rights queue, chunk preview, test retrieval | Staff-only, audited | P15 T11 | M | M (PR 305, `deb042c7`) |
| P15-S2-T06 | Public library activation check (`KB_PUBLIC_LIBRARY_ENABLED` stays OFF until owner) | Check list passes before any flip | P15 T3 | S | M (PR 305, `4da1b997`; the flag stays OFF) |

### P16 (15)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P16-S2-T01 | `KnowledgeAsset` model (ADR-P16-005) | Additive migration up, down, up | P15 T4 | M | M (PR 301, `512daf30`) |
| P16-S2-T02 | Asset drafting from chunks, human review before approve | Draft stays draft | P16-S2-T01, P08 T2 | L | N |
| P16-S2-T03 | Per-objective asset quota check (gate 5 input) | Gate reports pass or fail | P16-S2-T01 | S | M (PR 301, `5f4782c3`) |
| P16-S3-T04 | Claim-level grounding (gate 1) | Statement share measured | P15 T7 | L | N |
| P16-S3-T05 | Faithfulness judge (gate 2) | Score stored, judge named | P16-S3-T04 | L | N |
| P16-S3-T06 | Overlap guard as gate 3 | Gate uses P15 T8 guard | P15 T8 | M | M (PR 301, `5f4782c3`) |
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
| P17-S2-T01 | Block `code_walkthrough` | vitest EN/AR | P17 T10 | M | M (PR 306, `f4aa53f2`) |
| P17-S2-T02 | Block `math_plot` | Same | P17 T10 | M | M (PR 306, `0b263692`) |
| P17-S2-T03 | Block `data_story` reveal | Same | P17 T10 | M | M (PR 306, `8b18e158`) |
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
| P18-S2-T02 | `check_ai_vault` command | Fails without key; prints counts only | none | S | M (PR 289, `995e19b8`) |
| P18-S2-T03 | `reencrypt_ai_vault` (dry run default) | Rotate with old and new key | P18-S2-T02 | M | N |
| P18-S2-T04 | `StaffMFAState.encrypted_totp_key` field | Up, down, up on Postgres | PR 140 | S | M (`f6d9aaad`) |
| P18-S2-T05 | Enrolment stores the TOTP key with `secret_box` (ADR-P18-007) | DB holds placeholder, not the key | P18-S2-T04 | M | M (PR 336, `d265786a`) |
| P18-S2-T06 | `encrypt_staff_totp_keys` command | Second run changes nothing | P18-S2-T05 | M | N |
| P18-S2-T07 | Scrubber patterns and leak sweep test | Canary secret never appears | none | M | M (`d81ca2b2`) |
| P18-S2-T08 | `is_primary`, `rotation_due_at`, `AITaskRoute.paused` fields | Constraint blocks a second primary | none | M | N |
| P18-S2-T09 | Resolver picks the primary first; set-primary endpoint | Order test with a never-rotated row | P18-S2-T08 | M | N |
| P18-S2-T10 | Postgres test run for T08, T09 and the MFA lock | Result in TESTING.md | P18-S2-T09 | S | N |
| P18-S2-T11 | Probe and discovery use `ai_credentials.resolve()` | Vault-only key counts as configured | none | M | N |
| P18-S2-T12 | Email to all Super Admins after each vault write | Mail failure never fails the write | P18 T7 | M | N |
| P18-S2-T13 | Routes read API with effective chain | Chain equals code default when no row | P18 T11 | S | M (`a4488921`, `f97a3cda`) |
| P18-S2-T16 | Soft reset of a route | Row stays; code chain used | P18-S2-T13 | S | M (`a4488921`, `f97a3cda`) |
| P18-S2-T18 | Budgets API | Validation and audit | P18 T7 | M | N |
| P18-S2-T20 | Usage board read API | Totals and ids only, no prompts | P08 T1 | M | N |
| P18-S2-T21 | `/admin/security` MFA enrol pages | Recovery codes shown once | PR 140 | M | M (PR 336, `1b018bca`) |
| P18-S2-T22 | Step-up modal retry once | Test | P18-S2-T21 | S | M (PR 336, `1b018bca`) |
| P18-S2-T24 | Credentials tab | Secret field cleared after submit | P18-S2-T09, T22 | M | N |
| P18-S2-T25 | Test, Discover and Model Routing tabs | Keyboard reorder | P18-S2-T13, T16 | M | N |
| P18-S2-T26 | Budgets, Kill switches and Rotation tabs; shared "AI is paused" message | Message in EN and AR | P18-S2-T20 | L | N |
| P18-S2-T27 | Django admin for vault models, no secret field | Add refused | none | S | M (`fd828d2f`) |
| P18-S2-T28 | Launch-state API (read only) | Super admin only | none | M | M (`c77d849d`, `633c7226`) |
| P18-S2-T29 | Launch-state card on feature flags page | Pass and fail rows | P18-S2-T28 | S | M (`674af921`) |
| P18-S2-T30 | `go_live_preflight --flag NAME` | PASS or FAIL per flag | P18-S2-T28 | M | N |
| P18-S2-T31 | Provider adapter interface behind `AI_MULTI_PROVIDER_ENABLED` | Private IP and redirect refused | P08 T1 | L | N |
| P18-S2-T32 | Adapter openai and openai_compatible | Fake-server tests | P18-S2-T31 | M | N |
| P18-S2-T33 | Adapter anthropic (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T34 | Adapter google_gemini (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T35 | Adapter azure_openai (only if owner wants) | Same | P18-S2-T31 | M | N |
| P18-S2-T36 | `feature_switches.py` map of `PlatformSettings.feature_*` | Every field mapped | P13B-S2-T12 | M | N |
| P18-S2-T37 | `audit_feature_wiring` report mode | Finds a planted gap | P18-S2-T36 | M | M (`30772677`, report mode only) |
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

## 3A. Next phases P19 to P26 and the Education OS ADR (285 counted tasks)

Added 2026-12-08 on main `dd11b52`. Source: `docs/decisions/NEXT-PHASES-AUDIT-AND-PLAN.md` and its three section files in `docs/decisions/next-audit/` (`AUDIT-P19-P22.md`, `AUDIT-P20-P24-ADR.md`, `AUDIT-P21-P23-P25-P26.md`). Order: `docs/kiro-pack/next/00_SEND_FIRST_OWNER_ORDER.md`. Docs only. No test was run.

- Ids are the ids used in the three audit files. `Pnn-Ann-Tnn` = phase, A-item of the pack file, task. `ADR-Tn` = Education OS ADR. Gate rows (`P19-GATE-S3` to `S7`, `P20-GATE`, `P21-GATE`, `P23-GATE`, `P24-GATE`, `P25-GATE`, `P26-GATE`) and `P23-A8-T1` are tasks too. Round 2 of the plan review (2026-12-08): 276 rows became 285 (3 superseded, 12 added).
- Wave tag in the Title: `[W1]` to `[W5]` from section 2 of the order. `[W3 prop.]` = wave proposed by the audit, not in the order table.
- Size S, M, L as in section 1. Status letters as in section 1. Nothing in this section is live: no code of these phases is in tag `release-20261207-6`, so every row is `N`, `O` or `X` (superseded).
- `O` here means the task is being built on a branch now and has no merged PR yet (W1 start of 2026-12-08). It is not live and not counted live. These ten rows are O: P24-A1-T1, P24-A1-T2, P24-A1-T3, P24-A5-T1, P24-A5-T2, P20-A1-T1, P20-A1-T2, P20-A1-T4, P20-A2-T1, ADR-T1.
- Refresh of 2026-12-08 (tracker, main `cb6840f`): nine of those ten rows are on main and now show `MND` (merged, not live), plus 24 more rows of P19, P20, P23, P24, P25 and P26 that were built after this section was written. P20-A1-T4 went back to `N` (only the `online-now` API is on main, the page is not). No branch with commits is open, so `O` is no longer used; a branch that was only cut and has no commit counts as `N`. Evidence per row is in the St column; the package view is `docs/decisions/REMAINING-QUEUE.md`. `MND` is not live: a row is live only when its code is in a live tag and its flag is on.
- The audit gave no "Done when" for P19, P20, P22 and P24 rows. The text in that column is written from the task title and the section rules (tests, flag off, leak tests). It is a proposal for the reviewer.
- Status letter `X` = superseded: one piece of work has one row. The superseded row stays visible with the id that replaces it and is OUT of every denominator. `MND` = merged to main, not in tag -6, not live.
- Rows superseded (13 in all): P24-A1-T10 by P26-A1-T9; P19-A6-T6 by P10-S2-T14; P19-A8-T6 by P19-A1-T4; P04-S2-T01 by P25-A1-T2, T02 by P25-A1-T7, T03 by P25-A1-T3, T04 by P25-A1-T4, T05 by P25-A1-T10, T14 by P25-A1-T2, T15 by P25-A5-T3; P05-S2-T15 by P25-A6-T2; P10-S2-T07 by P19-A8-T3; P10-S2-T08 by P19-A7-T1, T3 and T4. Build once, under the id that replaces it.
- Scope split, no row removed: P24-A1-T6 keeps course, bundle, grant, tags and segment; cohort enrolment is P19-A4-T3 only. P24-A1-T9 keeps course page and campaigns; the cohort Roster mount is P19-A4-T7 only. P05-S2-T13, T14 and T16 stay (P25-A6-T1 extends T13). P10-S2-T09 overlaps P19-A2-T4 and P19-A6-T4 and is built as those two. P13C-S2-T01 to T14 were compared with P24-A4, P24-A5 and P19-A10: no whole-row duplicate. Partial overlaps kept with an owner each: P13C-S2-T02 (re-price rules, impact preview, approval) and P24-A5-T6 (sale schedule, early bird); P13C-S2-T03 (unified bundles and programs screen) and P24-A5-T7 (same price controls in each screen); P13C-S2-T04 (offers) and P24-A4 (promo codes).
- P10 recount: P10-S2-T01, T06 and T15 are on main (PR 300, merge `a7f06b0`) and not in tag -6, so they are MND, not N. P10 is now 19 rows: 5 live, 3 MND, 11 not started.
- New rows added in this round (12): P24-A1-T11, P26-A0-T1 to T3, P19-GATE-S3 to S7, P20-GATE, P21-GATE, P24-GATE.
- Gate rows are listed in the order: P19-A13-T2 (slices 1 and 2) and P19-GATE-S3 to S7, P20-GATE, P21-GATE, P23-GATE, P24-GATE, P25-GATE, P26-GATE. P22 has P22-A5-T5. The P19 file gives a gate only for slices 1 and 2; S3 to S7 gates are proposals, default taken, owner may change.

### P19 (69 counted; P19-A6-T6 and P19-A8-T6 are shown as superseded and are not counted)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P19-A1-T1 | [W2] `Cohort`, `CohortMember`, kind choices, nullable cohort FKs on `ProgramEnrollment`, `ProgramSession` and `ProgramCertificate`, and ALL THREE unique-constraint swaps (enrollment, session, certificate) in ONE migration | (1) Migration up, down, up, tested only on a restored production dump in a throwaway container, never on the production Postgres instance and never on a staging database on that instance (ADR-T1 rule). (2) The backup id is recorded in the PR and the deploy log before deploy. (3) Down migration works only before the first cohort row exists; this is a hard-stop-1 check for the Lead: once a cohort row exists the migration is irreversible, and the Lead stops and checks before deploying. (4) `ProgramSession.cohort` FK and its constraint exist only here | main | M | MND (PR 332, `0dffd203`) |
| P19-A1-T2 | [W2] Object-scope permission class and queryset helper; `programs.cohort.*` catalogue codes; audit on writes | Test: non-member sees no other cohort; Super Admin sees all | P19-A1-T1, P06 | M | N |
| P19-A1-T3 | [W2] Cohort admin API (create, edit, status, pause, resume) | API tests, audit rows | P19-A1-T1, P19-A1-T2 | M | N |
| P19-A1-T4 | [W2] `recompute`, enroll view, `MyProgramsView` cohort-aware; legacy = default cohort. Includes the security fix: `ProgramSessionsView` filters by the learner's cohort (folded in from P19-A8-T6) | Old tests stay green plus cohort regression tests; test: a learner never gets a join link of another cohort | P19-A1-T1 | M | MND (PR 332, `e387336c`) |
| P19-A1-T5 | [W2] Admin front end `/admin/programs/:id/cohorts/:cid` with 9 tab shells | Vitest EN and AR, nav tests | P19-A1-T3 | M | N |
| P19-A2-T1 | [W3 prop.] `ProgramMaterial` model, visibility, release rules, admin API | Migration, API tests | P19-A1-T1 | M | N |
| P19-A2-T2 | [W3 prop.] Learner materials API with release logic | Leak test: no `instructor` or `internal` row in learner payload | P19-A2-T1 | M | N |
| P19-A2-T3 | [W3 prop.] Learner `/programs/:slug/learn` path on `LessonFlow` and the P17 guided path | Vitest EN and AR | P19-A2-T2, P17 | L | N |
| P19-A2-T4 | [W4 prop.] Instructor `/teach/:cohort` API and page | Role tests | P19-A2-T1, P19-A1-T2, P21 presenter | L | N |
| P19-A2-T5 | [W4 prop.] `lecture_deck` kind and FK after P21 merge | Validator accepts the kind | P21-A1-T3 | S | N |
| P19-A3-T1 | [W4 prop.] `ProgramVersion`, pinning, changelog, offer to running cohort with approval | Items snapshot, no progress row lost | P19-A1-T1 | L | N |
| P19-A3-T2 | [W4 prop.] Brief form and outline generation with citations (draft) | Output stays draft | P15, P16, P18 | L | N |
| P19-A3-T3 | [W4 prop.] Per-session generation job (rq) with status endpoint | Job test | P19-A3-T2, P21-A7-T1, P23-A4-T1 | L | N |
| P19-A3-T4 | [W4 prop.] Wire Quality Bar and richness gate; fix queue with reasons | Failing item listed with reason | P19-A3-T3, P23-A4-T3 | M | N |
| P19-A3-T5 | [W4 prop.] Price band suggestion, read only | Writes no price | P13A | S | N |
| P19-A3-T6 | [W4 prop.] `AIUsageLog` scope and cost fields; log each generation per program | Additive migration; old rows unchanged | main | S | N |
| P19-A3-T7 | [W4 prop.] Builder wizard in the admin | Vitest EN and AR | P19-A3-T2 | L | N |
| P19-A4-T1 | [W2] Cohort-aware signup: free, application queue, invite-only | Tests per mode | P19-A1-T4 | M | N |
| P19-A4-T2 | [W2] Paid cohort signup: `item_type=program` order, grant on verified payment, refund hook, price snapshot | Sandbox order test; payments stay off | P10-S2-T05, P24-A5 | L | N |
| P19-A4-T3 | [W2] Roster adapter registered in the P24 adapter registry (validate, preview, apply, undo): cohort enrolment lives here only | 20-row import then undo | P24-A1-T11, P24-A1-T5, P19-A1-T1 | M | N |
| P19-A4-T4 | [W2] Invitation and first-login 18+ and privacy acceptance | Invited user sees the 18+ prompt | P19-A4-T3, P20 outbox | M | N |
| P19-A4-T5 | [W2] Capacity, waitlist, withdrawal | Tests | P19-A1-T4 | M | N |
| P19-A4-T6 | [W5] `SeatPool` for sponsors, transfer between cohorts | Tests | P19-A9-T2, P19-A4-T5 | L | N |
| P19-A4-T7 | [W2] Public register button and cohort Roster tab (mounts the shared `PeopleImport` component; P24-A1-T9 no longer covers the cohort mount) | Vitest | P19-A4-T1, P19-A4-T3, P24-A1-T8 | M | N |
| P19-A5-T1 | [W3 prop.] `Cohort.default_mailbox` and program mailbox selection | Test | P20-A2 | S | N |
| P19-A5-T2 | [W3 prop.] Program templates EN and AR in the P20 registry | Preview test | P20-A3 | M | N |
| P19-A5-T3 | [W3 prop.] 11 automations as P20 definitions with cohort filter, toggle, stop on pause | Idempotency test | P20-A3, P19-A1-T3 | L | N |
| P19-A5-T4 | [W3 prop.] Send-mode rules: never auto for money, disputes, sponsors | Refusal tests | P20-A5 | M | N |
| P19-A5-T5 | [W3 prop.] `.ics` file for session emails | File opens; ADR if `ics` is added | P19-A8-T1 | S | N |
| P19-A5-T6 | [W5] Inbox reading link (own flag) | Flag test | P20-A4 | S | N |
| P19-A6-T1 | [W4] Learner state machine as read model over Learner 360 | State tests | P20-A1, P19-A1-T4 | M | N |
| P19-A6-T2 | [W4] Join-click tracking redirect for online sessions | Direct URL kept one release | P19-A8-T1 | S | N |
| P19-A6-T3 | [W4] At-risk rules and coordinator tasks | Rule tests | P19-A6-T1, P20-A5 | M | N |
| P19-A6-T4 | [W4] Cohort dashboard API and page, CSV and XLSX export | Numbers match fixtures | P19-A6-T1, P19-A6-T3, P19-A8-T3 | L | N |
| P19-A6-T5 | [W5] Cross-program owner overview and sponsor aggregate report | Minimum group size test | P19-A6-T4, P19-A9-T2 | M | N |
| P19-A6-T6 | superseded by P10-S2-T14 (same completion-rule keys, added once in `rules.py`). Out of the denominator | none | none | none | X |
| P19-A7-T1 | [W4] `Assignment`, `Submission`, `Rubric`, `Grade` models, release and late rules | Migration up, down, up | P19-A1-T1, P19-A8-T1 | L | N |
| P19-A7-T2 | [W4] Submission API (text, link, file, quiz, code), upload limits | Limits decided by owner or coordinator first | P19-A7-T1 | M | N |
| P19-A7-T3 | [W4] Grader queue API and page | Tests | P19-A7-T1, P19-A1-T2 | L | N |
| P19-A7-T4 | [W4] AI rubric suggestion with evidence quotes, never auto-release | Test: no release without staff action | P19-A7-T3, P20-A6, P18 | M | N |
| P19-A7-T5 | [W4] Pre/post assessment and final-exam gate | Tests | P19-A7-T1, P10-S2-T14 | M | N |
| P19-A7-T6 | [W4] Dispute queue and feedback mail through A5 | Tests | P19-A7-T3, P19-A5-T3 | M | N |
| P19-A7-T7 | [W5] Integrity: variants, AI-use declaration | Tests | P19-A7-T2 | S | N |
| P19-A8-T1 | [W2] Session fields: mode, location, recording only (additive). The `ProgramSession.cohort` FK and the session constraint swap are in P19-A1-T1, not here | Additive migration up, down, up; `makemigrations --check` shows no constraint change | P19-A1-T1 | S | N |
| P19-A8-T2 | [W2] Staff session API with cohort scope and audit, Sessions tab | Tests | P19-A8-T1, P19-A1-T2 | M | N |
| P19-A8-T3 | [W2] `Attendance`, manual override, rotating signed QR check-in, rate limit | QR replay test | P19-A8-T1 | M | N |
| P19-A8-T4 | [W2] Post-session survey | Tests | P19-A8-T1 | M | N |
| P19-A8-T5 | [W2] Instructor pre-session checklist | Test | P19-A8-T2 | S | N |
| P19-A8-T6 | superseded by P19-A1-T4 (the cohort filter in the learner sessions view is folded into it). Out of the denominator | none | none | none | X |
| P19-A9-T1 | [W5] Template FK on `ProgramCertificate` (nullable). The cohort FK and the certificate unique-constraint swap are already done in P19-A1-T1; none here | Additive migration up, down, up | P19-A1-T1 | S | N |
| P19-A9-T2 | [W5] `Sponsor` model, agreement status, logo only when signed | Tests | main | M | N |
| P19-A9-T3 | [W5] Issue rules, batch preview and approval, revoke with reason | Tests | P10-S2-T14, P19-A7-T5, P20-A5 | L | N |
| P19-A9-T4 | [W5] Arabic certificate PDF with sponsor logos | Blocked until owner font decision | P10-S2-T03, owner | L | N |
| P19-A9-T5 | [W5] Public verify page: cohort, dates, issuer, sponsors | Tests | P19-A9-T1, P19-A9-T2 | M | N |
| P19-A10-T1 | [W5] Survey summary by AI; suggestions into a draft `ProgramVersion` | Draft only | P19-A8-T4, P19-A3-T1 | M | N |
| P19-A10-T2 | [W5] Manual cost entries and margin dashboard | Read-only on `Order` and `LedgerEntry` | P19-A3-T6, P19-A9-T2 | L | N |
| P19-A11-T1 | [W5] Sponsor pipeline stages, notes, tasks, documents | Tests | P19-A9-T2 | M | N |
| P19-A11-T2 | [W5] AI proposal draft from program data | Draft only | P19-A11-T1, P19-A10-T2 | M | N |
| P19-A11-T3 | [W5] Proposal export, owner downloads | No outbound send | P19-A11-T2 | S | N |
| P19-A12-T1 | [W2 to W5] Eight feature keys, package values, per-wave additions | `audit_feature_wiring` green | P13B | S | N |
| P19-A12-T2 | [W2] One kill-switch key per slice in `MODULES`, default off | Test | main | S | N |
| P19-A12-T3 | [W2, W4] Admin nav group, My Programs, Teaching | `navConfig` and `AdminNav` tests | P19-A1-T5 | M | N |
| P19-A12-T4 | [each slice] Release note per slice with "WHAT THE OWNER WILL SEE NOW" | Note in `docs/releases/` | slice merged | S | N |
| P19-A13-T1 | [W2] Isolation fixtures (two cohorts, every role) and a test per endpoint, written first | Test per endpoint | P19-A1-T1 | M | N |
| P19-A13-T2 | [after W3] Pilot gate script: 20-row import, invitations, 2 QR sessions, guided path, reminders, dashboard | Run output saved | P19-A4, P19-A5, P19-A6, P19-A8 | L | N |
| P19-A13-T3 | [W4] Playwright for seven roles | Spec green | P19-A1 to P19-A8 | L | N |
| P19-GATE-S3 | [W4] Slice 3 gate (proposed; the P19 file gives a gate only for slices 1 and 2, default taken, owner may change): from one brief, an outline and one session are generated with citations; the session passes the Quality Bar and the richness gate; the program stays draft; generation cost is logged per program; a failing item shows in the fix queue with a reason | Screenshots, the `AIUsageLog` rows and test output | P19-A3-T1 to T7 | M | N |
| P19-GATE-S4 | [W4] Slice 4 gate (proposed): one assignment with a rubric is released; a learner submits; the AI rubric suggestion shows evidence quotes and is not released until staff act; a grade dispute reaches the instructor queue; feedback goes through the outbox in approval mode; no answer key reaches a learner payload | Screenshots, leak-test output | P19-A7-T1 to T7, P20-A6 | M | N |
| P19-GATE-S5 | [W5] Slice 5 gate (proposed): a certificate batch is previewed and approved; certificates carry the cohort, template and signed sponsor logos; the public verify page shows cohort, dates, issuer and sponsors; one certificate is revoked with a reason and the verify page shows it; Arabic PDF renders (owner font decision) | Screenshots, test output | P19-A9-T1 to T5 | M | N |
| P19-GATE-S6 | [W5] Slice 6 gate (proposed): survey results are summarised by AI into a draft `ProgramVersion` only; manual cost entries produce a margin dashboard that matches fixtures; no write to `Order` or `LedgerEntry` | Screenshots, fixture output | P19-A10-T1, P19-A10-T2 | S | N |
| P19-GATE-S7 | [W5] Slice 7 gate (proposed): a sponsor moves through the pipeline stages; an AI proposal draft is produced from program data; the owner downloads it; nothing is sent outside; sponsor aggregate report respects the minimum group size | Screenshots, test output | P19-A11-T1 to T3, P19-A6-T5 | S | N |

### P20 (41)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P20-A1-T1 | [W1] Heartbeat endpoint, Redis TTL presence, daily summary job, key `ops.live_tracking`, flag | Fake-clock TTL test, auth, throttle | main | M | MND (PR 324, `6319a0df`) |
| P20-A1-T2 | [W1] Frontend heartbeat hook (visible tab, 60 s, stops on logout) | Vitest | P20-A1-T1 | S | MND (PR 324, `6319a0df`) |
| P20-A1-T3 | [W1] `services/segments.py`, `Segment` model, 8 system segments | Segment tests with data | P20-A1-T1 | L | N |
| P20-A1-T4 | [W1] Admin "Live now" API and page | API test | P20-A1-T1 | M | N (the `online-now` API is on main, PR 324; the page is not) |
| P20-A1-T5 | [W1] Learner 360 API | Tests | P20-A1-T3 | L | N |
| P20-A1-T6 | [W1] Learner 360 page `/admin/users/:id` (`AdminLearner360.tsx`), route, nav | Vitest EN and AR | P20-A1-T5 | L | N |
| P20-A1-T7 | [W2] Remaining segments (stuck, payment failed, abandoned checkout, low quiz, missed sessions) | Tests | P20-A1-T3 | L | N |
| P20-A1-T8 | [W2] Funnels and hour/day heatmap | Tests | P20-A1-T1 | M | N |
| P20-A1-T9 | [W2 outbound, W5 inbound] Communication timeline entries | Tests | P20-A3-T1, P20-A4 | M | N |
| P20-A1-T10 | [W3] At-risk score | Tests | P20-A1-T7 | M | N |
| P20-A1-T11 | [W1] Privacy page text and retention statement | Owner reviews the text (legal text stop) | owner | S | N |
| P20-A2-T1 | [W1] Fix `html=` vs `html_body` bug in `send_email_with_retry`; test it reaches `send_email`. Fixing the bug makes existing notification jobs start sending for real | Test green, own tiny PR. The PR merges only with `PlatformSettings.email_automation_enabled` confirmed OFF on live, and the PR body records that check. Gmail sending also needs the token file on the server (`core.GmailAccount` holds a path). Streak, digest and re-engagement mails have no unsubscribe, consent or send mode until W2 (P20-A3-T3, P20-A5-T1), so they stay off until then | main | S | MND (`ad7b9a8b`) |
| P20-A2-T2 | [W1] `GmailAccount` fields, migration, secret handling (encrypt, fingerprint, never returned), step-up and audit on writes | Leak grep test; credential writes use the shared step-up helper (`force=True`) | P20-A2-T1, P26-A0-T2 | L | MND (PR 338, `1c168397`) |
| P20-A2-T3 | [W1] Adapter interface: Gmail OAuth web flow, SMTP, SES; Send test | Adapter tests | P20-A2-T2 | L | N |
| P20-A2-T4 | [W1] Service-account JSON upload, delegation adapter, checklist text | Stored encrypted, fingerprint only | P20-A2-T2 | M | N |
| P20-A2-T5 | [W1] Add-mailbox UI (4 methods), capabilities, signatures EN and AR, limits, rotate | Vitest | P20-A2-T3, P20-A2-T4 | L | N |
| P20-A2-T6 | [W2] Health: bounces, complaints, auth errors; DNS checker page | Tests | P20-A2-T3 | M | N |
| P20-A2-T7 | [W2] Feature key `ops.mailboxes_max` via P13B | Seed test | P13B | S | N |
| P20-A3-T1 | [W2] `Outbox`, worker, retry, idempotency, throttle, `send_via_outbox()`; old senders call it | Double-send test | P20-A2-T3 | L | MND (PR 335, `7ee7836d`; named `enqueue`) |
| P20-A3-T2 | [W2] Templates, versions, EN and AR, preview, restricted renderer | Renderer escape test | P20-A3-T1 | L | N |
| P20-A3-T3 | [W2] Unsubscribe endpoint, List-Unsubscribe headers, honoured by outbox | Signed-token test | P20-A3-T1 | M | MND (PR 335, `7ee7836d`) |
| P20-A3-T4 | [W2] Automation engine and 6 seeds | Idempotency test | P20-A3-T2 | L | N |
| P20-A3-T5 | [W3] Remaining seed automations | Tests | P20-A3-T4, P19 | L | N |
| P20-A3-T6 | [W2] Manual campaigns: segment, template, mailbox, schedule, approval, report | Tests | P20-A3-T2, P20-A5-T1 | L | N |
| P20-A3-T7 | [W3] AI template drafting | Output stays draft | P20-A3-T2 | M | N |
| P20-A3-T8 | [W2] Bounce and complaint processing into `EmailLog` and `Unsubscribe` | Tests | P20-A3-T3 | M | N |
| P20-A4-T1 | [W5] Fetch (Gmail API, IMAP), dedupe, quote stripping, link to learner | Tests; owner re-consent for `gmail.modify` | P20-A2-T3, owner | L | N |
| P20-A4-T2 | [W5] Classifier with rule overrides for forbidden categories | Refusal test | P20-A4-T1 | M | N |
| P20-A4-T3 | [W5] Grounded draft with sources, confidence, FAQ library | Tests | P20-A4-T2 | L | N |
| P20-A4-T4 | [W5] Inbox UI at `/admin/ops/inbox` | Vitest | P20-A4-T3 | L | N |
| P20-A4-T5 | [W5] Edit-diff feedback into FAQ | Tests | P20-A4-T4 | M | N |
| P20-A5-T1 | [W2] Approval kinds and `SendMode` resolver with hard deny list. No self-approval: the requester of an approval can never approve it (reuse the `ops` self-approval tests) | Deny-list test; test: requester approving their own request is refused | P20-A3-T1 | M | MND (PR 335, `7ee7836d`) |
| P20-A5-T2 | [W2] Approval Center UI | Vitest | P20-A5-T1 | L | N |
| P20-A5-T3 | [W2] Global and per-mailbox pause; daily owner digest | Tests | P20-A5-T1 | M | N |
| P20-A6-T1 | [W3] Visibility and release fields on assessment items, serializer enforcement | Leak tests | main | L | N |
| P20-A6-T2 | [W3] Generator from objectives with key, solution, rubric through Quality Bar | Tests | P20-A6-T1, P16 | L | N |
| P20-A6-T3 | [W3] AI rubric grading with evidence quotes, human releases | Tests | P20-A6-T1 | L | N |
| P20-A6-T4 | [W3] Feedback send via outbox | Tests | P20-A3-T1, P20-A6-T3 | M | N |
| P20-A6-T5 | [W3] Admin "Assessments (cross-content)" page | Vitest | P20-A6-T1 | M | N |
| P20-A7-T1 | [W1] Nav group and route placeholders gated by flags (coordinator lands first) | `navConfig.test.tsx` updated | main | S | MND (PR 329, `e58cfea3`, `246d6b36`) |
| P20-GATE | [W3 to W5] Owner gate (P20 file): (1) the owner connects 2 mailboxes (OAuth plus JSON, or SMTP); (2) "not activated 48 h" and "inactive 7 d" automations run in approve_each mode for real learners; (3) the Inbox shows AI drafts for incoming questions; (4) "Live now" works; (5) one AI-generated assessment with a hidden key is graded and its feedback is sent | URLs, screenshots and test output for each of the five. Item 1 needs owner OAuth sign-in and Workspace admin; item 3 needs P20-A4 (W5) and the `gmail.modify` re-consent | P20-A1-T4, P20-A2-T5, P20-A3-T4, P20-A4-T4, P20-A5-T2, P20-A6-T4, owner | M | N |

### P21 (30)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P21-A1-T1 | [W3] ADR: container course for deck cards vs snapshot cards | ADR in `docs/decisions/` | none | S | N |
| P21-A1-T2 | [W3] `Course.is_internal`; exclude from catalogue, search, sitemap, entitlement, bundle queries | Test: internal course never listed | P21-A1-T1 | M | N |
| P21-A1-T3 | [W3] New app `api/decks`: `LectureDeck`, `DeckCard`, admin, serializers | Migration 0001, model tests | P21-A1-T2 | M | N |
| P21-A1-T4 | [W3] Program deck settings model and admin form | Defaults per spec | P21-A1-T3 | S | N |
| P21-A2-T1 | [W3] Deck grammar validator `services/deck_grammar.py` | Unit test per rule | P21-A1-T3 | M | N |
| P21-A2-T2 | [W3] Hook deck grammar into `quality_bar` | Publish refused on grammar fail | P21-A2-T1 | S | N |
| P21-A3-T1 | [W4] Live block schema (`live_kind` enum, 11 kinds) through the shared registry | Validator tests with server-only keys | P23-A2-T1 | M | N |
| P21-A3-T2 | [W4] Frontend live block components (audience input, presenter result) | Vitest EN, AR, RTL | P21-A3-T1 | L | N |
| P21-A3-T3 | [W4] `public_experience` strips speaker notes and live keys for audience payloads | Leak test | P21-A3-T1 | S | N |
| P21-A4-T1 | [W3] Presenter view `/present/:deckId` | Vitest keyboard flow | P21-A1-T3 | L | N |
| P21-A4-T2 | [W3] Presenter console | Vitest | P21-A4-T1 | L | N |
| P21-A4-T3 | [W4] Audience view `/join/:code` | Vitest, no key in payload | P21-A5-T3 | L | N |
| P21-A4-T4 | [W3] Self-study view as guided sequence | Notes and instructor-only cards hidden | P21-A1-T3 | M | N |
| P21-A5-T1 | [W4] ADR: Django Channels with `channels-redis` vs SSE-only first release | ADR with decision and licence check | none | S | N |
| P21-A5-T2 | [W4] ASGI service, routing, nginx WebSocket proxy, systemd unit, deploy block text | Block reviewed by chat-3; memory test | P21-A5-T1 | L | N |
| P21-A5-T3 | [W4] `LiveSession`, `LiveParticipant`, `LiveResponse`, server-authoritative state, code rotation | Consumer tests | P21-A5-T2 | L | N |
| P21-A5-T4 | [W4] Resync, rate limits, moderation queue for open text | Tests | P21-A5-T3 | M | N |
| P21-A5-T5 | [W4] Fallback 2 s poll endpoint | Test with sockets off | P21-A5-T3 | M | N |
| P21-A5-T6 | [W4 prop.] Offline presenter bundle | Playwright offline | P21-A4-T1 | M | N |
| P21-A6-T1 | [W4 prop.] Room points, team points, streak, badges through `XPRule` | Test: no XP outside rules engine | P21-A5-T3 | M | N |
| P21-A6-T2 | [W5 prop.] Feed attendance, participation, exit ticket into tracking | Rows in Learner 360 | P20-A1, P21-A5-T3 | M | N |
| P21-A7-T1 | [W3] AI deck builder: outline to deck, grounded by KB, Quality Bar gate | Pilot deck passes grammar and gate | P21-A2-T1, P15 | L | N |
| P21-A7-T2 | [W3] Instructor tools: simplify, add example, add interaction, rehearsal, run-of-show | Tests | P21-A7-T1 | L | N |
| P21-A7-T3 | [W4 prop.] PDF handout from static card frames with `reportlab` | Test: no `.pptx` path | P21-A1-T3 | M | N |
| P21-A8-T1 | [W4 prop.] Admin: deck list, approve, publish, instructor, link to `ProgramSession` | Permission tests | P21-A1-T3 | M | N |
| P21-A8-T2 | [W5 prop.] Live monitor and post-lecture report | Numbers match fixtures | P21-A5-T3 | L | N |
| P21-A8-T3 | [W3] Feature keys and kill switch `PROGRAMS_LIVE_DECKS_ENABLED` | `audit_feature_wiring` green | P13B | S | N |
| P21-A9-T1 | [W4 prop.] Load test: 200 simulated audience clients | Result in `docs/` | P21-A5-T3 | M | N |
| P21-A9-T2 | [W4 prop.] Playwright: presenter, console, 3 audience devices, RTL | Spec green | P21-A4-T3 | L | N |
| P21-GATE | [W4 to W5] Owner gate (P21 file): (1) one pilot lecture deck (about 25 cards, about 60 minutes) is generated, edited and published; (2) it is presented live with 10 or more devices joined: polls, quiz, team challenge, exit ticket; (3) the post-lecture report shows the results; (4) the deck appears as self-study in the learners' path | URLs, screenshots and test output for each of the four; load-test result from P21-A9-T1 attached | P21-A1 to P21-A8, P21-A9-T1, P21-A9-T2 | M | N |

### P22 (18)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P22-A1-T1 | [W4] `program_context.py`: cohort-scoped allow-list builder | Canary strings never in context; missing source returns empty block | P19-A1-T4, P19-A2-T2, P19-A6, P20 | M | N |
| P22-A1-T2 | [W4] Inject into `CoachChatView` for active enrollment when `masar.programs` is on | Test | P22-A1-T1 | M | N |
| P22-A2-T1 | [W4] Server role router (Guide, Tutor, Coach) | Client cannot choose role | P22-A1-T2 | M | N |
| P22-A2-T2 | [W4] Tutor hints: levels, release-state output check, no client-supplied card text | Canary tests | P22-A2-T1, P19-A7-T1 | L | N |
| P22-A2-T3 | [W4] Coach: study plan, absence recovery, messages to the Approval Center | No duplicate nudge | P22-A2-T1, P20-A5 | M | N |
| P22-A2-T4 | [W4] Staff assistant: lecture results, at-risk list, follow-up drafts, review cards | Members only, drafts only | P22-A2-T1, P19-A6-T3, P21 | L | N |
| P22-A3-T1 | [W4] Grounded answers with citations; "I don't know" makes a staff inbox item | Citation test | P15 | M | N |
| P22-A3-T2 | [W4] Escalation classifier and fixed responses | Owner wording first | owner | M | N |
| P22-A3-T3 | [W4] Log each Masar message to timeline and `AIUsageLog` with cohort scope | Test | P20-A1, P19-A3-T6 | S | N |
| P22-A4-T1 | [W4] `MasarProgramSettings` model and API with audit | Migration, tests | P19-A1-T1 | M | N |
| P22-A4-T2 | [W4] Enforce settings and daily cap in chat and staff views | One counter, `entitlements.consume` | P22-A4-T1, P22-A2-T1 | M | N |
| P22-A4-T3 | [W4] Feature keys `masar.programs`, `masar.staff_assistant`, kill switch | `audit_feature_wiring` green | P19-A12-T1 | S | N |
| P22-A4-T4 | [W4] Masar controls in the cohort Settings tab | Vitest | P19-A1-T5, P22-A4-T1 | M | N |
| P22-A5-T1 | [W4] Answer-key leak tests with canary strings | Tests | P22-A2-T2 | M | N |
| P22-A5-T2 | [W4] Golden set of 20 questions with expected citations | Owner or coordinator approves questions | P22-A3-T1, owner | M | N |
| P22-A5-T3 | [W4] No-duplicate-nudge test with P20 automations | Test | P22-A2-T3 | M | N |
| P22-A5-T4 | [W4] Escalation and EN/AR tests | Tests | P22-A3-T2 | S | N |
| P22-A5-T5 | [W4] Pilot gate run: 20 answered with citations, zero leaks, 5 follow-ups approved | Run output saved | all P22-A1 to A5 | M | N |

### P23 (19)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P23-A1-T1 | [W2] `docs/content/PATTERNS.md`, 24 patterns | 24 entries reviewed | none | L | N |
| P23-A1-T2 | [W2] `services/card_patterns.py`: registry, validators, `select_pattern` | Unit tests; variety rule | P23-A1-T1 | L | N |
| P23-A5-T1 | [W2 prop.] Objective classifier and objective-to-pattern table | Test per class | P23-A1-T2 | M | N |
| P23-A2-T1 | [W2] Block registry refactor: one table for server and frontend | Existing 7 blocks pass unchanged tests | P17 | M | N |
| P23-A2-T2 | [W2] First element batch, installed libraries only (12 blocks) | Schema, template, EN/AR test, fallback frame per block | P23-A2-T1 | L | N |
| P23-A2-T3 | [W2] Second batch needing new libraries (7 blocks) | `DEPENDENCIES.md` row and licence per library | P23-A2-T1 | L | N |
| P23-A2-T4 | [W5] Heavy blocks (code trace, terminal, graph, map, physics, 3D) | Bundle budget test | P23-A2-T1 | L | N |
| P23-A4-T1 | [W2] Richness scorer, deterministic part | Unit tests | P23-A1-T2 | L | MND (PR 331, `3874c2e5`) |
| P23-A4-T2 | [W2] AI judge with anchored levels, routed through AI Control, cached per card version | Calibration test on exemplars | P23-A4-T1, P18 | L | N |
| P23-A4-T3 | [W2] Gate 11 in `quality_bar.py` (warn mode); `CardExperience.richness` fields | Import-time assert updated; gate shown in admin | P23-A4-T1 | M | MND (PR 331, `3874c2e5`, warn mode) |
| P23-A4-T4 | [W2] Lesson rule: average 80 or more, variety, one interactive element | Test | P23-A4-T3 | S | MND (PR 331, `card_richness.course_findings`) |
| P23-A4-T5 | [W2] Generator loop: card below 75 returns with reasons, bounded retries | Stub generator test | P23-A4-T3 | M | N |
| P23-A3-T1 | [W5] Domain packs as data (11 packs) | Unknown domain falls back | P23-A1-T2 | M | N |
| P23-A6-T1 | [W5] 30 exemplar cards scoring 90 or more | Scores stored | P23-A4-T2 | L | N |
| P23-A6-T2 | [W5] Admin `/admin/content/patterns` | Permission test | P23-A1-T2 | L | N |
| P23-A6-T3 | [W5 prop.] CI regression on exemplar scores | CI job | P23-A6-T1 | M | N |
| P23-A7-T1 | [W5] Diagram style system and tokens, two looks, Arabic typography | Renderer reads tokens | P23-A2-T1 | L | N |
| P23-A8-T1 | [W5 prop.] Playwright EN/AR RTL snapshots, reduced motion, lazy-load budget | Specs green | P23-A2-T2 | L | N |
| P23-GATE | [W5] Three pilot lessons regenerated, cards 75 or more, lessons 80 or more | Release notes with URLs | P23-A4, owner names courses | M | N |

### P24 (36 counted; P24-A1-T10 is shown as superseded and is not counted)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P24-A1-T1 | [W1] Models `ImportBatch`, `ImportRow`, `Contact`, `ConsentRecord`, migration, admin read-only | Model tests | main | M | MND (PR 325, `3e9e837b`) |
| P24-A1-T2 | [W1] Parser: delimiter and header detection, paste, CSV, XLSX, rule-based auto-map | Fixtures: Excel, CSV, messy paste | P24-A1-T1 | M | MND (PR 325, `3e9e837b`) |
| P24-A1-T3 | [W1] Normalizers: email, Egyptian phone to E.164, Arabic and English names, duplicates | Fixtures from the spec | P24-A1-T2 | M | MND (PR 325, `3e9e837b`) |
| P24-A1-T4 | [W1] Preview API with row status and inline fix | Tests | P24-A1-T3 | M | MND (PR 325, `3e9e837b`; fix `fix_row` in PR 337) |
| P24-A1-T5 | [W1] Commit actions 1: create accounts and invite, create without invite, add as contact | Tests | P24-A1-T4 | L | MND (PR 337, `6bfc9142`; actions invite, create, contact) |
| P24-A1-T6 | [W1] Commit actions 2: enrol in a course or bundle, grant package, tags, segment. Program and cohort enrolment is NOT here: it is P19-A4-T3 (one piece of work, one row) | Tests | P24-A1-T5 | M | N |
| P24-A1-T7 | [W1] Undo within 24 h, audit, error file, raw-file deletion, background job | Undo test | P24-A1-T5 | M | MND (PR 337, `6bfc9142`, `339a09fa`) |
| P24-A1-T8 | [W1] Frontend `PeopleImport` component mounted in `AdminUsers.tsx` | Vitest EN and AR | P24-A1-T4 | L | N |
| P24-A1-T9 | [W3] Mount in course page ("Enrol people") and campaigns ("Audience"). The cohort Roster tab mount is P19-A4-T7 (one piece of work, one row) | Vitest | P24-A1-T8 | M | N |
| P24-A1-T10 | superseded by P26-A1-T9 (copilot import tool). Out of the denominator | none | none | none | X |
| P24-A1-T11 | [W1, in P24-A1 PR2] Adapter registry and step contract: each import target registers an adapter with four steps (validate, preview, apply, undo). Course and grant adapter registers here; P19 registers the roster adapter | Test: a dummy adapter runs all four steps; a second adapter registers without editing the service; undo calls the adapter's undo | P24-A1-T3 | M | MND (PR 337, `people/adapters.py`) |
| P24-A2-T1 | [W1] Tags model, API, filter, bulk add and remove | Tests | main | M | N |
| P24-A2-T2 | [W1] Bulk invite, deactivate, enrol, grant (audited; approval above threshold) | Tests | P24-A2-T1 | L | N |
| P24-A2-T3 | [W1] Bulk export CSV and XLSX through approval and audit | Test | P24-A2-T1 | M | N |
| P24-A2-T4 | [W1 or W2] Filters: status, source, package, tags, last seen, language, consent | Tests | P20-A1-T1 | M | N |
| P24-A2-T5 | [W1] UI in `AdminUsers.tsx`: selection, bulk bar, source batch | Vitest | P24-A2-T2 | M | N |
| P24-A3-T1 | [W1] Pool selector `services/mailbox_pool.py` | Pure-function tests | P20-A2-T2 | M | N |
| P24-A3-T2 | [W1] Schedule evaluator (days, hours, dates, quiet hours Africa/Cairo, pause) | Tests | P20-A2-T2 | M | N |
| P24-A3-T3 | [W1] Admin page `/admin/ops/mailboxes` | Vitest | P24-A3-T1, P24-A3-T2 | L | N |
| P24-A3-T4 | [W2] Scheduled one-off send and recurring series; drafts to Approval Center | Tests | P20-A3-T1 | L | N |
| P24-A3-T5 | [W2] Prospect invitation sequence (+3 d, +7 d, stop), unsubscribe and consent | Tests | P24-A3-T4, P24-A1-T1 | M | N |
| P24-A3-T6 | [W3] Calendar view of scheduled sends | Vitest | P24-A3-T4 | M | N |
| P24-A4-T1 | [W1] `promo_field_visible` setting, per-item override, providers response, checkout hides field, admin toggle | Hidden globally, shown for one product | main | M | N |
| P24-A4-T2 | [W1] Hidden codes, soft delete, duplicate, disable | Tests | P24-A4-T1 | M | N |
| P24-A4-T3 | [W1] Scope, first-purchase-only, min amount in `promo.quote` | Tests | P24-A4-T1 | M | N |
| P24-A4-T4 | [W1] Auto-apply link `?promo=CODE` | Server still validates | P24-A4-T1 | S | N |
| P24-A4-T5 | [W2] Partner attribution field and report by code and partner | Tests | P24-A4-T2 | M | N |
| P24-A4-T6 | [W3] Stacking rules | Owner decision first | owner | M | N |
| P24-A5-T1 | [W1] `enforce_price_points` setting (default off); `pricing.py` warnings; discount floor behind switch | 275 EGP accepted off, rejected on; old tests run with switch on | main | M | MND (PR 328, `a3755acc`) |
| P24-A5-T2 | [W1] Admin pricing API and serializers accept any whole price when off; `warnings` in response | Tests | P24-A5-T1 | M | MND (PR 328, `a3755acc`, `2aca5bc8`) |
| P24-A5-T3 | [W1] Admin UI: warning band, ladder as suggestion, switch | Vitest | P24-A5-T2 | M | N |
| P24-A5-T4 | [W1] `PriceChange` history, audit, learner preview EN and AR | Tests | P24-A5-T2 | M | N |
| P24-A5-T5 | [W1] Sandbox buy at 275 EGP (test and runbook), payments stay off | Test provider run if sandbox inputs missing | P24-A5-T2, owner | S | N |
| P24-A5-T6 | [W2] Sale price schedule, hide-price toggle, early bird for courses | Tests | P24-A5-T2 | M | N |
| P24-A5-T7 | [W2 to W4] Same controls for bundles, programs, cohort seat, certificate fee, credit packs | Coordinated with P13C and P19 | P24-A5-T6 | L | N |
| P24-A5-T8 | [W3] Optional second approval above X percent | Default off | P24-A5-T2 | S | N |
| P24-GATE | [W2 to W4] Owner gate (order section 4): (1) a 50-row paste is imported (invite, enrol, tag), then undone; (2) a mailbox pool with schedules works; (3) a weekly tips series runs in approve-each mode; (4) the promo field is hidden globally and shown for one product; (5) a custom price of 275 EGP is bought in sandbox | URLs, screenshots and test output for each of the five. Items 2 and 3 need P20-A3-T1 outbox (W2). Item 5 needs the Mastercard sandbox inputs, else it runs on the test provider and the report says so. Payments stay off | P24-A1-T1 to T8, P24-A1-T11, P24-A3, P24-A4-T1, P24-A4-T2, P24-A5-T1 to T5, P20-A3-T1, owner | M | N |

### P25 (39)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P25-A0-T1 | [W2] ADR: DB-backed scenario definitions (extend `SimulationVersion` or new model) | ADR and decision | none | S | N |
| P25-A0-T2 | [W2] Migration 0019 (version fields, template link fields, session pin) | `makemigrations --check` clean | P25-A0-T1 | M | N |
| P25-A0-T3 | [W2] `load_spec` reads published DB definition first, fixture fallback | `tests_views_v2*` green | P25-A0-T2 | M | N |
| P25-A1-T1 | [W2] Kind registry in `engine/kinds/__init__.py`; `stocks_flows` registered | `tests_engine_stocks_flows` green | none | M | MND (PR 330, `0bb499bc`) |
| P25-A1-T2 | [W2] Kind `queue_ops`, in-house; 1,000-tick benchmark vs SimPy | Determinism and balance tests; benchmark result recorded (absorbs P04-S2-T01 and T14) | P25-A1-T1 | L | N (code `queue_ops.py` is on main, PR 330; the 1,000-tick benchmark result is not recorded) |
| P25-A1-T3 | [W2] Kind `stakeholder_roleplay` | LLM cannot change numbers | P25-A1-T1 | L | MND (PR 330, `0bb499bc`) |
| P25-A1-T4 | [W2] Kind `investigation` | Hidden-cause fixture tests | P25-A1-T1 | L | MND (PR 330, `0bb499bc`) |
| P25-A1-T5 | [W4 prop.] Kind `supply_chain` | Bullwhip fixture | P25-A1-T1 | L | MND (PR 333, `3eda22ac`) |
| P25-A1-T6 | [W4 prop.] Kind `competitive_rounds` | Rounds and shared market tests | P25-A1-T1, P25-A2-T5 | L | MND (PR 333, `3eda22ac`) |
| P25-A1-T7 | [W4 prop.] Kind `agent_market`, in-house loop | Seeded determinism; segment adoption and churn fixtures (absorbs P04-S2-T02) | P25-A1-T1 | L | MND (PR 333, `3eda22ac`) |
| P25-A1-T8 | [W4 prop.] Kind `crisis_timeline` | Branch coverage | P25-A1-T1 | L | MND (PR 333, `3eda22ac`) |
| P25-A1-T9 | [W4 prop.] Kind `portfolio_project` | Distribution test | P25-A1-T1 | L | MND (PR 333, `3eda22ac`) |
| P25-A1-T10 | [W4 prop.] Kind `workspace` | Grader fixtures; hidden keys not in payload | P25-A1-T1 | L | N |
| P25-A2-T1 | [W3] v3 command dashboard | Vitest EN and AR | P25-A0-T3 | L | N |
| P25-A2-T2 | [W3] Charts and reports via Recharts | Vitest | P25-A2-T1 | L | N |
| P25-A2-T3 | [W3] Progressive lever unlock | Unlock tests | P25-A2-T1 | M | N |
| P25-A2-T4 | [W3] Stakeholders panel with trust meters and chat | Injection fence test | P25-A1-T3 | L | N |
| P25-A2-T5 | [W3] Rounds: practice, scored, report card (`SimulationRound`) | Round tests | P25-A0-T2 | L | N |
| P25-A2-T6 | [W3] Debrief upgrade | Tests | P25-A2-T1 | L | N |
| P25-A2-T7 | [W4] P23 element kit in briefing and debrief | Tests | P23-A2-T1 | M | N |
| P25-A5-T1 | [W3] Bot policies (random, greedy, cautious, expert) | Unit tests | P25-A1-T1 | M | N |
| P25-A5-T2 | [W3] Playtest checks, report JSON | Report on fixtures | P25-A5-T1 | L | N |
| P25-A5-T3 | [W3] Publish gate wired to status change; CI job (200 seeds) | Failing report refuses publish | P25-A5-T2 | M | N |
| P25-A5-T4 | [W4 prop.] Content checks on briefing and debrief | Test | P25-A5-T3, P23-A4-T3 | M | N |
| P25-A6-T1 | [W4 prop.] Studio per-kind editors (extends P05-S2-T13 to T16) | Draft save and load | P25-A0-T3 | L | N |
| P25-A6-T2 | [W4 prop.] Playtest report page, version diff, publish, rollback, migration queue | Permission tests | P25-A6-T1, P25-A5-T3 | L | N |
| P25-A3-T1 | [W4] Instructor-led run (`SimulationRun`), async first | Run test | P25-A2-T5 | L | N |
| P25-A3-T2 | [W4] Teaching note generator | Educator-only test | P25-A3-T1 | M | N |
| P25-A3-T3 | [W4] Teams and multiplayer on the P21 real-time layer | Sync test | P21-A5-T3 | L | N |
| P25-A4-T1 | [W4] Job `simulation_inventory` writes `SIM-V3-MIGRATION-INVENTORY.md` | File made from real DB | P25-A0-T2 | M | N |
| P25-A4-T2 | [W4] Richer v1 extractor on top of `legacy_v1` | Fixture test on 3 domains | P25-A4-T1 | L | N |
| P25-A4-T3 | [W4] Archetype classifier with human confirm; merge proposals | Review queue | P25-A4-T2 | L | N |
| P25-A4-T4 | [W4] Convert pipeline: draft v3 per template, playtest, reviewer approve, publish | End to end on one template | P25-A4-T3, P25-A5-T3 | L | N |
| P25-A4-T5 | [W4] Migration batches in usage order | First 30 percent (47 of 156) published | P25-A4-T4 | L | N |
| P25-A4-T6 | [W4] "Upgraded" catalogue flag; v1 fallback for in-progress sessions | Old session resumes on v1 | P25-A0-T2 | M | N |
| P25-A4-T7 | [W4] `PROGRESS.md` migrated / total per domain | Updated by job | P25-A4-T5 | S | N |
| P25-A7-T1 | [W4, first three in W2] 22 exemplar scenarios | Each passes playtest | P25-A5-T3 | L | N |
| P25-A8-T1 | [W4 prop.] Test suite: kinds, determinism, LLM cannot change numbers, sessions and certificates kept | Green | P25-A4-T4 | L | N |
| P25-GATE | [W4/W5] 10 kinds, 22 exemplars pass, 30 percent migrated, one instructor-led run, pre/post report | Release notes | P25-A1, A3, A4, A7 | L | N |

### P26 (29)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| P26-A0-T1 | [W1] Step-up MFA 1: staff TOTP enrolment. Every staff account with a role above learner enrols (existing `staff_mfa_views`); status list for the owner; no flag change yet | List of staff with enrolled yes or no; owner and every admin enrolled; recovery codes issued | main | M | MND (PR 336, `1b018bca`) |
| P26-A0-T2 | [W1] Step-up MFA 2: replace the `views_ai_control.step_up_ok()` stub with the one shared `staff_mfa.require_recent_mfa()` helper; every caller moved (AI vault view, plan approval, mailbox credential endpoints with `force=True`) | Tests: vault write passes with recent MFA and is refused without it, with the flag off and on. Reason: with the flag on and the stub in place, `step_up_ok()` returns False always and every vault write is refused | P26-A0-T1 | M | MND (PR 336, `1b018bca`, `d265786a`) |
| P26-A0-T3 | [W1 to W2] Step-up MFA 3: turn `ADMIN_MFA_REQUIRED` ON on live (owner action in a deploy block, after T1 and T2 are live) | Owner screenshot; one staff login and one vault write tested after the switch; undo line in the block. Never before T2 is live | P26-A0-T1, P26-A0-T2 | S | N |
| P26-A1-T1 | [W3] Registry as single source of the allow-list; add `WRITE` set | `tests_agent_tool_registry` and `tests_tool_safety` green | none | M | N |
| P26-A1-T2 | [W3] Promote `create_course` to real draft creation | Draft with Quality Bar report | P26-A1-T1 | L | N |
| P26-A1-T3 | [W3] `revise_course` (new version) | Undo reverts version | P26-A1-T1 | M | N |
| P26-A1-T4 | [W3 draft, W5 priced] `create_bundle` draft and `set_price` | Approval and MFA test | P26-A2-T3, P26-A0-T3 | L | N |
| P26-A1-T5 | [W3] `report(query)` read-only tool | Test | P26-A1-T1 | S | N |
| P26-A1-T6 | [W5] `publish`, `unpublish`, `toggle_flag` | Approval, MFA, Quality Bar test | P26-A2-T3, P26-A0-T3 | L | N |
| P26-A1-T7 | [W4/W5 prop.] `create_simulation_draft`, `migrate_simulation_to_v3` | Blocked until P25-A6 | P25-A6-T2 | M | N |
| P26-A1-T8 | [W5 prop.] `create_program`, `create_cohort`, `generate_lecture_decks` | Blocked until P19 and P21-A7 | P19-A1-T3, P21-A7-T1 | M | N |
| P26-A1-T9 | [W5] `import_people`, preview first | Blocked until P24 Import Service | P24-A1-T5 | M | N |
| P26-A1-T10 | [W5] `create_promo_codes`, `toggle_promo_field` | Calls P07 promo service | P24-A4 | M | N |
| P26-A1-T11 | [W5] `create_campaign`, `create_series`, `send_now` | Never auto for money, disputes, legal | P20-A3, P20-A5 | L | N |
| P26-A2-T1 | [W3] Plan lifecycle on `AgentPlan`, DB-only store | Plan schema test | P26-A1-T1 | L | N |
| P26-A2-T2 | [W3] Autonomy levels per tool and Copilot tab | Defaults test | P26-A2-T1 | M | N |
| P26-A2-T3 | [W3] Approval flow with step-up MFA; resolve D1: no self-approval anywhere. The requester can never approve their own plan. Sole-superuser case: second factor plus cooling delay (default taken, owner may change) | Money, publish, import, send, flag refuse without recent MFA. Test: a requester approving their own plan is refused, for AI-proposed and human plans. Sole-superuser path needs a second factor and the cooling delay, and writes an audit row | P26-A2-T1, P26-A0-T3 (`ADMIN_MFA_REQUIRED` on) | L | N |
| P26-A2-T4 | [W3] Background executor on rq, stop on failure | Failure test | P26-A2-T1 | L | N |
| P26-A2-T5 | [W3 draft and version, W5 rest] Undo | One undo end to end | P26-A2-T4 | L | N |
| P26-A2-T6 | [W3] Audit completeness | Every executed step has an audit row | P26-A2-T4 | M | N |
| P26-A3-T1 | [W3] Quality loop: bounded retries, never publish below gate | Stub test | P26-A1-T2 | M | N |
| P26-A3-T2 | [W5 prop.] Pricing helper | Test | P13A | S | N |
| P26-A4-T1 | [W3 prop.] Read tools, each wrapped by the untrusted fence | Fence test per tool | P26-A1-T1 | L | N |
| P26-A4-T2 | [W3 prop.] Per-admin conversation memory and saved recipes | Test | P26-A2-T1 | M | N |
| P26-A4-T3 | [W3 prop.] Route copilot models through AI Control; log cost per plan | Test | P18 | S | N |
| P26-A5-T1 | [W3 prop.] React `/admin/ai` chat, plan cards, timeline | Vitest EN and AR | P26-A2-T1 | L | N |
| P26-A5-T2 | [W3 prop.] Redirect legacy template chat once new page is live | Test | P26-A5-T1 | S | N |
| P26-A6-T1 | [W3 start, W5 high-risk set] Blocking security tests | Suite green in CI | P26-A2-T3, P26-A0-T2 | L | N |
| P26-GATE | [W5] Owner gate: course draft, bundle, simulation draft, import of 20, 50 promo codes, MFA steps, one undo | Screenshots and test output | all P26 | L | N |

### ADR Education OS (4)
| Id | Title | Done when | Depends | Size | St |
|---|---|---|---|---|---|
| ADR-T1 | [W1] Staging: runbook, `deploy/staging.env.example`, staging guard in `deploy.sh`, separate DB name; host waits for owner. Rule: no staging migration on the production Postgres instance, ever | Docs and guard merged; host not created. Runbook and guard state that a staging database must never run on the production instance; until a staging host exists, every constraint swap and every non-additive migration is tested only on a restored dump in a throwaway container (`deploy/backup_restore_drill.sh` pattern) | owner (spend), P12-S2-T01 | M | MND (PR 323, `641f1e52`) |
| ADR-T2 | [W5] Licence scanning and SBOM in CI | CI job | none | M | N |
| ADR-T3 | [after W5, optional] Langfuse | Owner decision first | none | M | N |
| ADR-T4 | [next Redis upgrade] Valkey evaluation | Note in `docs/decisions/` | none | S | N |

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
| P04 | 18 | 9 | 0 | 0 | 0 | 9 |
| P05 | 41 | 6 | 0 | 6 | 0 | 29 |
| P06 | 29 | 8 | 1 | 0 | 0 | 20 |
| P07 | 46 | 2 | 5 | 0 | 2 | 37 |
| P08 | 35 | 2 | 3 | 0 | 2 | 28 |
| P09 | 27 | 7 | 0 | 0 | 0 | 20 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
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
| Total | 606 | 124 | 26 | 19 | 19 | 418 |

Recount of 2026-12-08 (plan review round 2): 10 rows of P04, P05 and P10 are superseded by rows of P25 and P19 and left out (P04 7, P05 1, P10 2); P10-S2-T01, T06 and T15 moved from not started to merged, not deployed (PR 300). Before the recount the table said 616 total, 16 merged not deployed, 431 not started.

Check: 124 + 26 + 19 + 19 + 418 = 606. Slice 1 alone: 254 tasks, 122 live (48.0%). Slice 2 and later: 352 tasks, 2 live (P18 activation of two flags already on). Whole pack: 124 of 606 = 20.5% live.

Sizes of the 362 original new tasks: S 66, M 196, L 100 (not recomputed after the 10 removals).

### 5A. Counts including P19 to P26 and the ADR (2026-12-08, main `dd11b52`)

Counting rule: live = code at tag `release-20261207-6` (`613e0b3`) AND its flag on live, or no flag. Same rule as section 1. No code of P19 to P26 or the ADR is in that tag, so the live count of the new rows is 0. The ten W1 tasks being built now (status O in section 3A) are not live.

| Phase | Total | Live | Flag off | Merged, not deployed | Open PR or in progress | Not started |
|---|---|---|---|---|---|---|
| P19 | 69 | 0 | 0 | 0 | 0 | 69 |
| P20 | 41 | 0 | 0 | 0 | 4 | 37 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 0 | 0 | 19 |
| P24 | 36 | 0 | 0 | 0 | 5 | 31 |
| P25 | 39 | 0 | 0 | 0 | 0 | 39 |
| P26 | 29 | 0 | 0 | 0 | 0 | 29 |
| ADR | 4 | 0 | 0 | 0 | 1 | 3 |
| New rows | 285 | 0 | 0 | 0 | 10 | 275 |
| P00 to P18 (section 5) | 606 | 124 | 26 | 19 | 19 | 418 |
| Whole pack | 891 | 124 | 26 | 19 | 29 | 693 |

Check: 124 + 26 + 19 + 29 + 693 = 891. Slice 1 alone is unchanged: 122 of 254 = 48.0%. Whole pack: 124 of 891 = 13.9%. Next phases alone: 0 of 285 = 0.0%.

How 892 became 891: 13 rows are superseded and removed (3 of the 276 new rows, 10 of the 616 old rows) and 12 rows were added (P24-A1-T11, P26-A0-T1 to T3, P19-GATE-S3 to S7, P20-GATE, P21-GATE, P24-GATE). 892 - 13 + 12 = 891. The 3 P10 rows that moved to merged, not deployed do not change the total. Superseded rows stay visible in section 3 and 3A with status X and are in no count.

### 5B. Refresh of 2026-12-08 against main `cb6840f` (tracker)

Sections 5 and 5A above are the tag -6 baseline and stay as written. This table is the same 891 rows after the St letters above were corrected from main. Live = code in a live tag AND flag on; the live column is unchanged because no deploy record of tags -7 to -11 is in the repo (see `docs/PROGRESS.md`). "On main, not live" = the old Merged-not-deployed column plus everything proven on main since. Flag off is the tag -6 reading and is unchanged.

| Phase | Total | Live | Flag off | On main, not live | Open PR | Not started |
|---|---|---|---|---|---|---|
| P00 | 6 | 4 | 0 | 0 | 0 | 2 |
| P01 | 18 | 11 | 0 | 4 | 0 | 3 |
| P02 | 27 | 10 | 0 | 3 | 0 | 14 |
| P03 | 37 | 2 | 2 | 11 | 0 | 22 |
| P04 | 18 | 9 | 0 | 3 | 0 | 6 |
| P05 | 41 | 6 | 0 | 9 | 0 | 26 |
| P06 | 29 | 8 | 1 | 3 | 0 | 17 |
| P07 | 46 | 2 | 5 | 5 | 0 | 34 |
| P08 | 35 | 2 | 3 | 5 | 0 | 25 |
| P09 | 27 | 7 | 0 | 3 | 0 | 17 |
| P10 | 19 | 5 | 0 | 3 | 0 | 11 |
| P11 | 14 | 1 | 0 | 2 | 0 | 11 |
| P12 | 23 | 10 | 2 | 2 | 0 | 9 |
| P13A | 22 | 1 | 0 | 0 | 0 | 21 |
| P13B | 25 | 2 | 3 | 4 | 0 | 16 |
| P13C | 36 | 11 | 0 | 6 | 0 | 19 |
| P14 | 36 | 11 | 0 | 7 | 0 | 18 |
| P15 | 17 | 7 | 2 | 4 | 0 | 4 |
| P16 | 23 | 7 | 0 | 3 | 0 | 13 |
| P17 | 38 | 0 | 4 | 9 | 0 | 25 |
| P18 | 69 | 8 | 4 | 16 | 0 | 41 |
| P19 | 69 | 0 | 0 | 2 | 0 | 67 |
| P20 | 41 | 0 | 0 | 8 | 0 | 33 |
| P21 | 30 | 0 | 0 | 0 | 0 | 30 |
| P22 | 18 | 0 | 0 | 0 | 0 | 18 |
| P23 | 19 | 0 | 0 | 3 | 0 | 16 |
| P24 | 36 | 0 | 0 | 9 | 0 | 27 |
| P25 | 39 | 0 | 0 | 8 | 0 | 31 |
| P26 | 29 | 0 | 0 | 2 | 0 | 27 |
| ADR | 4 | 0 | 0 | 1 | 0 | 3 |
| Total | 891 | 124 | 26 | 135 | 0 | 606 |

Check: 124 + 26 + 135 + 0 + 606 = 891. Change since 5A: on main, not live 19 to 135 (+116); open PR 29 to 0 (all merged, 3 went back to not started: P14 T14, P17 T8, P20-A1-T4); not started 693 to 606. Slice 1 alone: 122 live, 25 flag off, 38 on main not live, 0 open, 69 not started = 254. 15 branches (8 named `eusam/feat-rq*`, plus copilot-readonly-tools, mailbox-adapters, p19-roster, p25-kinds-batch3, promo-field-switch, segments and unsubscribe-owner-text) were cut in the main clone with no commit of their own yet; they count as not started here and as IN-PROGRESS in `docs/decisions/REMAINING-QUEUE.md`.

## 6. What was not checked

- No test, build or server was run for this file. Status of each slice-1 task is a reading of merge names, added files and `git grep` at `613e0b3`; where a task spans several PRs it is counted at the state of its latest piece.
- Open PR numbers were not re-read from GitHub. Open work is mapped to tasks by branch name.
- P00, P13A pack Part A and P15 pack Part A were read for scope only through the slice plans and ADRs, not line by line. Items found only in those pack files may be missing from section 3.
- The slice-1 L/F split is a judgement (see section 2 caveats).
- The duplicate search of round 2 compared row titles and done-conditions, not code. P13C was compared only with P24-A4, P24-A5 and P19-A10. The mapping of P04-S2-T02 (`population`) to P25-A1-T7 (`agent_market`) is a judgement. Whether PR 300 is deployed was read from `git merge-base --is-ancestor` against the tag commit `613e0b3` (not an ancestor); the tag itself is not in the local clone.
