# E-USAM PROGRESS (status 2026-12-15)

Done = merged to main and CI green; live state from the supervisor.
Sources: `full-status-20261215.md` (256 rows, read-only audit at main `925afb88`), newer build reports, `RELEASE-GROUPS.md`. Not re-run by the writer: nothing was tested, fetched or pushed. GitHub and CI state is UNVERIFIED by the writer.

## 1. Morning summary

**Live now:** release 15 (`29d17ac2`). Release 16 is merged to main (`925afb88`, tag `release-20261215-16`) but NOT live: the owner run rolled back to r15; the fixed sheet (fix-3) waits for your retry.

**Done:** 0 of 256 items are Done (nothing is merged and CI-green by the pack rule). Overall: **0.0% Done**, 18.0% in progress (46 items built, judged, in a PR or in a batch), 4.3% blocked on you (11), 77.7% not started (199). Status at 11:50.

**Update 11:50 (all built, none merged; flags OFF):**
- J05 doer-effect KPI: `eusam/feat-j05-doer-kpi`, head `7012a6cd`. Review, fix-1, full-diff review APPROVE-WITH-LOWS. Migration admin_ai 0018. Gate 12 WARN only. Before ON: a doer crash must not abort the health run; a flag-off rerun keeps stale values.
- I1a + I1b + I1c admin AI plans and approvals: `eusam/feat-i1-agent-plans`, head `33e1b982` (on J05 + REG merge). 3 judges MERGE-WITH-LOWS, fix-1 (10 fixes), delta APPROVE. Migration admin_ai 0019. Flag `ADMIN_COPILOT_WRITE_ENABLED` OFF.
- J15 A/B experiments backend: `eusam/feat-j15-experiments`, head `f8da3f67`. 3 judges, fix-1, delta APPROVE. Migration analytics 0006. Flag `EXPERIMENTS_ENABLED` OFF. Admin page not built yet.
- J13a LiaScript import backend: `eusam/feat-j13a-lia-import`, built `355d3a83`. 3 judges MERGE-WITH-LOWS. Fix-1 is being tested. Migration knowledge 0015. Drafts only.
- E3 offline deck bundle: `eusam/feat-e3-offline-bundle`, being built.
- PR 434 (RG1 part 2): head `ffa81cc8`, CI green on Postgres. Waits for you and the release order.
- Disk: about 3 GB free again; builds run one at a time. OA-04 (grow to 100 GB) stays open.

**Update 08:25 (all built and judged, none merged, flags OFF):**
- E4 room points: branch `eusam/feat-e4-room-points`, head `4fd80b56`. 3 judges MERGE-WITH-LOWS, fix-1, delta APPROVE. Flag `ROOM_POINTS_ENABLED` OFF. Before ON: XPRule rows and the learning-events flag. The exit-ticket feed is not built (no model). The log verb "attempted" stays (a change needs a migration).
- G2 card AI judge: `eusam/feat-g2-card-ai-judge`, head `319460b0`. 3 judges MERGE-WITH-LOWS, fix-1, delta APPROVE. Flag `CARD_AI_JUDGE_ENABLED` OFF. Before ON: A6 calibration, a real-model smoke test, the full suite.
- G4 domain packs: `eusam/feat-g4-domain-packs`, head `c3de30d3`. Review APPROVE-WITH-LOWS. 11 draft packs; the Arabic is machine-drafted. You must review them before any pack goes live.
- H1 simulation content checks: `eusam/feat-h1-content-checks`, head `288280f9`. Review APPROVE-WITH-LOWS. Report only, no caller yet (I7).
- J05 doer-effect KPI: `eusam/feat-j05-doer-kpi`, head `0ed00d38`. Fix-1 in progress (gate 12 must never FAIL; practice cards counted).
- PR 434 (RG1 part 2 batch): Postgres CI failed (campaign row lock, h5p test connection, billing guard). Fix head `50a3cdb8`, delta APPROVE, sent to chat-3 to push. Merge waits for green CI and the release order.
- Disk: root volume 98% full at 08:10 (OA-04).

**Built since the audit (🟡 only, none merged):**
- RG1 part 2: branch `eusam/release-rg1b-batch`, head `9f0a9507`. It has 9 W1 heads, CLOSE-1 (`554f2e5d`) and a flags fix. Delta judge: APPROVE. Sheet "sheet rg1b fix-1" is approved. chat-3 is opening it as a PR (no merge yet).
- PR 432 (RG1 part 1) is at head `2966be85` after a CI nav-test fix.
- W2, local and judged:
  - REG-2 `f7fcb63d` and REG-1b `671a3b0c`: each approved.
  - B1a `b9cca130`, B1b `6f05da24`, B1c `2f646d2e`: each had 3 judges plus a delta.
  - E5 `3e005641`: approved. Needs the DejaVu font on the server.
  - C9 `536481df`: 3 judges.
  - E4: in progress.
- J07a `05f49e98` is in RG1 part 2.
- `RELEASE-GROUPS.md` holds the release order.

**Blocked and why:**
- Email: SES DKIM and production access (OA-01, OA-02).
- Secrets: rotation of leaked keys (OA-03, OA-33).
- Disk: root volume near full (OA-04).
- Tests: 5 test accounts (OA-05) and a staging host (OA-06, OA-WT10).
- Live classroom (E7, E8, H6): needs OA-36 (Channels, ASGI).
- Arabic gate AR13: needs you to read the AI-written Arabic help (OA-AR10).

**You must do (short):** retry the r16 paste (section 5). Then do the items in section 3.

**How to deploy:** section 5. Order: r16, RG1 part 1, RG0, RG1 part 2. Only paste the reviewed sheets. A sheet with a PENDING sha refuses to run.

