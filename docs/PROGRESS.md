# PROGRESS (the only tracker)

Owner order 2026-12-06: this file is the only tracker. It replaces `docs/EXECUTION_CHECKLIST.md`, which stays as a one-line pointer with its old text under "Archived". Update this file in the same PR as the work.

Written 2026-12-06 from: main `6ac52b4`, `docs/decisions/*-SLICE1-PLAN.md`, `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md`, `docs/closeout/REMAINING.md`, the lead's facts of 2026-12-06, and the files `OPEN_PRS.tsv` and `MERGED_PRS.tsv` (made 2026-12-05, may be stale). PR state was not re-read from GitHub for this file. PR link form: `https://github.com/mohamedsaber3108/E_USAMM/pull/<number>`.

## Rule for "done"

- Done = merged to main with CI green. Nothing else counts.
- Release 1 PRs count as "in release 1, not merged" until PR 174 (release/1 to main) merges. They are not in the % done.
- Release 1 = branch `release/1` at `7632950`, PR 174, not merged.
- No claim without a PR number or other evidence. A task with no PR is "not started".
- The % is merged tasks / planned slice-1 tasks. It does not measure quality or what is live.
- Planned = the task table of the phase slice-1 plan on main. A phase with no plan on main shows n/a.
- PRs 106 and 108 are in the release 1 list, but `MERGED_PRS.tsv` and the git log show them merged to main already. They are counted as merged. Lead to confirm.

## Top board

### Overall
| Count | Tasks |
|---|---|
| Planned (slice 1, plans on main) | 136 |
| Merged to main | 17 (12%) |
| In release 1, not merged (PR number known) | 56 |
| Not started (no PR) | 63 |
| Deployed | 0 |

Plans on main since the last board: P08 (10 tasks, PR 177) and P10 (6 tasks, PR 176). They add 16 not-started tasks, so the planned total went from 120 to 136.

### Per phase (P00 to P18)
| Phase | Merged | In release 1, not merged | Not started | Planned | % done | Note |
|---|---|---|---|---|---|---|
| P00 | 3 | 1 | 0 | 4 | 75% | PRs 90, 91, 92 merged; 93 in release 1 |
| P01 | 10 | 1 | 1 | 12 | 83% | 111 in release 1; T12 pilot not started |
| P02 | 0 | 9 | 6 | 15 | 0% | |
| P03 | - | - | - | n/a | n/a | plan in progress |
| P04 | 0 | 6 | 4 | 10 | 0% | |
| P05 | - | - | - | n/a | n/a | plan PR 182 open |
| P06 | 2 | 7 | 1 | 10 | 20% | 100, 105 merged |
| P07 | 0 | 6 | 9 | 15 | 0% | |
| P08 | 0 | 0 | 10 | 10 | 0% | plan on main (PR 177) |
| P09 | 2 | 5 | 2 | 9 | 22% | 136, 164 merged |
| P10 | 0 | 0 | 6 | 6 | 0% | plan on main (PR 176) |
| P11 | 0 | 1 | 2 | 3 | 0% | shares the P09-P11 plan (PR 133 merged) |
| P12 | - | - | - | n/a | n/a | plan PR 183 open |
| P13A | - | - | - | n/a | n/a | plan PR 185 open |
| P13B | 0 | 1 | 6 | 7 | 0% | |
| P13C | - | - | - | n/a | n/a | plan in progress |
| P14 | - | - | - | n/a | n/a | plan PR 184 open |
| P15 | 0 | 7 | 4 | 11 | 0% | |
| P16 | 0 | 3 | 5 | 8 | 0% | last known review state: changes requested on 160, 172 |
| P17 | - | - | - | n/a | n/a | plan in progress |
| P18 | 0 | 9 | 7 | 16 | 0% | slice 1 = AI Control (section 3). P18-full plan in progress |

