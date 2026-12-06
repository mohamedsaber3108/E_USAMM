# PROGRESS (the only tracker)

Owner order 2026-12-06: this file is the only tracker. It replaces `docs/EXECUTION_CHECKLIST.md`, which stays as a one-line pointer with its old text under "Archived". Update this file in the same PR as the work.

Written 2026-12-06 (round 4) from: main `0a8638c`, `docs/decisions/*-SLICE1-PLAN.md`, `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md`, `docs/closeout/REMAINING.md`, the lead's facts of 2026-12-06, and the files `OPEN_PRS.tsv` and `MERGED_PRS.tsv` (made 2026-12-05, may be stale). PR state was not re-read from GitHub for this file. PR link form: `https://github.com/mohamedsaber3108/E_USAMM/pull/<number>`.

## Rule for "done" (board legend)

- Done = merged to main with CI green. Nothing else counts. Open PRs, "PR open" and "in progress" are not done.
- A row merged to main counts as done even if it is not deployed yet. Deployed is a separate column and is `no` for every row.
- Release 1: PR 174 (release/1 to main) was merged as `0a8638c`. Tag `release-20261206-1` points at it. Every row that was "in release 1" in the last board is now counted as merged. The row list is taken from the earlier board, not re-read from GitHub. Lead to confirm, in particular for PRs 160 and 172 (last review state was "changes requested").
- No claim without a PR number or other evidence. A task with no PR is "not started".
- The % is merged tasks / planned slice-1 tasks. It does not measure quality or what is live.
- Planned = the task table of the phase slice-1 plan on main. A phase with no plan on main shows n/a, and its PRs are listed apart and not counted.

## Top board

### Releases
| Release | Content | Tag | Status |
|---|---|---|---|
| Release 1 | PR 174 (release/1 to main), merged as `0a8638c` | `release-20261206-1` at `0a8638c` | Deploy block sent to the owner. Deploy pending. Not deployed. |
| Release 1.1 (planned) | PR 201 leaderboard privacy (users 0012); PR 200 hint level set by the server; PR 198 practice graded on the server | `release-20261206-2` (planned) | All three in review. Not merged. |

### Overall
Counts used: done = merged to main. Merged 73 of planned 136 = 53.7%, shown as 54%.

| Count | Tasks |
|---|---|
| Planned (slice 1, plans on main) | 136 |
| Merged to main (done) | 73 (54%) |
| PR open, in review (batch 2) | 8 |
| In progress (no PR yet) | 3 |
| Not started (no PR) | 52 |
| Deployed | 0 |

Check: 73 + 8 + 3 + 52 = 136.
Before this update (main `6ac52b4`): merged 17 of 136 = 12%; in release 1, not merged 56; not started 63.
Move: the 56 release 1 rows are now merged (17 + 56 = 73). Of the 63 not started, 8 now have an open PR, 3 are in progress, and 52 stay not started (63 - 8 - 3 = 52).

### Per phase (P00 to P18)
| Phase | Merged | PR open | In progress | Not started | Planned | % done (before) | Note |
|---|---|---|---|---|---|---|---|
| P00 | 4 | 0 | 0 | 0 | 4 | 100% (75%) | all merged |
| P01 | 11 | 0 | 0 | 1 | 12 | 92% (83%) | T12 pilot not started |
| P02 | 9 | 1 | 0 | 5 | 15 | 60% (0%) | PR 202 (T9) open |
| P03 | - | - | - | - | n/a | n/a | plan in progress; PR 215 (T1) open, not counted |
| P04 | 6 | 3 | 0 | 1 | 10 | 60% (0%) | PRs 197 (T8), 208 (T9), 207 (T10) open |
| P05 | - | - | - | - | n/a | n/a | plan PR 182 open |
| P06 | 9 | 0 | 0 | 1 | 10 | 90% (20%) | T3 not started |
| P07 | 6 | 1 | 0 | 8 | 15 | 40% (0%) | PR 199 (T10) open |
| P08 | 0 | 0 | 3 | 7 | 10 | 0% (0%) | T1, T2, T4 in progress |
| P09 | 7 | 0 | 0 | 2 | 9 | 78% (22%) | T4, T7 not started |
| P10 | 0 | 0 | 0 | 6 | 6 | 0% (0%) | plan on main (PR 176) |
| P11 | 1 | 0 | 0 | 2 | 3 | 33% (0%) | shares the P09-P11 plan |
| P12 | - | - | - | - | n/a | n/a | plan PR 183 open; PRs 204, 205, 206, 210, 213 open, not counted |
| P13A | - | - | - | - | n/a | n/a | plan PR 185 open |
| P13B | 1 | 2 | 0 | 4 | 7 | 14% (0%) | PRs 196 (T2), 209 (T3) open |
| P13C | - | - | - | - | n/a | n/a | plan in progress |
| P14 | - | - | - | - | n/a | n/a | plan PR 184 open; PRs 211 (T3), 214 (T1) open, not counted |
| P15 | 7 | 0 | 0 | 4 | 11 | 64% (0%) | T2, T6, T9, T11 not started |
| P16 | 3 | 1 | 0 | 4 | 8 | 38% (0%) | PR 203 (T3) open. 160, 172 counted merged via 174, Lead to confirm |
| P17 | - | - | - | - | n/a | n/a | plan in progress |
| P18 | 9 | 0 | 0 | 7 | 16 | 56% (0%) | slice 1 = AI Control (section 3). P18-full plan in progress |
| Total | 73 | 8 | 3 | 52 | 136 | 54% (12%) | |