**Risk:** most item branches exist only on this host (local), not on GitHub. A host wipe would lose them. The Lead pushes them.

## 2. Checklist of every task

Legend: ✅ Done (merged, CI green) / 🟡 In progress (built or judged, not merged) / ❌ Not started / ⛔ Blocked on owner.
Nothing is ✅ until merged.

### 2.1 Totals (256 items)

| State | Count | Share |
|---|---|---|
| ✅ Done | 0 | 0.0% |
| 🟡 In progress | 46 | 18.0% |
| ⛔ Blocked | 11 | 4.3% |
| ❌ Not started | 199 | 77.7% |

- Change since the audit (30 / 11 / 215): B1b, B1c, C9, E4, E5 and CLOSE-1 moved from ❌ to 🟡 (J07a, REG-2 were already 🟡). That gave 36 / 11 / 209.
- Change at 08:25: G2, G4, H1 and J05 moved from ❌ to 🟡 (E4 was already counted). Net 40 / 11 / 205.
- Change at 11:50: I1a, I1b, I1c, J15, J13a and E3 moved from ❌ to 🟡 (J05 was already counted). Net 46 / 11 / 199.
- Extra row outside the 256: REG-1b (WT flags registry) 🟡, judged and approved.
- Merged 0%, deployed 0%.
- Older 306-task sync (main `9fbc25f8`): 159 merged by code presence (52.0%), 138 deployed, 6 live. UNVERIFIED: it counted code, not tests.

### 2.2 Registry and close-out (10)

| Id | Task | State | Note |
|---|---|---|---|
| REG-1 | W1 registry | 🟡 | PR 432 |
| REG-2 | W2 registry | 🟡 | judged, approved; `f7fcb63d`; local `eusam/chore-reg2-w2-registry` |
| REG-3 | W3 registry | ❌ | |
| REG-4 | W4 registry | ❌ | |
| REG-5 | W5 registry | ❌ | |
| CLOSE-1 | Wave 1 close | 🟡 | batch; `554f2e5d`; RG1 part 2 |
| CLOSE-2 | Wave 2 close | ❌ | |
| CLOSE-3 | Wave 3 close | ❌ | |
| CLOSE-4 | Wave 4 close | ❌ | |
| CLOSE-5 | Wave 5 close | ❌ | |

### 2.3 Programs, B (12)

| Id | Task | State | Note |
|---|---|---|---|
| B1a | Builder brief and outline | 🟡 | `b9cca130`; 3 judges plus delta; local (W2) |
| B1b | Builder per-session job | 🟡 | `6f05da24`; 3 judges plus delta; local (W2) |
| B1c | Builder price band, cost log | 🟡 | `2f646d2e`; 3 judges plus delta; local (W2) |
| B2 | Builder wizard UI | ❌ | |
| B3 | Cohort admin page | 🟡 | PR 432 |
| B4 | Register button, roster | ❌ | |
| B6 | Owner overview | ❌ | |
| B7 | Manual costs page | ❌ | |
| B8a | Sponsor CRM backend | ❌ | |
| B8b | Sponsor page | ❌ | |
| B9 | Pilot script | ❌ | |
| B10 | Playwright 7 roles | ❌ | |

### 2.4 Learner ops and email, C (13)

| Id | Task | State | Note |
|---|---|---|---|
| C1 | Learner 360 page | ❌ | |
| C2 | Segments, funnels backend | 🟡 | judged, fixed; RG1 part 2 |
| C3 | Timeline entries | ❌ | |
| C4a | Campaign models | 🟡 | judged, fixed; RG1 part 2 |
| C4b | Campaign engine | 🟡 | judged, fixed; RG1 part 2 |
| C4c | Campaign send path | 🟡 | judged, fixed; RG1 part 2 |
| C5a | Inbox fetch | ❌ | |
| C5b | Inbox classify, AI draft | ❌ | |
| C6 | Inbox page | ❌ | |
| C7 | Approval Center UI | ❌ | |
| C8 | Pause and daily digest | ❌ | S0 check first |
| C9 | Feedback via outbox | 🟡 | `536481df`; 3 judges; local (W2) |
| C10 | Assessments page | ❌ | |

### 2.5 Admin commerce, D (7)

| Id | Task | State | Note |
|---|---|---|---|
| D1 | Mount people import | ❌ | |
| D2 | AdminUsers filters | ❌ | S0 check first |
| D3 | Scheduled sends | ❌ | S0 check first |
| D4 | Calendar page | ❌ | |
| D5 | Partner attribution | 🟡 | judged, fixed; RG1 part 2 |
| D6 | Sale schedule, renewal notice | ❌ | |
| D7 | Second approval for price changes | ❌ | |

### 2.6 Live decks, E (8)

| Id | Task | State | Note |
|---|---|---|---|
| E1 | Program deck settings | 🟡 | PR 432 |
| E2 | Deck grammar validator | 🟡 | PR 432 |
| E3 | Offline bundle | 🟡 | In progress: being built, not merged. `eusam/feat-e3-offline-bundle` |
| E4 | Room points feed | 🟡 | In progress: built and judged, not merged. `eusam/feat-e4-room-points` `4fd80b56`; flag OFF; exit-ticket feed not built |
| E5 | PDF handout | 🟡 | `3e005641`; approved; needs DejaVu font on server |
| E6 | Admin deck list | ❌ | |
| E7 | Live monitor | ⛔ | OA-36 |
| E8 | Load test | ⛔ | OA-36 |

### 2.7 Wiring and ops (10)