### Per track (tracks from `docs/kiro-pack/07_CONSISTENCY_AND_OWNERSHIP.md` and the owner order)
P00 is outside every track.
| Track | Phases | Merged | In release 1, not merged | Not started | Planned | % done |
|---|---|---|---|---|---|---|
| T1 | P06 + P18 section 3 | 2 | 16 | 8 | 26 | 8% |
| T2 | P01 + P02 | 10 | 10 | 7 | 27 | 37% |
| T3 | P07 > P13B > P13A > P13C | 0 | 7 | 15 | 22 | 0% (P13A, P13C no plan on main) |
| T4 | P15 > P16 | 0 | 10 | 9 | 19 | 0% |
| T5 | P17 | - | - | - | n/a | n/a (plan in progress) |
| T6 | P04 > P05 > P14 | 0 | 6 | 4 | 10 | 0% (P05, P14 no plan on main) |
| T7 | P09 + P11 + P03 | 2 | 6 | 4 | 12 | 17% (P03 no plan) |
| T8 | P08 + P10 | 0 | 0 | 16 | 16 | 0% |
| P00 | outside tracks | 3 | 1 | 0 | 4 | 75% |
| Overall | | 17 | 56 | 63 | 136 | 12% |

Track sums: merged 2+10+0+0+0+2+0 = 14, plus P00 3 = 17. Planned 26+27+22+19+10+12+16 = 132, plus P00 4 = 136.

### Agents running now (the Lead fills this)
| Agent / chat | Task or PR | Branch | Started (UTC) | Budget | Last report |
|---|---|---|---|---|---|
| | | | | | |

### Ready queue
Ready = not started, and the plan names no dependency, or the dependency is merged to main. Dependencies of tasks outside this list were not checked in full.

Plans in progress or open (no task table on main yet, so no task can be queued): P03, P05 (PR 182), P12 (PR 183), P13A (PR 185), P13C, P14 (PR 184), P17, P18-full.

| Order | Task | Why ready | Source |
|---|---|---|---|
| 1 | P01-T12 Pilot courses | T10 (journeyize command) merged in PR 106 | `P01-SLICE1-PLAN.md` |
| 2 | P08-T2 Tool registry core | plan names no dependency | `P08-SLICE1-PLAN.md` |
| 3 | P08-T9 Certificate template drafts | plan names no dependency on main; check the courses migration number at build time | `P08-SLICE1-PLAN.md` |
| 4 | P10-T1 `api.programs` app, Program and ProgramItem | dependency: none (main) | `P10-SLICE1-PLAN.md` |
| 5 | P10-T5 `Domain.lesson_recipe` and `seed_domain_recipes` | dependency: none (main) | `P10-SLICE1-PLAN.md` |
| 6 | Follow-up rows in `docs/closeout/REMAINING.md` marked P1 and P2 for code already in release 1 | start after PR 174 merges, so they build on the merged code | `docs/closeout/REMAINING.md` |

Everything else not started waits on a release 1 PR (stack on release/1 or wait for 174). Examples: P08-T1 shares `ai_service.py` with PR 157; P08-T3 needs the permission catalogue of PR 98; P10-T2 to T4 and T6 need P10-T1.

### Blocked items and owner asks
1. Run the v5 deploy block (`DEPLOY_RELEASE_1_v5`) after the release tag is set. Agents have no server access.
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
- Next deploy: `release-YYYYMMDD-1` through `DEPLOY_RELEASE_1_v5`, after PR 174 merges and CI is green. Backup first, and record its id.

## Package table

Status words: merged (on main) / in release 1 (open PR, not merged) / not started (no PR). Merged and deployed are yes or no. Every row is deployed = no. Evidence = the PR (link form above) or the plan file.

Release 1 PRs with no plan task: 126, 128, 131, 135 (see "Unmapped"). Release 1 PRs 178, 179, 180, 181 are not in the input files, so their titles and tasks are not known here. Lead to map them.