### Per track (tracks from `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md` and the owner order)
P00 is outside every track.
| Track | Phases | Merged | PR open | In progress | Not started | Planned | % done (before) |
|---|---|---|---|---|---|---|---|
| T1 | P06 + P18 section 3 | 18 | 0 | 0 | 8 | 26 | 69% (8%) |
| T2 | P01 + P02 | 20 | 1 | 0 | 6 | 27 | 74% (37%) |
| T3 | P07 > P13B > P13A > P13C | 7 | 3 | 0 | 12 | 22 | 32% (0%) (P13A, P13C no plan on main) |
| T4 | P15 > P16 | 10 | 1 | 0 | 8 | 19 | 53% (0%) |
| T5 | P17 | - | - | - | - | n/a | n/a (plan in progress) |
| T6 | P04 > P05 > P14 | 6 | 3 | 0 | 1 | 10 | 60% (0%) (P05, P14 no plan on main) |
| T7 | P09 + P11 + P03 | 8 | 0 | 0 | 4 | 12 | 67% (17%) (P03 no plan) |
| T8 | P08 + P10 | 0 | 0 | 3 | 13 | 16 | 0% (0%) |
| P00 | outside tracks | 4 | 0 | 0 | 0 | 4 | 100% (75%) |
| Overall | | 73 | 8 | 3 | 52 | 136 | 54% (12%) |

Track sums: merged 18+20+7+10+6+8+0 = 69, plus P00 4 = 73. PR open 0+1+3+1+3+0+0 = 8. Not started 8+6+12+8+1+4+13 = 52. Planned 26+27+22+19+10+12+16 = 132, plus P00 4 = 136.

### Agents running now (the Lead fills this)
In progress per the lead's facts 2026-12-06: P08 T1, and P08 T2+T4.

| Agent / chat | Task or PR | Branch | Started (UTC) | Budget | Last report |
|---|---|---|---|---|---|
| | P08 T1 | | | | |
| | P08 T2+T4 | | | | |

### Ready queue
Ready = not started, and the plan names no dependency, or the dependency is merged or in review as named. Order as given by the lead on 2026-12-06. "After NNN" means start when that PR is merged, or stack on it.

| Order | Task | After | Note |
|---|---|---|---|
| 1 | P13B T4 | PR 209 | |
| 2 | P12 T7 and T11 | PR 210 | |
| 3 | P12 T10 | PR 206 | |
| 4 | P07 T11 | PR 199 | migration payments 0013 |
| 5 | P14 T2 | PR 214 | |
| 6 | P03 T2 | PR 215 | |
| 7 | P08 T3, T5 and T6 | | |
| 8 | P15 t9 and t11 | | |
| 9 | P16 T4 and later | | |
| 10 | P09 T7 | | |
| 11 | P10 T2 and later | PR 191 | |

Not in the lead's queue, still not started: P01-T12 Pilot courses, P10-T1 and P10-T5 (check whether PR 191 is P10-T1), and the follow-up rows in `docs/closeout/REMAINING.md` marked P1 and P2.