| Id | Task | State | Note |
|---|---|---|---|
| WIRE-AUDIT | Backend with no UI list | 🟡 | PR 432 |
| WG-1 | Grader queue page | ❌ | |
| WG-2 | Segments page | ❌ | |
| WG-3 | Automations page | ❌ | |
| WG-4 | People-import pages | ❌ | |
| WG-5 | Campaign page | ❌ | |
| WG-6 | Funnel and heatmap UI | ❌ | |
| WG-7 | Cohort tabs wired | ❌ | |
| OPS-ASGI | nginx WebSocket and ASGI PR | ❌ | |
| C5a-dep | `imapclient` dependency PR | ❌ | |

### 2.8 Card richness, G (19)

| Id | Task | State |
|---|---|---|
| G1a | Blocks: metric panel, toggle compare, and 4 more | ❌ |
| G1b | Blocks: failure injector, decision tree, framework builder | ❌ |
| G1c | Blocks: annotated chart, equation build | ❌ |
| G1d | Block: code trace stepper | ❌ |
| G1e | Block: terminal sim | ❌ |
| G1f | Block: network graph | ❌ |
| G1g | Block: map layer | ❌ |
| G1h | Block: physics mini | ❌ |
| G1i | Block: 3D model | ❌ |
| G1j | Blocks: document annotate, conversation sim, persona card | ❌ |
| G1k | Blocks: self-explanation, confidence slider, and 3 more | ❌ |
| G2 | AI judge for cards | 🟡 In progress: built and judged, not merged. `eusam/feat-g2-card-ai-judge` `319460b0`; flag OFF |
| G3 | Lesson rule and generator loop | ❌ |
| G4 | Domain packs (draft) | 🟡 In progress: built and judged, not merged. `eusam/feat-g4-domain-packs` `c3de30d3`; 11 draft packs, owner review needed |
| G5 | Exemplars (draft) | ❌ |
| G6 | Admin patterns page | ❌ |
| G7 | CI regression test | ❌ |
| G8 | Diagram styles | ❌ |
| G9 | Playwright snapshots | ❌ |

### 2.9 Simulations v3, H (21)

| Id | Task | State |
|---|---|---|
| H1 | Content checks | 🟡 In progress: built and judged, not merged. `eusam/feat-h1-content-checks` `288280f9`; report only, no caller yet (I7) |
| H2 | Element kit in briefing | ❌ |
| H3 | Studio editors, version diff | ❌ |
| H4 | Playtest report page | ❌ |
| H4b | Migration queue view | ❌ |
| H5 | Instructor run, teaching note | ❌ |
| H6 | Teams (real time) | ⛔ OA-36 |
| H7 | Convert pipeline | ❌ |
| H8 | Migration job to v3 | ❌ |
| H9a | Exemplars: marketing | ❌ |
| H9b | Exemplars: business strategy | ❌ |
| H9c | Exemplars: data | ❌ |
| H9d | Exemplars: cybersecurity | ❌ |
| H9e | Exemplars: product | ❌ |
| H9f | Exemplars: entrepreneurship | ❌ |
| H9g | Exemplars: freelancing | ❌ |
| H9h | Exemplars: design and UX | ❌ |
| H9i | Exemplars: soft skills | ❌ |
| H9j | Exemplars: AI and ML | ❌ |
| H9k | Exemplars: diverse | ❌ |
| H10 | Simulation test suite | ❌ |

### 2.10 Admin AI Copilot, I (23)

| Id | Task | State |
|---|---|---|
| I1a | Plan model | 🟡 In progress: built and judged, not merged. `eusam/feat-i1-agent-plans` `33e1b982`; admin_ai 0019; flag OFF |
| I1b | Plan lifecycle service | 🟡 In progress: same branch and head as I1a |
| I1c | Approval model, rights | 🟡 In progress: same branch and head as I1a |
| I2a | Executor | ❌ |
| I2b | Undo | ❌ |
| I2c | Audit | ❌ |
| I3a | Read tools: catalogue, analytics | ❌ |
| I3b | Read tools: KB, pricing, flags | ❌ |
| I4a | Draft tools: course | ❌ |
| I4b | Draft tools: simulation | ❌ |
| I4c | Draft tools: program, cohort, decks | ❌ |
| I5a | High risk: price, promo, bundle | ❌ |
| I5b | High risk: import | ❌ |
| I5c | High risk: campaign send | ❌ |
| I5d | High risk: publish | ❌ |
| I5e | High risk: flags | ❌ |
| I6 | Copilot write path | ❌ |
| I7 | Quality gate wrapper | ❌ |
| I8 | Copilot page | ❌ |
| I9 | Security tests | ❌ |
| I10 | Memory, recipes, cost | ❌ |
| I11 | P26 gate | ❌ |
| I12 | AI Control Copilot tab | ❌ |

### 2.11 P27 learning science, J (25)

| Id | Task | State | Note |
|---|---|---|---|
| J01 (P27-01) | Plumbing: flags, keys, licences | 🟡 | PR 432 |
| J02 | FSRS review queue | ❌ | |
| J03 (P27-03) | BKT core | 🟡 | PR 432; not benchmarked vs pyBKT |
| J04a | Hints backend | 🟡 | judged, fixed; RG1 part 2 |
| J04b | Hints frontend | ❌ | |
| J05 | Doer KPI | 🟡 In progress: built and judged, not merged. `eusam/feat-j05-doer-kpi` `7012a6cd`; admin_ai 0018 | |
| J06 | Masar tutor pedagogy | 🟡 | RG1 part 2 |
| J07a | A11y kit (axe) | 🟡 | judged; `05f49e98`; RG1 part 2 |
| J07b | A11y for simulation visuals | ❌ | |
| J08a | H5P model, upload, approve | 🟡 | judged, fixed; RG1 part 2 |
| J08b | H5P player, sandbox | ❌ | |
| J08c | H5P block, xAPI | ❌ | |
| J09 | Ink story block | ❌ | |
| J10 | LiaScript parser | 🟡 | judged, fixes 1 and 2; RG1 part 2 |
| J11 | Today's review UI | ❌ | |
| J12 | BKT persistence | ❌ | |
| J13a | LiaScript import backend | 🟡 | In progress: built, fix-1 testing, not merged. `eusam/feat-j13a-lia-import` `355d3a83`; knowledge 0015; drafts only |
| J13b | LiaScript import UI | ❌ | |
| J14 | Learning gain | ❌ | |
| J15 | A/B experiments | 🟡 In progress: built and judged, not merged. `eusam/feat-j15-experiments` `f8da3f67`; analytics 0006; flag OFF; admin page not built | |
| J16 | FSRS pilot prep | ❌ | |
| J17 | Hint pilot content | ❌ | |
| J18 | Masar golden set | ❌ | |
| J19 | H5P and ink pilot content | ❌ | |
| J20 | QA and release | ❌ | |