| Phase | Track | Task | Title | Layer | Owner files / apps | PR | Status | Merged | Deployed | Evidence |
|---|---|---|---|---|---|---|---|---|---|---|
| P00 | - | P00-R | Code-only audit report | docs | docs/audit | 90 | merged | yes | no | PR 90 |
| P00 | - | P00-F01 | Redact AWS key id from 4 old docs | docs | docs | 92 | merged | yes | no | PR 92 |
| P00 | - | P00-F02 | Default DRF throttles, permission guard test | backend | config settings, tests | 91 | merged | yes | no | PR 91 |
| P00 | - | P00-F03 | Per-user AI budget on workspace, practice, dynamic sim | backend | ai, ai_workspace, practice, simulations | 93 | in release 1 | no | no | PR 93 |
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
| P01 | T2 | P01-T11 | /learn/:slug journey player | frontend | frontend learn pages | 111 | in release 1 | no | no | PR 111 |
| P01 | T2 | P01-T12 | Pilot courses | data | courses | - | not started | no | no | P01-SLICE1-PLAN.md |
| P02 | T2 | P02-T1 | Variant registry and validators | backend | courses cards | 118 | in release 1 | no | no | PR 118 |
| P02 | T2 | P02-T2 | Deterministic grader | backend | courses cards | 118 | in release 1 | no | no | PR 118 |
| P02 | T2 | P02-T3 | Learner-safe card read, no answer keys | backend | courses journey | 119 | in release 1 | no | no | PR 119 |
| P02 | T2 | P02-T4 | Grade attempts server-side | backend | courses journey | 121 | in release 1 | no | no | PR 121 |
| P02 | T2 | P02-T5 | Card.objectives M2M, Card.concept FK | backend | courses | 151 | in release 1 | no | no | PR 151 |
| P02 | T2 | P02-T6 | Card registry, McqCard renderer | frontend | frontend learn | 120 | in release 1 | no | no | PR 120 |
| P02 | T2 | P02-T7 | Card quality rules in warning mode | backend | courses cards | 144 | in release 1 | no | no | PR 144 |
| P02 | T2 | P02-T8 | ConceptMastery, mastery rule | backend | learning | 162 | in release 1 | no | no | PR 162 |
| P02 | T2 | P02-T9 | Drag-and-drop and other renderers | frontend | frontend learn | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T10 | Exit ticket with confidence | backend+frontend | courses, frontend learn | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T11 | code_challenge, practice-only | backend | courses, practice | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T12 | Module Mastery Check, remediation, question bank | backend | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T13 | Generation emits the journey schema | backend | courses generation | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T14 | Read-only remediation list for seed courses | docs/data | courses | - | not started | no | no | P02-SLICE1-PLAN.md |
| P02 | T2 | P02-T15 | Legacy answer-key leak follow-up | backend | courses serializers | 123 | in release 1 | no | no | PR 123 |
| P04 | T6 | P04-T1 | Bound and validate legacy AI output (KPI clamp) | backend | simulations | 134 | in release 1 | no | no | PR 134 |
| P04 | T6 | P04-T2 | Engine core, engine_version, seed | backend | simulations | 138 | in release 1 | no | no | PR 138 |
| P04 | T6 | P04-T3 | definition_v2 validator, tick snapshots | backend | simulations | 147 | in release 1 | no | no | PR 147 |
| P04 | T6 | P04-T4 | stocks_flows kind, events engine, fixture | backend | simulations | 156 | in release 1 | no | no | PR 156 |
| P04 | T6 | P04-T5 | Runtime API behind SIM_ENGINE_V2_ENABLED | backend | simulations | 158 | in release 1 | no | no | PR 158 |
| P04 | T6 | P04-T6 | AI skin: narrator and classifier | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T7 | Competency engine v1 | backend | simulations | 170 | in release 1 | no | no | PR 170 |
| P04 | T6 | P04-T8 | Certification rule model and evaluator | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T9 | Balance job | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P04 | T6 | P04-T10 | Legacy adapter proof | backend | simulations | - | not started | no | no | P04-SLICE1-PLAN.md |
| P06 | T1 | P06-T1 | Permission catalogue, finance adapter | backend | core permission_catalogue | 96 | in release 1 | no | no | PR 96 |
| P06 | T1 | P06-T2 | DRF HasPermission class | backend | core | 98 | in release 1 | no | no | PR 98 |
| P06 | T1 | P06-T3 | Replace local IsSuperuser with HasPermission | backend | admin views | - | not started | no | no | P06 plan on PR 96 |
| P06 | T1 | P06-T4 | Audit extra columns | backend | core audit | 98 | in release 1 | no | no | PR 98 |
| P06 | T1 | P06-T5 | FeatureFlag rollout columns, evaluator, /api/v1/flags/ | backend | admin_ai | 100 | merged | yes | no | PR 100 |
| P06 | T1 | P06-T6 | access app: roles and grants | backend | access | 107 | in release 1 | no | no | PR 107 |
| P06 | T1 | P06-T7 | ops app: ApprovalRequest and policy | backend | ops | 110 | in release 1 | no | no | PR 110 |
| P06 | T1 | P06-T8 | Admin capability matrix doc | docs | docs | 105 | merged | yes | no | PR 105 |
| P06 | T1 | P06-T9 | Admin shell, grouped sidebar | frontend | frontend admin | 113 | in release 1 | no | no | PR 113 |
| P06 | T1 | P06-T10 | Staff TOTP MFA, recovery codes, step-up | backend | users | 140 | in release 1 | no | no | PR 140 |
| P07 | T3 | P07-T1 | Finance audit trail | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T2 | Order reference v2 behind ORDER_REF_V2 | backend | payments | 149 | in release 1 | no | no | PR 149 |
| P07 | T3 | P07-T3 | Transaction center API | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T4 | Transaction center UI | frontend | frontend admin | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T5 | sandbox_fake gateway | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T6 | PAYMENTS_ENABLED kill switch | backend | payments | 141 | in release 1 | no | no | PR 141 |
| P07 | T3 | P07-T7 | Promo engine core, BundlePromotion adapter | backend | payments, bundles | 155 | in release 1 | no | no | PR 155 |
| P07 | T3 | P07-T8 | Promo preview endpoint, checkout field | backend+frontend | payments, frontend checkout | 165 | in release 1 | no | no | PR 165 |
| P07 | T3 | P07-T9 | BundleAdapter, read only | backend | bundles, courses | 171 | in release 1 | no | no | PR 171 |
| P07 | T3 | P07-T10 | Order can point at bundles.Bundle | backend | payments, bundles | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T11 | Pending order expiry and price lock | backend | payments | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T12 | Receipt numbers, credit notes | backend | payments | 168 | in release 1 | no | no | PR 168 |
| P07 | T3 | P07-T13 | Refund and export approval wiring | backend | payments, ops | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T14 | Checkout return, cancel, expired, failed states | frontend | frontend checkout | - | not started | no | no | P07-SLICE1-PLAN.md |
| P07 | T3 | P07-T15 | Metric dictionary | docs/backend | analytics | - | not started | no | no | P07-SLICE1-PLAN.md |
| P08 | T8 | P08-T1 | AIUsageLog writer, one row per model call | backend | services/ai_usage_log, ai_service | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T2 | Tool registry core | backend | services/agent_tools, operator_policy | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T3 | Agent permission codes and flag ai.agent | backend | core permission_catalogue, admin_ai | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T4 | Prompt-injection fence | backend | services/agent_tools | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T5 | AgentPlan and AgentToolCall records | backend+data | admin_ai models | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T6 | Agent budget and stop | backend | services/ai_budget | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T7 | draft_course_from_brief tool | backend | agent_tools, tasks | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T8 | Trends read model, ContentOpportunity | backend+data | admin_ai trends | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T9 | Certificate template drafts | backend+data | courses | - | not started | no | no | P08-SLICE1-PLAN.md |
| P08 | T8 | P08-T10 | draft_certificate_templates tool | backend | agent_tools, courses admin | - | not started | no | no | P08-SLICE1-PLAN.md |
| P09 | T7 | P09-T1 | System Health page reads the API shape | frontend | frontend admin | 136 | merged | yes | no | PR 136 |
| P09 | T7 | P09-T2 | i18n EN/AR parity test | test | frontend i18n | 142 | in release 1 | no | no | PR 142 |
| P09 | T7 | P09-T3 | Rate limiter with Redis down | backend | core ratelimit | 139 | in release 1 | no | no | PR 139 |
| P09 | T7 | P09-T4 | Origin check readiness test, runbook | test/docs | config, docs | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T5 | X-Request-ID middleware | backend | core middleware | 161 | in release 1 | no | no | PR 161 |
| P09 | T7 | P09-T6 | Error capture backend | backend | admin_ai/core | 146 | in release 1 | no | no | PR 146 |
| P09 | T7 | P09-T7 | Error capture frontend | frontend | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P09 | T7 | P09-T8 | model_gaps card on System Health | frontend+backend | admin health | 167 | in release 1 | no | no | PR 167 |
| P09 | T7 | P09-T12 | Incident runbooks | docs | docs | 164 | merged | yes | no | PR 164 |
| P10 | T8 | P10-T1 | programs app: Program, ProgramItem, flag programs | backend+data | programs, settings, admin_ai flags | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T2 | completion_rules, ProgramEnrollment, recompute | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T3 | Learner API behind the flag | backend | programs, api urls | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T4 | ProgramCertificate model and evaluator | backend+data | programs | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T5 | Domain.lesson_recipe, seed_domain_recipes | backend+data | courses | - | not started | no | no | P10-SLICE1-PLAN.md |
| P10 | T8 | P10-T6 | Learner pages /programs | frontend | frontend pages, i18n | - | not started | no | no | P10-SLICE1-PLAN.md |
| P11 | T7 | P11-T9 | Design tokens doc and guard test | docs/test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T10 | Accessibility gate (axe, jsx-a11y) | test | frontend | - | not started | no | no | P09-P11-SLICE1-PLAN.md |
| P11 | T7 | P11-T11 | RTL guard, shrink-only baseline | test | frontend | 166 | in release 1 | no | no | PR 166 |
| P13B | T3 | P13B-T1 | billing app skeleton, features, packages | backend+data | billing | 173 | in release 1 | no | no | PR 173 |
| P13B | T3 | P13B-T2 | Registry seed command | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T3 | UserPackage, overrides, resolver | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T4 | UsageCounter, consume, refund_usage | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T5 | Credits wallet and ledger | backend+data | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T6 | grant_package, revoke_package | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P13B | T3 | P13B-T7 | DRF helpers, /me/entitlements | backend | billing | - | not started | no | no | P13B-SLICE1-PLAN.md |
| P15 | T4 | P15-T1 | Rights fields on KnowledgeSource | backend+data | knowledge | 143 | in release 1 | no | no | PR 143 |
| P15 | T4 | P15-T2 | Rights in serializers, admin write path | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T3 | kb.public_library flag (API part) | backend | knowledge | 137 | in release 1 | no | no | PR 137 |
| P15 | T4 | P15-T4 | SourceDocument and SourceChunk | backend+data | knowledge | 143 | in release 1 | no | no | PR 143 |
| P15 | T4 | P15-T5 | Deterministic chunker | backend | knowledge | 143 | in release 1 | no | no | PR 143 |
| P15 | T4 | P15-T6 | Ingestion job | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T7 | Keyword retrieve() with rights filters | backend | knowledge | 150 | in release 1 | no | no | PR 150 |
| P15 | T4 | P15-T8 | Grounded generation, citations, overlap guard | backend | knowledge, courses generation | 159 | in release 1 | no | no | PR 159 |
| P15 | T4 | P15-T9 | Embeddings | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P15 | T4 | P15-T10 | Certification blueprints and coverage | backend | knowledge | 169 | in release 1 | no | no | PR 169 |
| P15 | T4 | P15-T11 | KnowledgeUpdateAlert, KB manager additions | backend | knowledge | - | not started | no | no | P15-SLICE1-PLAN.md |
| P16 | T4 | P16-T1 | Review gate reads GenerationAudit | backend | courses/qa | 160 | in release 1 (last review: changes) | no | no | PR 160 |
| P16 | T4 | P16-T2 | Card count floor of 35 | backend | courses/qa | 160 | in release 1 (last review: changes) | no | no | PR 160 |
| P16 | T4 | P16-T3 | Store the gate result | backend+data | courses/qa | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T4 | Quality Bar gate registry | backend | courses/qa | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T5 | One publish decision for all routes | backend | courses | 172 | in release 1 (last review: changes) | no | no | PR 172 |
| P16 | T4 | P16-T6 | Canon file, seed_knowledge_canon | backend/data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T7 | QualityStandard fill | data | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P16 | T4 | P16-T8 | quality_bar_report command | backend | knowledge | - | not started | no | no | P16-SLICE1-PLAN.md |
| P18 | T1 | P18-T1 | Bedrock client uses default credential chain | backend | services/ai_service | 101 | in release 1 | no | no | PR 101 |
| P18 | T1 | P18-T2 | ai_probe accepts default chain | backend | admin_ai | 102 | in release 1 | no | no | PR 102 |
| P18 | T1 | P18-T3 | ai_control permission codes | backend | core permission_catalogue | 102 | in release 1 | no | no | PR 102 |
| P18 | T1 | P18-T4 | secret_box MultiFernet helper | backend | ai | 104 | in release 1 | no | no | PR 104 |
| P18 | T1 | P18-T5 | Vault models | backend+data | admin_ai | 109 | in release 1 | no | no | PR 109 |
| P18 | T1 | P18-T6 | Log scrubber | backend | admin_ai | 109 | in release 1 | no | no | PR 109 |
| P18 | T1 | P18-T7 | Step-up service | backend | users, admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T8 | Credential resolver, client cache | backend | admin_ai | 116 | in release 1 | no | no | PR 116 |
| P18 | T1 | P18-T9 | Credentials API, write-only and masked | backend | admin_ai | 148 | in release 1 | no | no | PR 148 |
| P18 | T1 | P18-T10 | Model discovery per credential | backend | admin_ai | 157 | in release 1 | no | no | PR 157 |
| P18 | T1 | P18-T11 | Routing from AITaskRoute | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T12 | Budgets in USD and tokens | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T13 | Kill switches | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T14 | Redis invalidation for rotation | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T15 | /admin/ai-control frontend | frontend | frontend admin | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |
| P18 | T1 | P18-T16 | Rotation reminders | backend | admin_ai | - | not started | no | no | P18-AI-CONTROL-PLAN.md (PR 101) |