Plans in progress or open (no task table on main yet): P03, P05 (PR 182), P12 (PR 183), P13A (PR 185), P13C, P14 (PR 184), P17, P18-full.

### Migration numbers assigned
| App | Number | PR |
|---|---|---|
| users | 0012 | 201 |
| payments | 0012 | 199 |
| payments | 0013 | planned for P07 T11 (after 199) |
| simulations | 0014 | 197 |
| billing | 0002 | 209 |
| core | 0005 | 210 |
| practice | 0004 | 214 |
| analytics | 0002 | 215 |

### Blocked items and owner asks
1. Run the release 1 deploy block (`DEPLOY_RELEASE_1_v5`). It was sent to the owner. Tag `release-20261206-1` is at `0a8638c`. Agents have no server access. Deploy pending.
2. Login check after that deploy (owner, in a browser).
3. Bedrock IAM role: later. Keep the env keys until then.
4. Rotate the old secrets (the AWS key and 2 others that were in old docs; PR 92 only redacted them).
5. Mastercard env values: see `docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`. Payments stay off until the sandbox E2E (PR 141 holds the kill switch).
6. 17 pricing inputs from PR 185 (P13A plan).
7. Also open from REMAINING: `AI_CREDENTIALS_MASTER_KEY` generation on the server (blocks the P18 vault use); disk 95-96% full on the server; owner checks after earlier deploys. See `docs/closeout/REMAINING.md` "Blocked or owner decision".

### Deploys
- Last deploy: none since `5f1493c` (2026-12-05 17:27 UTC, frontend `bcd0f21` deployed 2026-12-05 14:54 UTC per REMAINING).
- One live hotfix, by hand: on 2026-12-05 at 22:50 UTC, migrations `users.0009` and `courses.0111` were applied to the live database `eusam_db`. The code for them is not deployed.
- Production runtime: systemd `eusam-backend.service` on host `postgres`. Not docker.
- Release 1: PR 174 merged as `0a8638c`, tag `release-20261206-1`. Deploy block sent to the owner. Deploy pending. Nothing in release 1 is marked deployed.
- Release 1.1: planned tag `release-20261206-2`. PRs 201, 200, 198, all in review. Backup first, and record its id.

## Package table

Status words: merged (on main) / PR open (open PR in review, not merged) / in progress (work running, no PR) / not started (no PR). Merged and deployed are yes or no. Every row is deployed = no. Evidence = the PR (link form above) or the plan file. Rows that were "in release 1" are now "merged" through PR 174 (`0a8638c`).