### 2.12 Arabic admin, AR (26)

| Id | Task | State | Note |
|---|---|---|---|
| AR1 | Gate in report mode, helpers | 🟡 | PR 432 |
| AR2 | Side-file loader, parity test | 🟡 | PR 432 |
| AR3 | Per-user admin language | 🟡 | PR 432 |
| AR4 | Admin shell strings | 🟡 | PR 432 |
| AR5 | Fix 44 baseline keys | 🟡 | PR 432 |
| AR6a | Courses, Certificates pages | 🟡 | RG1 part 2 |
| AR6b | Notifications, Bundles pages | 🟡 | RG1 part 2 |
| AR7a | Standards, Roadmaps, and 2 more | ❌ | |
| AR7b | Cohort, Practice, Programs | ❌ | |
| AR7c | Masar, Scenarios, SimulationDaily | ❌ | |
| AR8 | Dashboard, Challenges, and 2 more | ❌ | |
| AR9a | AIControl, Finance, and 2 more | ❌ | |
| AR9b | Integrations, Flags, and 2 more | ❌ | |
| AR9c | Approvals, Inbox, and 2 more | ❌ | |
| AR9d | Packages, Pricing, and 2 more | ❌ | |
| AR10a | Help, group a | ❌ | |
| AR10b | Help, group b | ❌ | |
| AR10c | Help, group c | ❌ | |
| AR10d | Help, group d | ❌ | |
| AR11a | RTL pass, files 1-7 | ❌ | |
| AR11b | RTL pass, files 8-14 | ❌ | |
| AR11c | RTL pass, files 15-21 | ❌ | |
| AR11d | RTL pass, files 22-28 | ❌ | |
| AR12a | Staff error codes | 🟡 | PR 432 |
| AR12b | Staff language middleware | ❌ | |
| AR13 | Flip Arabic gate to fail | ⛔ | OA-AR10 |

### 2.13 Website transformation, WT (82)

| Id | Task | State | Note |
|---|---|---|---|
| WT-01 | Real `/sitemap.xml` | 🟡 | judged; RG0 |
| WT-02a | SEO shell route | ❌ | |
| WT-02b | Bot routing in nginx | ❌ | |
| WT-03 | Dark-mode 404 | 🟡 | judged; RG0; flag OFF |
| WT-04 | Colour tokens | ❌ | |
| WT-05a | Type scale | ❌ | |
| WT-05b | Font swap | ❌ | |
| WT-06 | Motion tokens | ❌ | |
| WT-07 | Lint guard raw colours | ❌ | |
| WT-08 | Share image, icons | ❌ | |
| WT-09 | SEO fixes, noindex | ❌ | |
| WT-10 | Page titles | ❌ | |
| WT-11 | One service-worker rule | ❌ | |
| WT-12 | Accessible icon names | ❌ | |
| WT-13 | Nested interactive fix | ❌ | |
| WT-14 | Live regions | ❌ | |
| WT-15 | Error boundaries | ❌ | |
| WT-16 | Query retry, toast rules | ❌ | |
| WT-17 | Button cursor | ❌ | |
| WT-18a | Lazy widgets | ❌ | |
| WT-18b | Bundle budget script | ❌ | |
| WT-18c | Fast admin transitions | ❌ | |
| WT-19 | LazyMotion sweep 1 | ❌ | |
| WT-20 | LazyMotion sweep 2 | ❌ | |
| WT-21 | LazyMotion sweep 3 | ❌ | |
| WT-22 | Save-data setting | ❌ | |
| WT-23 | Route prefetch | ❌ | |
| WT-24 | Streak freeze and repair | ❌ | |
| WT-25a | Free preview endpoint | ❌ | |
| WT-25b | Free preview route | ❌ | |
| WT-26 | Learner notes | ❌ | |
| WT-27a | Arabic search backend | ❌ | |
| WT-27b | Search filters UI | ❌ | |
| WT-28 | EmptyState component | ❌ | |
| WT-29 | EmptyState, first pages | ❌ | |
| WT-30 | EmptyState, next pages | ❌ | |
| WT-31a | Certificate share image | ❌ | |
| WT-31b | Share, LinkedIn buttons | ❌ | |
| WT-32 | Playwright axe helper | ⛔ | OA-WT9 |
| WT-33 | Focus not obscured | ❌ | |
| WT-34 | Drag alternatives | ❌ | |
| WT-35 | Paste, password managers | ❌ | |
| WT-36a | Field performance reporter | ⛔ | OA-WT9 |
| WT-36b | Client health page | ❌ | |
| WT-37 | Learner command palette | ❌ | |
| WT-38 | Player shortcuts | ❌ | |
| WT-39 | Reading preferences | ❌ | |
| WT-40 | Reduce-motion setting | ❌ | |
| WT-41a | Placement API | ❌ | |
| WT-41b | Placement onboarding UI | ❌ | |
| WT-42 | Learner digest | ❌ | |
| WT-43 | Path graph | ❌ | |
| WT-44a | Push backend | ⛔ | OA-WT9, OA-WT3 |
| WT-44b | Push service worker | ⛔ | OA-WT3 |
| WT-45 | Saved views | ❌ | |
| WT-46a | Client error reporter | ❌ | |
| WT-46b | Client errors admin | ❌ | |
| WT-47 | Token sweep a | ❌ | |
| WT-48 | Token sweep b | ❌ | |
| WT-49 | Token sweep c | ❌ | |
| WT-50 | RTL fixes | ❌ | |
| WT-51 | Auth flow, landing | ❌ | |
| WT-52a | Route guard check | ⛔ | OA-WT10 |
| WT-52b | Route guard fix | ⛔ | OA-WT10 |
| WT-52c | Link reload fix | ❌ | |
| WT-53 | Prototype: text-to-speech | ❌ | |
| WT-54 | Prototype: sound | ⛔ | OA-WT6 |
| WT-55 | Prototype: view transitions | ❌ | |
| WT-DOCS-1a | Move 3 audit files | ❌ | |
| WT-DOCS-1b | Create 13 docs | ❌ | |
| WT-DOCS-2 | Docs group 2 | ❌ | |
| WT-DOCS-3 | Docs group 3 | ❌ | |
| WT-DOCS-4 | Docs group 4 | ❌ | |
| WT-DOCS-5 | Docs group 5 | ❌ | |
| WT-DOCS-6 | Docs group 6 | ❌ | |
| WT-VAL-0 | Live baseline | 🟡 | report only; not in repo |
| WT-VAL-1 | Validation 1 | ❌ | |
| WT-VAL-2 | Validation 2 | ❌ | |
| WT-VAL-3 | Validation 3 | ❌ | |
| WT-VAL-4 | Validation 4 | ❌ | |
| WT-VAL-5 | Validation 5 | ❌ | |
| WT-VAL-6 | Validation 6 | ❌ | |