Task ids follow each plan file. P09 and P11 use the T1-T12 numbering of the shared P09-P11 plan.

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

### Unmapped (no planned slice-1 task, not counted in the %)
In release 1:
| PR | Title | Note |
|---|---|---|
| 126 | fix(ai_workspace): strip server-only card keys before chat and hint prompts | REMAINING P2 item |
| 128 | fix(cards): lows of PRs 123 and 126 | review fixes |
| 131 | feat(p06): owner approval thresholds, seed_approval_policies | follow-up to P06-T7 |
| 135 | feat(p18): multi-provider AI vault (ADR-P18-005) | not in the P18 plan table |
| 178, 179, 180, 181 | not in the input files | Lead to fill in title and task |

Merged to main, no task (docs, plans, ADRs, hotfixes): 127 (health hotfix), 152 (backup drill), 133, 175, 176, 177 (plans), 89, 94, 88, 124, 114, 129, 130, 132, 153, 154, 117, 112, 115, 122, 125, 145, 163, 97.
Merged to main before the pack (not part of P00-P18): PRs 20 to 87 as listed in `MERGED_PRS.tsv`. Their live status was not checked; `5f1493c` is the last known deploy.

Open PRs outside release 1: 174 (release/1 to main), 182, 183, 184, 185 (plan PRs).

### Other open work (not packages)
See `docs/closeout/REMAINING.md` for the follow-up rows: P1 items include the legacy answer-key leak (PR 123 is in release 1), TOTP key encryption (after PR 104), the gates before `ADMIN_MFA_REQUIRED`, disk space, and npm audit triage.