| Phase | Track | Task | Title | Layer | Owner files / apps | PR | Status | Merged | Deployed | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| P00 | - | P00-R | Code-only audit report | docs | docs/audit | 90 | merged | yes | no | PR 90 |
| P00 | - | P00-F01 | Redact AWS key id from 4 old docs | docs | docs | 92 | merged | yes | no | PR 92 |
| P00 | - | P00-F02 | Default DRF throttles, permission guard test | backend | config settings, tests | 91 | merged | yes | no | PR 91 |
| P00 | - | P00-F03 | Per-user AI budget on workspace, practice, dynamic sim | backend | ai, ai_workspace, practice, simulations | 93 | merged | yes | no | PR 93, via 174 |
| P01 | T2 | P01-T1 | structure_version, JOURNEY_V2_ENABLED flag | backend | courses | 95 | merged | yes | no | PR 95 |
| P01 | T2 | P01-T2 | unlock_policy, mastery_threshold | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T3 | LearningObjective model | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T4 | Card lesson, phase, variant, estimated_seconds | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T5 | Lesson and Module additive fields | backend | courses | 99 | merged | yes | no | PR 99 |
| P01 | T2 | P01-T6 | CardProgress fields, CardAttempt | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T7 | LessonProgress, ModuleProgress | backend | courses | 103 | merged | yes | no | PR 103 |
| P01 | T2 | P01-T8 | journey_service | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T9 | Journey API behind the flag | backend | courses | 108 | merged | yes | no | PR 108 |
| P01 | T2 | P01-T10 | journeyize_courses command, JourneyMigrationLog | backend | courses | 106 | merged | yes | no | PR 106 |
| P01 | T2 | P01-T11 | /learn/:slug journey player | frontend | frontend learn pages | 111 | merged | yes | no | PR 111, via 174 |
| P01 | T2 | P01-T12 | Pilot courses | data | courses | - | not started | no | no | P01-SLICE1-PLAN.md |
| P02 | T2 | P02-T1 | Variant registry and validators | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T2 | Deterministic grader | backend | courses cards | 118 | merged | yes | no | PR 118, via 174 |
| P02 | T2 | P02-T3 | Learner-safe card read, no answer keys | backend | courses journey | 119 | merged | yes | no | PR 119, via 174 |
| P02 | T2 | P02-T4 | Grade attempts server-side | backend | courses journey | 121 | merged | yes | no | PR 121, via 174 |
| P02 | T2 | P02-T5 | Card.objectives M2M, Card.concept FK | backend | courses | 151 | merged | yes | no | PR 151, via 174 |
| P02 | T2 | P02-T6 | Card registry, McqCard renderer | frontend | frontend learn | 120 | merged | yes | no | PR 120, via 174 |
| P02 | T2 | P02-T7 | Card quality rules in warning mode | backend | courses cards | 144 | merged | yes | no | PR 144, via 174 |
| P02 | T2 | P02-T8 | ConceptMastery, mastery rule | backend | learning | 162 | merged | yes | no | PR 162, via 174 |
| P02 | T2 | P02-T9 | Drag-and-drop and other renderers | frontend | frontend learn | 202 | PR open | no | no | PR 202, in review |
| P02 | T2 | P02-T10 | Exit ticket with confidence | backend+frontend | courses, frontend learn | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T11 | code_challenge, practice-only | backend | courses, practice | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T12 | Module Mastery Check, remediation, question bank | backend | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T13 | Generation emits the journey schema | backend | courses generation | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T14 | Read-only remediation list for seed courses | docs/data | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T15 | Legacy answer-key leak follow-up | backend | courses serializers | 123 | merged | yes | no | PR 123, via 174 |
| P04 | T6 | P04-T1 | Bound and validate legacy AI output (KPI clamp) | backend | simulations | 134 | merged | yes | no | PR 134, via 174 |
| P04 | T6 | P04-T2 | Engine core, engine_version, seed | backend | simulations | 138 | merged | yes | no | PR 138, via 174 |
| P04 | T6 | P04-T3 | definition_v2 validator, tick snapshots | backend | simulations | 147 | merged | yes | no | PR 147, via 174 |
| P04 | T6 | P04-T4 | stocks_flows kind, events engine, fixture | backend | simulations | 156 | merged | yes | no | PR 156, via 174 |
| P04 | T6 | P04-T5 | Runtime API behind SIM_ENGINE_V2_ENABLED | backend | simulations | 158 | merged | yes | no | PR 158, via 174 |
| P04 | T6 | P04-T6 | AI skin: narrator and classifier | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T7 | Competency engine v1 | backend | simulations | 170 | merged | yes | no | PR 170, via 174 |
| P04 | T6 | P04-T8 | Certification rule model and evaluator | backend | simulations | 197 | PR open | no | no | PR 197, in review. Migration simulations 0014 |
| P04 | T6 | P04-T9 | Balance job | backend | simulations | 208 | PR open | no | no | PR 208, in review |
| P04 | T6 | P04-T10 | Legacy adapter proof | backend | simulations | 207 | PR open | no | no | PR 207, in review |
| P06 | T1 | P06-T1 | Permission catalogue, finance adapter | backend | core permission_catalogue | 96 | merged | yes | no | PR 96, via 174 |
| P06 | T1 | P06-T2 | DRF HasPermission class | backend | core | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T3 | Replace local IsSuperuser with HasPermission | backend | admin views | - | not started | no | no | P06 plan on PR 96 |
| P06 | T1 | P06-T4 | Audit extra columns | backend | core audit | 98 | merged | yes | no | PR 98, via 174 |
| P06 | T1 | P06-T5 | FeatureFlag rollout columns, evaluator, /api/v1/flags/ | backend | admin_ai | 100 | merged | yes | no | PR 100 |
| P06 | T1 | P06-T6 | access app: roles and grants | backend | access | 107 | merged | yes | no | PR 107, via 174 |
| P06 | T1 | P06-T7 | ops app: ApprovalRequest and policy | backend | ops | 110 | merged | yes | no | PR 110, via 174 |
| P06 | T1 | P06-T8 | Admin capability matrix doc | docs | docs | 105 | merged | yes | no | PR 105 |
| P06 | T1 | P06-T9 | Admin shell, grouped sidebar | frontend | frontend admin | 113 | merged | yes | no | PR 113, via 174 |
| P06 | T1 | P06-T10 | Staff TOTP MFA, recovery codes, step-up | backend | users | 140 | merged | yes | no | PR 140, via 174 |
| P07 | T3 | P07-T1 | Finance audit trail | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T2 | Order reference v2 behind ORDER_REF_V2 | backend | payments | 149 | merged | yes | no | PR 149, via 174 |
| P07 | T3 | P07-T3 | Transaction center API | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T4 | Transaction center UI | frontend | frontend admin | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T5 | sandbox_fake gateway | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T6 | PAYMENTS_ENABLED kill switch | backend | payments | 141 | merged | yes | no | PR 141, via 174 |
| P07 | T3 | P07-T7 | Promo engine core, BundlePromotion adapter | backend | payments, bundles | 155 | merged | yes | no | PR 155, via 174 |
| P07 | T3 | P07-T8 | Promo preview endpoint, checkout field | backend+frontend | payments, frontend checkout | 165 | merged | yes | no | PR 165, via 174 |
| P07 | T3 | P07-T9 | BundleAdapter, read only | backend | bundles, courses | 171 | merged | yes | no | PR 171, via 174 |
| P07 | T3 | P07-T10 | Order can point at bundles.Bundle (bundle_v2) | backend | payments, bundles | 199 | PR open | no | no | PR 199, in review. Migration payments 0012 |
| P07 | T3 | P07-T11 | Pending order expiry and price lock | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md. After 199, migration payments 0013 |
| P07 | T3 | P07-T12 | Receipt numbers, credit notes | backend | payments | 168 | merged | yes | no | PR 168, via 174 |
| P07 | T3 | P07-T13 | Refund and export approval wiring | backend | payments, ops | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T14 | Checkout return, cancel, expired, failed states | frontend | frontend checkout | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T15 | Metric dictionary | docs/backend | analytics | - | not started | no | no | P07-SLICE1-PLAN.md |
| P08 | T8 | P08-T1 | AIUsageLog writer, one row per model call | backend | services/ai_usage_log, ai_service | - | in progress | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T2 | Tool registry core | backend | services/agent_tools, operator_policy | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T4 |
| P08 | T8 | P08-T3 | Agent permission codes and flag ai.agent | backend | core permission_catalogue, admin_ai | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T4 | Prompt-injection fence | backend | services/agent_tools | - | in progress | no | no | P08-SLICE1-PLAN.md. Together with T2 |
| P08 | T8 | P08-T5 | AgentPlan and AgentToolCall records | backend+data | admin_ai models | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T6 | Agent budget and stop | backend | services/ai_budget | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T7 | draft_course_from_brief tool | backend | agent_tools, tasks | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T8 | Trends read model, ContentOpportunity | backend+data | admin_ai trends | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T9 | Certificate template drafts | backend+data | courses | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T10 | draft_certificate_templates tool | backend | agent_tools, courses admin | - | not started | no | no | P08-SLICE1-PLAN.md |
| P09 | T7 | P09-T1 | System Health page reads the API shape | frontend | frontend admin | 136 | merged | yes | no | PR 136 |
| P09 | T7 | P09-T2 | i18n EN/AR parity test | test | frontend i18n | 142 | merged | yes | no | PR 142, via 174 |
| P09 | T7 | P09-T3 | Rate limiter with Redis down | backend | core ratelimit | 139 | merged | yes | no | PR 139, via 174 |
| P09 | T7 | P09-T4 | Origin check readiness test, runbook | test/docs | config, docs | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T5 | X-Request-ID middleware | backend | core middleware | 161 | merged | yes | no | PR 161, via 174 |
| P09 | T7 | P09-T6 | Error capture backend | backend | admin_ai/core | 146 | merged | yes | no | PR 146, via 174 |
| P09 | T7 | P09-T7 | Error capture frontend | frontend | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T8 | model_gaps card on System Health | frontend+backend | admin health | 167 | merged | yes | no | PR 167, via 174 |
| P09 | T7 | P09-T12 | Incident runbooks | docs | docs | 164 | merged | yes | no | PR 164 |
| P10 | T8 | P10-T1 | programs app: Program, ProgramItem, flag programs | backend+data | programs, settings, admin_ai flags | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T2 | completion_rules, ProgramEnrollment, recompute | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T3 | Learner API behind the flag | backend | programs, api urls | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T4 | ProgramCertificate model and evaluator | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T5 | Domain.lesson_recipe, seed_domain_recipes | backend+data | courses | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T6 | Learner pages /programs | frontend | frontend pages, i18n | - | not started | no | no | P10-SLICE1-PLAN.md |
| P11 | T7 | P11-T9 | Design tokens doc and guard test | docs/test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T10 | Accessibility gate (axe, jsx-a11y) | test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T11 | RTL guard, shrink-only baseline | test | frontend | 166 | merged | yes | no | PR 166, via 174 |
| P13B | T3 | P13B-T1 | billing app skeleton, features, packages | backend+data | billing | 173 | merged | yes | no | PR 173, via 174 |
| P13B | T3 | P13B-T2 | Registry seed command | backend | billing | 196 | PR open | no | no | PR 196, in review (approved) |
| P13B | T3 | P13B-T3 | UserPackage, overrides, resolver | backend+data | billing | 209 | PR open | no | no | PR 209, in review. Migration billing 0002 |
| P13B | T3 | P13B-T4 | UsageCounter, consume, refund_usage | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md. After 209 |
| P13B | T3 | P13B-T5 | Credits wallet and ledger | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T6 | grant_package, revoke_package | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T7 | DRF helpers, /me/entitlements | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P15 | T4 | P15-T1 | Rights fields on KnowledgeSource | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T2 | Rights in serializers, admin write path | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T3 | kb.public_library flag (API part) | backend | knowledge | 137 | merged | yes | no | PR 137, via 174 |
| P15 | T4 | P15-T4 | SourceDocument and SourceChunk | backend+data | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T5 | Deterministic chunker | backend | knowledge | 143 | merged | yes | no | PR 143, via 174 |
| P15 | T4 | P15-T6 | Ingestion job | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T7 | Keyword retrieve() with rights filters | backend | knowledge | 150 | merged | yes | no | PR 150, via 174 |
| P15 | T4 | P15-T8 | Grounded generation, citations, overlap guard | backend | knowledge, courses generation | 159 | merged | yes | no | PR 159, via 174 |
| P15 | T4 | P15-T9 | Embeddings | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T10 | Certification blueprints and coverage | backend | knowledge | 169 | merged | yes | no | PR 169, via 174 |
| P15 | T4 | P15-T11 | KnowledgeUpdateAlert, KB manager additions | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P16 | T4 | P16-T1 | Review gate reads GenerationAudit | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T2 | Card count floor of 35 | backend | courses/qa | 160 | merged | yes | no | PR 160, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T3 | Store the gate result | backend+data | courses/qa | 203 | PR open | no | no | PR 203, in review |
| P16 | T4 | P16-T4 | Quality Bar gate registry | backend | courses/qa | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T5 | One publish decision for all routes | backend | courses | 172 | merged | yes | no | PR 172, via 174 (Lead to confirm, last review: changes) |
| P16 | T4 | P16-T6 | Canon file, seed_knowledge_canon | backend/data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T7 | QualityStandard fill | data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T8 | quality_bar_report command | backend | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P18 | T1 | P18-T1 | Bedrock client uses default credential chain | backend | services/ai_service | 101 | merged | yes | no | PR 101, via 174 |
| P18 | T1 | P18-T2 | ai_probe accepts default chain | backend | admin_ai | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T3 | ai_control permission codes | backend | core permission_catalogue | 102 | merged | yes | no | PR 102, via 174 |
| P18 | T1 | P18-T4 | secret_box MultiFernet helper | backend | ai | 104 | merged | yes | no | PR 104, via 174 |
| P18 | T1 | P18-T5 | Vault models | backend+data | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T6 | Log scrubber | backend | admin_ai | 109 | merged | yes | no | PR 109, via 174 |
| P18 | T1 | P18-T7 | Step-up service | backend | users, admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T8 | Credential resolver, client cache | backend | admin_ai | 116 | merged | yes | no | PR 116, via 174 |
| P18 | T1 | P18-T9 | Credentials API, write-only and masked | backend | admin_ai | 148 | merged | yes | no | PR 148, via 174 |
| P18 | T1 | P18-T10 | Model discovery per credential | backend | admin_ai | 157 | merged | yes | no | PR 157, via 174 |
| P18 | T1 | P18-T11 | Routing from AITaskRoute | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T12 | Budgets in USD and tokens | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T13 | Kill switches | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T14 | Redis invalidation for rotation | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T15 | /admin/ai-control frontend | frontend | frontend admin | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T16 | Rotation reminders | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |

Task ids follow each plan file. P09 and P11 use the T1-T12 numbering of the shared P09-P11 plan.

### Batch 2 PRs in phases with no plan on main (PR open, not counted in the %)
These PRs are open and in review. The phase plan is not on main, so no planned total exists. Task names are as given by the lead, titles not known here.

| Phase | Task | PR | Status | Note |
|---|---|---|---|---|
| P03 | T1 | 215 | PR open | migration analytics 0002. T2 queued after 215 |
| P12 | T1 | 206 | PR open | T10 queued after 206 |
| P12 | T2+T12 | 213 | PR open | |
| P12 | T4 | 204 | PR open | |
| P12 | T5+T6 | 210 | PR open | migration core 0005. T7 and T11 queued after 210 |
| P12 | T9 | 205 | PR open | |
| P14 | T1 | 214 | PR open | migration practice 0004. T2 queued after 214 |
| P14 | T3 | 211 | PR open | |

### Phases with a plan not yet on main (no task rows until the plan merges)
| Phase | Track | Plan | PR | Status |
|---|---|---|---|---|
| P03 | T7 | slice 1 plan | - | in progress |
| P05 | T6 | slice 1 plan | 182 | plan PR open |
| P12 | - | slice 1 plan | 183 | plan PR open |
| P13A | T3 | slice 1 plan (17 pricing inputs for the owner) | 185 | plan PR open |
| P13C | T3 | slice 1 plan | - | in progress |
| P14 | T6 | slice 1 plan | 184 | plan PR open |
| P17 | T5 | slice 1 plan | - | in progress |
| P18-full | T1 | go-live plan | - | in progress |