### 2.14 Where each 🟡 item sits

| Group | Items | State |
|---|---|---|
| r16 (PR 431) | batch merged to main `925afb88` | merged, not live, not a pack item |
| RG1 part 1 (PR 432, head `2966be85`) | J01, REG-1, WIRE-AUDIT, AR1-AR5, B3, E1, E2, AR12a, J03 (13) | open PR, CI fixed at this head |
| RG0 | WT-01, WT-03 | judged, not pushed |
| RG1 part 2 (`eusam/release-rg1b-batch`, head `9f0a9507`) | C4a-c, C2, D5, J04a, J08a, J06, J10, AR6a, AR6b, J07a, CLOSE-1 (9 W1 heads plus CLOSE-1 plus flags fix) | delta judge APPROVE; sheet "sheet rg1b fix-1" approved; chat-3 opening a PR (not merged) |
| W2 (local, judged) | REG-2, REG-1b, B1a, B1b, B1c, E5, C9 | judged; not pushed |
| W2 (local, judged, flags OFF) | E4 `4fd80b56`, G2 `319460b0`, G4 `c3de30d3`, H1 `288280f9` | judged; not pushed |
| W2 (local, judged, flags OFF) | J05 `7012a6cd`, I1a-c `33e1b982`, J15 `f8da3f67` | judged; not pushed |
| W2 (in progress) | J13a `355d3a83` (fix-1 testing), E3 (building) | not merged |

## 3. Needs from me

No secret values in this list. Never paste values in chat.

| Id | What is missing | Where it is used | What to give |
|---|---|---|---|
| OA-01 | SES DKIM for `usamif.com` | all platform email; gates OA-02 | In AWS SES (eu-north-1) create the identity with Easy DKIM. Add its 3 CNAME records in Hostinger DNS. Say when SES shows "Successful". |
| OA-02 | SES production access | mail automations, mailbox pools, campaigns send; OA-11, OA-39 | AWS SES, Account dashboard, "Request production access". Use the text in `docs/OWNER_ACTIONS.md`. Say when it is granted. Then set `SES_PRODUCTION_READY=yes` for the email cutover. |
| OA-03 | Old secrets still valid (AWS key ending `7LON`, 2 more) | safety | IAM: make the key inactive. Wait a day, then delete. Remove it from `~/.aws/credentials` and `~/.bashrc` on the server. Say "done". |
| OA-04 | Grow the root disk to 100 GB (98% full at 08:10, about 3 GB free at 11:50; doc says 60 to 120 GB; you ordered 100) | builds, tests, backups | EC2: snapshot the volume, modify size, then on the host run `lsblk`, `sudo growpart /dev/nvme0n1 1`, `sudo xfs_growfs -d /`, `df -h /`. Say "done". |
| OA-05 | 5 test accounts: Free, Plus, Pro, Org, Super Admin | Playwright role matrix, gates | Create the 5 accounts and grant packages. Put the 10 E2E_* names (`E2E_FREE_EMAIL`, `E2E_FREE_PASSWORD` and the same for PLUS, PRO, ORG, ADMIN) in the server env file. Say "ready". |
| OA-06 | Staging host decision and cost | P12, migration tests, WT-52 | Pick A (new small EC2, about 30 to 40 USD/month), B or C. Doc recommends A. Tell the Lead the host name. |
| OA-33 | Rotate the secrets shown in chat on 2026-12-09: AWS key ending `JKLB`, `SECRET_KEY`, Postgres password | safety | Create the new AWS key in IAM and say "new key ready". The Lead gives a hidden-prompt command. Old key goes inactive only after PASS. |
| New AWS key | New access key for the SES and Bedrock IAM user (part of OA-33) | AI calls and email | Create it in IAM. Type it only at the hidden server prompt. Never in chat. |
| OA-WT10 | Staging environment for the route-guard work | WT-52a, WT-52b, login parts of WT-VAL-1 to 6 | Same decision as OA-06. |
| OA-AR10 | Read the AI-written Arabic admin help (marked `draft_ai`) | AR10a-d, CLOSE-1..5 keys; AR13 gate flip | Read the review sheet. Mark each string approve or change. Say "approved". |
| OA-02 (SES production) | See OA-02 above | SES production for r16 mail flags | Same as OA-02. |
| G4 review | Review the 11 draft domain packs and their Arabic text (machine-drafted) | G4 `c3de30d3`; no pack goes live before this | Read each pack and its Arabic. Mark approve or change. Say "approved". |
| DejaVu font (E5) | PDF handout (E5) needs the DejaVu font on the server | E5 Arabic PDF | Install the DejaVu font package on the host (or tell the Lead the font path). Say "done". |
| SES production (OA-02) before mail flags | No mail flag may go ON before SES production access | campaigns, feedback mail (C9), all mail flags | Finish OA-01 and OA-02 first. Then the Lead switches mail flags ON one at a time. |
| r16 retry paste | Paste the fixed sheet again on the host | r16 deploy | Section 5, group 1. |

Also open, from the audit: OA-36 (Channels and ASGI approval; E7, E8, H6), OA-WT9 (licence read for 3 packages), OA-WT3 (VAPID key names), OA-WT6 (sound assets), OA-08 (enrol 3 staff in MFA before `ADMIN_MFA_REQUIRED`), OA-15 (payments to live), P27 questions 3, 5, 9, 10, 11 (defaults taken, see section 4).

## 4. Decisions I made (defaults taken, owner may change)

| Decision | Reason |
|---|---|
| P27 Q3: review limit 10 per day free, 30 per day paid | Keeps load and AI spend low; one registry row to change. |
| P27 Q5 | Default taken in the P27 plan; see `P27-PLAN.md` section 11. |
| P27 Q9: H5P content licences CC BY and CC0 only | Avoids licence risk. |
| P27 Q10: paid only | H5P and the review queue gate on paid packages. |
| P27 Q11: serve H5P from the same site at `/h5p-content/` | One origin, simpler CSP; needs an nginx proxy rule. |
| axe-core instead of vitest-axe (chat-3) | Reviewer decision for the J07a accessibility kit. |
| Lone `<` and `>` kept in the LiaScript (J10) parser | Plain text must not be lost; judged OK. |
| Session AI (B1b) runs only on a human-approved outline | A draft outline returns 409 with EN and AR text. Lead decision. |
| RG1 shipped in two parts | PR 432 first (small, safe); the C, D, B1a, J batch second. |
| An unknown model price shows as "unknown", not 0 (B1c cost log) | A zero would hide real spend. |
| E5 uses its own Arabic shaping (no new dependency) | Avoids a new package and licence read; needs the DejaVu font on the server. |
| Order: r16 -> RG1 p1 -> RG0 -> RG1 p2 | Same as the next row; RG1 ships in two parts. |
| Release order r16, RG1 part 1, RG0, RG1 part 2 | Agreed with the supervisor; RG0 changes nginx, so it goes after the DB-light RG1 part 1. |
| `WT_DARK_404_ENABLED` OFF in RG0 | Turn ON in a later tag after EN and AR screenshots. |
| No new flag turned ON for RG1 part 1 | The 18 RG1 flags have no reader (grep). Only `DECKS_ENABLED` has one. |
| `users 0019` has `db_default=False` | r16 code can still insert profiles after a rollback. |
| `kb.url_fetch`, `CARD_QUALITY_BLOCKING`, `PROGRAMS_CERT_RULES_ENABLED` stay OFF | SSRF not reviewed; blocking publish is an owner call; cert rules need a one-cohort test. |
| `LIVE_REALTIME_ENABLED` stays OFF | No Channels package approved (OA-36); live class uses polling. |
| `ops.mailboxes_max` default 5 | Spec names no number. |
| `ADMIN_SESSION_IDLE_MINUTES` default 30 | Spec names no number. |
| Live join: sign-in always required, no guests | ADR left it open; safer. |
| P27 permission codes are role-only, sensitivity high | Default; Lead may change. |
| Deploy by owner-run paste sheets only | No `deploy.yml`, no workflow scope. |

## 5. Deploy commands

The reviewed sheets are the commands. Nothing new was written here. Host `ubuntu@ip-172-31-34-239`. Use ONE SSH session per group. Paste each part ONCE and wait for the prompt. If a part prints `STOP`, do not paste the next part. Send the STOP line, then open a new SSH session and start at part 01.

Verify URL for every group: https://edu.usamif.com/api/v1/health/ . Expect `"status": "healthy"`, `"migrations_pending": false` and the commit below.

Base folder: `/home/ec2-user/projects/usam-ops-status/outputs/eusam/`

### 5.1 Group 1: r16