### Release 1.1 and fixes outside the plan tables (not counted in the %)
| PR | Title | Status | Note |
|---|---|---|---|
| 201 | Leaderboard privacy | in review | release 1.1, migration users 0012 |
| 200 | Hint level set by the server | in review | release 1.1 |
| 198 | Practice graded on the server | in review | release 1.1 |
| 212 | django.request logging fix | PR open, in review | batch 2 |

### Unmapped (no planned slice-1 task, not counted in the %)
Were "in release 1", now merged to main with PR 174 (`0a8638c`). Lead to confirm.
| PR | Title | Note |
|---|---|---|
| 126 | fix(ai_workspace): strip server-only card keys before chat and hint prompts | REMAINING P2 item |
| 128 | fix(cards): lows of PRs 123 and 126 | review fixes |
| 131 | feat(p06): owner approval thresholds, seed_approval_policies | follow-up to P06-T7 |
| 135 | feat(p18): multi-provider AI vault (ADR-P18-005) | not in the P18 plan table |
| 178, 179, 180, 181 | not in the input files | Lead to fill in title and task |

Merged to main, no task (docs, plans, ADRs, hotfixes): 127 (health hotfix), 152 (backup drill), 133, 175, 176, 177 (plans), 89, 94, 88, 124, 114, 129, 130, 132, 153, 154, 117, 112, 115, 122, 125, 145, 163, 97, and 174 (release 1 itself).
Merged to main before the pack (not part of P00-P18): PRs 20 to 87 as listed in `MERGED_PRS.tsv`. Their live status was not checked; `5f1493c` is the last known deploy.

Open PRs outside release 1: 182, 183, 184, 185 (plan PRs), the batch 2 PRs above (196 to 199, 202 to 215), and 198, 200, 201 (release 1.1).

### Other open work (not packages)
See `docs/closeout/REMAINING.md` for the follow-up rows: P1 items include the legacy answer-key leak (PR 123 is merged with 174), TOTP key encryption (after PR 104), the gates before `ADMIN_MFA_REQUIRED`, disk space, and npm audit triage.