- Sheet: `DEPLOY-release-16.md`. Paste parts: `DEPLOY-release-16-parts/part-NN.md`.
- Tag `release-20261215-16`, sha `925afb88c28ab41ac553c7f2c9e8c28626c36b6c`. Known, not PENDING. Sheet version: r16 fix-3.
- Live before: r15 `29d17ac2`. All 19 r16 migrations are already in the database (the earlier run rolled back code only), so use the resume path (R, R2).
- Paste order: `01`, `02`, `03`, `04`, `05`, `06`, `R`, `R2`, `09`, `10`, `11`, `12`, `13`, `14`, `15`, `16`. Each ONCE. Do not paste 07, 08 (R and R2 replace them) or 17 to 20 (undo).
- Note: `part-00.md` (the index) still says "02 to 08" for checks. Follow this order.
- Expected lines:
  - after 01: `SHEET r16 fix-3 PART 01 LOADED`, `CONFIG SAVED: release-20261215-16 925afb88...`, `SUMMARY|part=0|result=PASS|r16_tag=release-20261215-16|r16_sha=925afb88c28ab41ac553c7f2c9e8c28626c36b6c`
  - after 02 and 03: `SHEET r16 fix-3 PART 02 LOADED`, `SHEET r16 fix-3 PART 03 LOADED`
  - after R2: `PART R PASS. Dump: ...` and `SUMMARY|part=R|result=PASS|start=<r15 sha>|steps=r16|r16_migrations_already_applied=...|dump=...|flags=PASS|dup_refs=0|COUNTS|...`
  - after 16: `PART 2 PASS: deployed 925afb88...` and `SUMMARY|final|result=PASS|start=29d17ac2...|end=925afb88...|migrations_applied=0 ...|health=200+commit+migrations_pending_false|live_checks=...|verify_production=...`
- Expect health commit: `925afb8`.
- Send the `SUMMARY|part=0`, `SUMMARY|part=R` and `SUMMARY|final` lines back to the Lead.
- Rollback: the sheet rolls back by itself on a failed step and prints `ROLLED BACK` or `ROLLBACK FAILED`. It restores code, `release.env` and web root; the database is kept (additive). By hand, code only: block B1 in `DEPLOY-release-16-flags-and-urls.md`. Database restore: parts 17 to 20 (type `RESTORE`); result line `SUMMARY|part=3|result=PASS`.
- Flags and URLs: `DEPLOY-release-16-flags-and-urls.md` (read it all; section A4 holds the `flag_on` helper block, paste it once per session). Only after `PART 2 PASS`, one at a time, wait for `FLAG_ON_PASS`; each prints `SUMMARY|part=flags|flag=NAME|result=PASS`.

Check only first:

```bash
for N in PROGRAMS_ENABLED EMAIL_UNSUBSCRIBE_LIVE PEOPLE_IMPORT_ENABLED MAILBOX_ADMIN_API_ENABLED JOURNEY_V2_ENABLED SIM_ENGINE_V2_ENABLED PRACTICE_V2_ENABLED; do echo "CHECK|$N|$(flag_read $N)"; done
for K in masar.programs masar.staff_assistant ai.agent; do echo "CHECK|$K|$(dbflag_read $K)"; done
```

Group 1, programs (undo: `flag_set NAME false`):

```bash
flag_on PROGRAMS_COHORTS_ENABLED PROGRAMS_ENABLED
flag_on PROGRAMS_VERSIONS_ENABLED PROGRAMS_ENABLED
flag_on PROGRAMS_MATERIALS_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_LEARNER_PATH_ENABLED PROGRAMS_MATERIALS_ENABLED
flag_on PROGRAMS_LEARNER_STATE_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_DASHBOARD_ENABLED PROGRAMS_COHORTS_ENABLED
flag_on PROGRAMS_SPONSORS_ENABLED PROGRAMS_COHORTS_ENABLED
```

Group 2, staff pages and r16 features (undo: env `flag_set NAME false`; DB `dbflag_set key False`):

```bash
flag_on OPS_LIVE_TRACKING_ENABLED
dbflag_on ops_live_tracking_enabled
dbflag_on ops_mailboxes_enabled
dbflag_on people_import_enabled
dbflag_on admin_session_list
dbflag_on integrations_rotation
flag_on PROMO_BATCH_TOOLS_ENABLED
flag_on SIM_PUBLISH_GATE_ENABLED
flag_on SIM_DAILY_ENABLED SIM_ENGINE_V2_ENABLED
flag_on OPS_AT_RISK_ENABLED
flag_on EMAIL_AI_TEMPLATE_DRAFTS_ENABLED
```

Group 3, course access gate. Run this first; switch ON only if the last line is `READY|yes`. Undo: `dbflag_set entitlements.course_access False` (instant). If a learner gets a 403 on a paid course, undo first and tell the Lead.

```bash
( cd "$R/backend" && env -u AWS_ACCESS_KEY_ID -u AWS_SECRET_ACCESS_KEY $DJ "$PY" manage.py check_course_access_readiness 2>&1 | tail -30 )
dbflag_on entitlements.course_access
```

Group 4, AI spend. First open https://edu.usamif.com/admin/ai-control and check "Budgets & Limits" shows the cap. Undo: `flag_set NAME false`.

```bash
flag_on DECKS_ENABLED
flag_on PROGRAMS_MASAR_CONTEXT_ENABLED PROGRAMS_COHORTS_ENABLED
```

Candidates (all in the tag):

```bash
flag_on ADMIN_ACCESS_ENABLED
dbflag_on admin_access_enabled
dbflag_on kb.embeddings
```

After the last flag, restart the workers once:

```bash
for U in eusam-rq-worker eusam-rq-email-worker; do if systemctl list-unit-files "$U.service" --no-legend 2>/dev/null | grep -q "$U"; then sudo systemctl restart "$U" && echo "$U restarted"; fi; done
```

Do NOT turn ON: `kb.url_fetch`, `CARD_QUALITY_BLOCKING`, `PROGRAMS_CERT_RULES_ENABLED`, `LIVE_REALTIME_ENABLED`, `ADMIN_MFA_REQUIRED`, `PAYMENTS_ENABLED`, `PROGRAMS_AUTOMATIONS_ENABLED`, `MAILBOX_POOLS_ENABLED`, `AI_VAULT_ENABLED`. Full list: section A5 of the flags file.

Set manually: the flags above (after PASS); the SES items (OA-01, OA-02) before any mail flag; `entitlements.course_access` only on `READY|yes`.

### 5.2 Group 2: RG1 part 1 (PR 432)

- Sheet: `DEPLOY-release-rg1.md`. Parts: `DEPLOY-release-rg1-parts/part-NN.md`. Index: `part-00.md`. Version: rg1 fix-2.
- Tag and sha: **PENDING**. PR 432 head is `2966be85` and it is not merged. The Lead fills part 01 after merge. While PENDING, the sheet refuses to run. Do not paste it.
- Paste order: `01`, `02`, `03`, `04` to `08` (must end `PART 1 PASS`), `09` to `16` (must end `PART 2 PASS`). Each ONCE, one session. Parts 17 to 20 are the undo (type `RESTORE`).
- Expected lines: after 01 `SUMMARY|part=0|result=PASS|rg1_tag=...|rg1_sha=...`; after 08 `SUMMARY|part=1|result=PASS|start=<r16 sha>|rg1=<sha>|dump=...|flags=PASS|dup_refs=0`; after 16 `SUMMARY|final|result=PASS|...|verify_production=...`.
- Migrations: users 0019, decks 0005 (2). If both are already applied, part 13 prints `already applied (resume)`.
- Health commit to expect: the RG1 sha (PENDING).
- After PASS only (parts 21 to 25): 21 and 22 define the flag helpers; 23 asks for an email (paste it ALONE; the email is typed hidden and never printed); 24 seeds the registry and sets one account to Arabic (`SUMMARY|part=post|result=PASS|seed=ok|ar3=ok`); 25 only prints checks.
- Flags to turn ON: none needed to see the new screens. Optional: `flag_on DECKS_ENABLED` only if part 25 prints `CHECK|DECKS_ENABLED|FLAGVALUE False` and you want decks (AI spend). Undo: `flag_set DECKS_ENABLED false`. Leave the other 18 RG1 flags OFF (no reader). Details: `DEPLOY-release-rg1-flags-and-urls.md`.
- Where to look: `/admin/programs/<programId>/deck-settings`, the admin language toggle in the side bar, the cohort page.
- Rollback: the sheet's part 16 returns to r16 `925afb88` by itself. By hand: parts 17 to 20 (type `RESTORE`; data written since is lost).
- Set manually: the owner email (part 23, hidden); nothing else.

### 5.3 Group 3: RG0

- Sheet: `DEPLOY-release-rg0.md`. Parts: `DEPLOY-release-rg0-parts/part-NN.md`. Index: `part-00.md`. Version: rg0 fix-1.
- Contents: WT-01 sitemap, WT-03 dark 404 (OFF). 0 migrations. Changes the nginx file.
- Tags and shas: **PENDING** (RG0 branches are not pushed). Goes live AFTER r16 and RG1 part 1. The sheet refuses to run while PENDING.
- Paste order: `01`, `02`, `03`, `04` to `09` (must end `PART 1 PASS`), `10` to `19` (must end `PART 2 PASS`). Each ONCE, one session. Part 14 is run-once. Parts 20 to 22 are the undo (type `UNDO`). Part 23 undoes nginx only.
- Expected lines: `SUMMARY|part=0|result=PASS|rg1_sha=...|rg0_tag=...|rg0_sha=...|wt03_on=no`; `SUMMARY|part=1|result=PASS|...|nginx_diff_lines=N`; `SUMMARY|part=nginx|diff_lines=N|changed=...|sitemap=PASS`; `SUMMARY|final|result=PASS|...|migrations_applied=0|migrations_already_applied=0|nginx_diff_lines=N|sitemap=PASS|...`.
- Health commit to expect: the RG0 sha (PENDING).
- Flags to turn ON: none. `WT03_ON` stays `no` (WT-03 is OFF). Undo for WT-03: nothing to undo.
- Look at: https://edu.usamif.com/sitemap.xml (XML with `<urlset>`), https://edu.usamif.com/robots.txt (last line `Sitemap: https://edu.usamif.com/sitemap.xml`), and any wrong URL (the old 404 look).
- Rollback: parts 20, 21, 22 (type `UNDO`) put back the RG1 code, web root and nginx file. Part 23 alone puts back the nginx file. No database restore needed.
- Set manually: nothing. The live nginx path was not seen by the writer.

### 5.4 Group 4: RG1 part 2

- Contents: C4a-c, C2, D5, J04a, J08a, J06, J10, AR6a, AR6b, J07a, CLOSE-1 (9 W1 heads plus CLOSE-1 plus a flags fix). Branch `eusam/release-rg1b-batch`, head `9f0a9507`. Delta judge APPROVE.
- PR 434: head `ffa81cc8`, CI green on Postgres (11:50). Merge waits for you and the release order.
- Sheet: "sheet rg1b fix-1" is approved. Tag and sha: **PENDING** until merge. The sheet refuses to run while PENDING. Do not run anything for this group yet; it goes after RG0.
- Migrations expected: notifications 0008, payments 0018, programs 0020, learning 0002, courses 0129.
- Flags (all OFF): `EMAIL_CAMPAIGNS_ENABLED`, `OPS_SEGMENTS_ENABLED`, `PARTNER_ATTRIBUTION_ENABLED`, `PROGRAMS_BUILDER_ENABLED` (AI spend), `HINT_WEIGHTS_MODE` shadow only, `H5P_EMBED_ENABLED`, `MASAR_TUTOR_PEDAGOGY_ENABLED`, `LIA_IMPORT_ENABLED`. Names come from build reports, not code. Campaign sending stays OFF until SES production (OA-02).
- Verify URL: https://edu.usamif.com/api/v1/health/ with the new sha (PENDING).
- After RG0 merges, main is merged into this branch with a plain merge, then re-judged on the conflicts only.
