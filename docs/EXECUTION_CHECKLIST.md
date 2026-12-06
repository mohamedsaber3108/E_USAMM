This file is archived. The only tracker is [PROGRESS.md](PROGRESS.md).

## Archived

The text below is the old checklist as it stood on main `6ac52b4`. Do not update it.

# EXECUTION CHECKLIST (single tracker)

Board built 2026-12-05 from the PR lists of that date (main 38045db). Every task row names a PR number. No PR number, no claim: such a task is "not started".

## Board

How the % is computed: merged slice-1 tasks divided by planned slice-1 tasks. A task counts as merged only when a merged PR carries it. "Planned" is the task table of the phase slice-1 plan (`docs/decisions/P*-SLICE1-PLAN.md`; P06 in `P06-SLICE1-PLAN.md` on PR 96, P18 in `P18-AI-CONTROL-PLAN.md` on PR 101, P09 and P11 in `P09-P11-SLICE1-PLAN.md` on PR 133; those three plans are not on main yet). P00 has no task table: planned = the report plus findings F-01, F-02, F-03 (F-10 is counted under P09 T3). A phase with no slice-1 plan has no denominator and shows n/a. The % is not a measure of quality or of what is live.

### Totals
| Count | Tasks |
|---|---|
| Planned | 120 |
| Merged | 17 (14%) |
| PR open | 53 |
| PR open, changes requested | 3 |
| Not started (no PR) | 47 |
| Deployed | 0 |

The status "approved" is not used: the PR lists give no review state. Only "changes" (PRs 160, 172) is known.

### Per phase
| Phase | Merged | Planned | % | PRs |
|---|---|---|---|---|
| P00 | 3 | 4 | 75% | 90, 92, 91 merged; 93 open |
| P01 | 10 | 12 | 83% | 95, 99, 103, 106, 108 merged; 111 open |
| P02 | 0 | 15 | 0% | open: 118, 119, 121, 151, 120, 144, 162, 123 |
| P03 | 0 | n/a | n/a | no plan |
| P04 | 0 | 10 | 0% | open: 134, 138, 147, 156, 158, 170 |
| P05 | 0 | n/a | n/a | no plan |
| P06 | 2 | 10 | 20% | 100, 105 merged; open: 96, 98, 107, 110, 113, 140 |
| P07 | 0 | 15 | 0% | open: 149, 141, 155, 165, 171, 168 |
| P08 | 0 | n/a | n/a | no plan |
| P09 | 2 | 9 | 22% | 136, 164 merged; open: 142, 139, 161, 146, 167 |
| P10 | 0 | n/a | n/a | no plan |
| P11 | 0 | 3 | 0% | open: 166 |
| P12 | 0 | n/a | n/a | no plan |
| P13A | 0 | n/a | n/a | no plan |
| P13B | 0 | 7 | 0% | open: 173 |
| P13C | 0 | n/a | n/a | no plan |
| P14 | 0 | n/a | n/a | no plan |
| P15 | 0 | 11 | 0% | open: 143, 137, 150, 159, 169 |
| P16 | 0 | 8 | 0% | changes: 160, 172 |
| P17 | 0 | n/a | n/a | no plan |
| P18 | 0 | 16 | 0% | open: 101, 102, 104, 109, 116, 148, 157 |

### Per track
Tracks as ordered by the owner. P00 is outside every track.
| Track | Phases | Merged | Planned | % |
|---|---|---|---|---|
| T1 | P06 + P18 section 3 | 2 | 26 | 8% |
| T2 | P01 + P02 | 10 | 27 | 37% |
| T3 | P07 > P13B > P13A > P13C | 0 | 22 | 0% (P13A, P13C no plan) |
| T4 | P15 > P16 | 0 | 19 | 0% |
| T5 | P17 | 0 | n/a | n/a (no plan) |
| T6 | P04 > P05 > P14 | 0 | 10 | 0% (P05, P14 no plan) |
| T7 | P09 + P11 + P03 | 2 | 12 | 17% (P03 no plan) |
| T8 | P08 + P10 | 0 | n/a | n/a (no plan) |

### Late tasks (open PR, changes requested)
| PR | Tasks | Branch |
|---|---|---|
| 160 | P16 T1, P16 T2 (review gate reads GenerationAudit; publish floor of 35 cards) | eusam/fix-p16-review-gate |
| 172 | P16 T5 (every course publish route goes through one gate) | eusam/fix-p16-publish-routes-gate |

### BLOCKED: what the owner must do
1. Run the AI master key generation (`AI_CREDENTIALS_MASTER_KEY`, name only; the value stays on the server). Blocks use of the P18 vault (PRs 104, 109, 116, 148).
2. Run the release deploy block when chat-3 hands it over. Agents have no server access.
3. Bedrock IAM role: later. Keep env keys until then.
4. Rotate the old secrets (the AWS key and 2 others that were in old docs; PR 92 only redacted them).
5. Mastercard env values (`docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`). Payments stay off until the sandbox E2E (PR 141 holds the kill switch).

### Deploys
- Last deploy: none since 5f1493c (2026-12-05 17:27 UTC, per the earlier log below). The tag is to be set by release 1.
- Next deploy: release-YYYYMMDD-1, after chat-3's cut list.
- Every PR below that merged after 5f1493c is deployed = no. No PR in the task table was merged before 5f1493c except as noted in "Unmapped".

## Task table (one row per planned slice-1 task)
Status: merged / changes / open / not started. "approved" is not used (see Totals). Deployed is "no" for every row.

| Phase | Track | Task | Title | PR | Status | Merged | Deployed |
|---|---|---|---|---|---|---|---|
| P00 | - | P00-R | Code-only audit report | 90 | merged | yes | no |
| P00 | - | P00-F01 | Redact AWS key id from 4 old docs | 92 | merged | yes | no |
| P00 | - | P00-F02 | Default DRF throttles and permission guard test | 91 | merged | yes | no |
| P00 | - | P00-F03 | Per-user AI budget on workspace, practice, dynamic simulation | 93 | open | no | no |
| P01 | T2 | P01-T1 | Course.structure_version and JOURNEY_V2_ENABLED flag | 95 | merged | yes | no |
| P01 | T2 | P01-T2 | Course unlock_policy and mastery_threshold | 99 | merged | yes | no |
| P01 | T2 | P01-T3 | LearningObjective model | 99 | merged | yes | no |
| P01 | T2 | P01-T4 | Card lesson, phase, variant, estimated_seconds | 99 | merged | yes | no |
| P01 | T2 | P01-T5 | Lesson and Module additive fields | 99 | merged | yes | no |
| P01 | T2 | P01-T6 | CardProgress fields and CardAttempt | 103 | merged | yes | no |
| P01 | T2 | P01-T7 | LessonProgress and ModuleProgress | 103 | merged | yes | no |
| P01 | T2 | P01-T8 | journey_service | 108 | merged | yes | no |
| P01 | T2 | P01-T9 | Journey API behind the flag | 108 | merged | yes | no |
| P01 | T2 | P01-T10 | journeyize_courses command and JourneyMigrationLog | 106 | merged | yes | no |
| P01 | T2 | P01-T11 | /learn/:slug journey player | 111 | open | no | no |
| P01 | T2 | P01-T12 | Pilot courses | - | not started | no | no |
| P02 | T2 | P02-T1 | Variant registry and validators | 118 | open | no | no |
| P02 | T2 | P02-T2 | Deterministic grader | 118 | open | no | no |
| P02 | T2 | P02-T3 | Learner-safe card read, no answer keys | 119 | open | no | no |
| P02 | T2 | P02-T4 | Grade attempts server-side in the attempt view | 121 | open | no | no |
| P02 | T2 | P02-T5 | Card.objectives M2M and Card.concept FK | 151 | open | no | no |
| P02 | T2 | P02-T6 | Card registry and McqCard renderer | 120 | open | no | no |
| P02 | T2 | P02-T7 | Card quality rules in warning mode | 144 | open | no | no |
| P02 | T2 | P02-T8 | ConceptMastery and mastery rule | 162 | open | no | no |
| P02 | T2 | P02-T9 | Drag-and-drop and other renderers | - | not started | no | no |
| P02 | T2 | P02-T10 | Exit ticket with confidence | - | not started | no | no |
| P02 | T2 | P02-T11 | code_challenge, practice-only | - | not started | no | no |
| P02 | T2 | P02-T12 | Module Mastery Check, remediation, question bank | - | not started | no | no |
| P02 | T2 | P02-T13 | Generation emits the journey schema | - | not started | no | no |
| P02 | T2 | P02-T14 | Read-only remediation list for seed courses | - | not started | no | no |
| P02 | T2 | P02-T15 | Legacy answer-key leak follow-up | 123 | open | no | no |
| P04 | T6 | P04-T1 | Bound and validate legacy AI output (KPI clamp) | 134 | open | no | no |
| P04 | T6 | P04-T2 | Engine core, engine_version and seed | 138 | open | no | no |
| P04 | T6 | P04-T3 | definition_v2 validator, tick snapshot storage | 147 | open | no | no |
| P04 | T6 | P04-T4 | stocks_flows kind, events engine, reference fixture | 156 | open | no | no |
| P04 | T6 | P04-T5 | Runtime API behind SIM_ENGINE_V2_ENABLED | 158 | open | no | no |
| P04 | T6 | P04-T6 | AI skin: narrator and classifier | - | not started | no | no |
| P04 | T6 | P04-T7 | Competency engine v1 | 170 | open | no | no |
| P04 | T6 | P04-T8 | Certification rule model and evaluator | - | not started | no | no |
| P04 | T6 | P04-T9 | Balance job | - | not started | no | no |
| P04 | T6 | P04-T10 | Legacy adapter proof | - | not started | no | no |
| P06 | T1 | P06-T1 | Permission catalogue and finance adapter | 96 | open | no | no |
| P06 | T1 | P06-T2 | DRF HasPermission class | 98 | open | no | no |
| P06 | T1 | P06-T3 | Replace local IsSuperuser with HasPermission | - | not started | no | no |
| P06 | T1 | P06-T4 | Audit extra columns | 98 | open | no | no |
| P06 | T1 | P06-T5 | FeatureFlag rollout columns, evaluator, /api/v1/flags/ | 100 | merged | yes | no |
| P06 | T1 | P06-T6 | access app: roles and grants | 107 | open | no | no |
| P06 | T1 | P06-T7 | ops app: ApprovalRequest and policy | 110 | open | no | no |
| P06 | T1 | P06-T8 | Admin capability matrix doc | 105 | merged | yes | no |
| P06 | T1 | P06-T9 | Admin shell, grouped sidebar | 113 | open | no | no |
| P06 | T1 | P06-T10 | Staff TOTP MFA, recovery codes, step-up | 140 | open | no | no |
| P07 | T3 | P07-T1 | Finance audit trail | - | not started | no | no |
| P07 | T3 | P07-T2 | Order reference v2 behind ORDER_REF_V2 | 149 | open | no | no |
| P07 | T3 | P07-T3 | Transaction center API | - | not started | no | no |
| P07 | T3 | P07-T4 | Transaction center UI | - | not started | no | no |
| P07 | T3 | P07-T5 | sandbox_fake gateway (PR 141 adds only the empty MPGS env names) | - | not started | no | no |
| P07 | T3 | P07-T6 | PAYMENTS_ENABLED kill switch | 141 | open | no | no |
| P07 | T3 | P07-T7 | Promo engine core and BundlePromotion adapter | 155 | open | no | no |
| P07 | T3 | P07-T8 | Promo preview endpoint and checkout field | 165 | open | no | no |
| P07 | T3 | P07-T9 | BundleAdapter, read only | 171 | open | no | no |
| P07 | T3 | P07-T10 | Order can point at bundles.Bundle | - | not started | no | no |
| P07 | T3 | P07-T11 | Pending order expiry and price lock | - | not started | no | no |
| P07 | T3 | P07-T12 | Receipt numbers and credit notes | 168 | open | no | no |
| P07 | T3 | P07-T13 | Refund and export approval wiring | - | not started | no | no |
| P07 | T3 | P07-T14 | Checkout return, cancel, expired, failed states | - | not started | no | no |
| P07 | T3 | P07-T15 | Metric dictionary | - | not started | no | no |
| P09 | T7 | P09-T1 | System Health page reads the API shape | 136 | merged | yes | no |
| P09 | T7 | P09-T2 | i18n EN/AR parity test | 142 | open | no | no |
| P09 | T7 | P09-T3 | Rate limiter with Redis down (P00 F-10) | 139 | open | no | no |
| P09 | T7 | P09-T4 | Origin check readiness test and runbook | - | not started | no | no |
| P09 | T7 | P09-T5 | X-Request-ID middleware | 161 | open | no | no |
| P09 | T7 | P09-T6 | Error capture backend (ServerError rows) | 146 | open | no | no |
| P09 | T7 | P09-T7 | Error capture frontend | - | not started | no | no |
| P09 | T7 | P09-T8 | model_gaps card on System Health | 167 | open | no | no |
| P09 | T7 | P09-T12 | Incident runbooks | 164 | merged | yes | no |
| P11 | T7 | P11-T9 | Design tokens doc and guard test | - | not started | no | no |
| P11 | T7 | P11-T10 | Accessibility gate (axe-core, jsx-a11y) | - | not started | no | no |
| P11 | T7 | P11-T11 | RTL guard, shrink-only baseline | 166 | open | no | no |
| P13B | T3 | P13B-T1 | billing app skeleton, features, packages | 173 | open | no | no |
| P13B | T3 | P13B-T2 | Registry seed command | - | not started | no | no |
| P13B | T3 | P13B-T3 | UserPackage, overrides, resolver | - | not started | no | no |
| P13B | T3 | P13B-T4 | UsageCounter, consume, refund_usage | - | not started | no | no |
| P13B | T3 | P13B-T5 | Credits wallet and ledger | - | not started | no | no |
| P13B | T3 | P13B-T6 | grant_package and revoke_package | - | not started | no | no |
| P13B | T3 | P13B-T7 | DRF helpers and /me/entitlements | - | not started | no | no |
| P15 | T4 | P15-T1 | Rights fields on KnowledgeSource | 143 | open | no | no |
| P15 | T4 | P15-T2 | Rights in serializers and admin write path | - | not started | no | no |
| P15 | T4 | P15-T3 | kb.public_library flag (PR 137 covers the API part only) | 137 | open | no | no |
| P15 | T4 | P15-T4 | SourceDocument and SourceChunk | 143 | open | no | no |
| P15 | T4 | P15-T5 | Deterministic chunker | 143 | open | no | no |
| P15 | T4 | P15-T6 | Ingestion job | - | not started | no | no |
| P15 | T4 | P15-T7 | Keyword retrieve() with rights filters | 150 | open | no | no |
| P15 | T4 | P15-T8 | Grounded generation with citations and overlap guard | 159 | open | no | no |
| P15 | T4 | P15-T9 | Embeddings | - | not started | no | no |
| P15 | T4 | P15-T10 | Certification blueprints and coverage | 169 | open | no | no |
| P15 | T4 | P15-T11 | KnowledgeUpdateAlert and KB manager additions | - | not started | no | no |
| P16 | T4 | P16-T1 | Human review gate reads GenerationAudit | 160 | changes | no | no |
| P16 | T4 | P16-T2 | Card count floor of 35 in the gate | 160 | changes | no | no |
| P16 | T4 | P16-T3 | Store the gate result | - | not started | no | no |
| P16 | T4 | P16-T4 | Quality Bar gate registry | - | not started | no | no |
| P16 | T4 | P16-T5 | One publish decision for all routes | 172 | changes | no | no |
| P16 | T4 | P16-T6 | Canon file and seed_knowledge_canon | - | not started | no | no |
| P16 | T4 | P16-T7 | QualityStandard fill | - | not started | no | no |
| P16 | T4 | P16-T8 | quality_bar_report command | - | not started | no | no |
| P18 | T1 | P18-T1 | Bedrock client uses the default credential chain | 101 | open | no | no |
| P18 | T1 | P18-T2 | ai_probe accepts the default chain | 102 | open | no | no |
| P18 | T1 | P18-T3 | ai_control permission codes | 102 | open | no | no |
| P18 | T1 | P18-T4 | secret_box MultiFernet helper | 104 | open | no | no |
| P18 | T1 | P18-T5 | Vault models | 109 | open | no | no |
| P18 | T1 | P18-T6 | Log scrubber | 109 | open | no | no |
| P18 | T1 | P18-T7 | Step-up service | - | not started | no | no |
| P18 | T1 | P18-T8 | Credential resolver with client cache | 116 | open | no | no |
| P18 | T1 | P18-T9 | Credentials API, write-only and masked | 148 | open | no | no |
| P18 | T1 | P18-T10 | Model discovery per credential | 157 | open | no | no |
| P18 | T1 | P18-T11 | Routing from AITaskRoute | - | not started | no | no |
| P18 | T1 | P18-T12 | Budgets in USD and tokens | - | not started | no | no |
| P18 | T1 | P18-T13 | Kill switches | - | not started | no | no |
| P18 | T1 | P18-T14 | Redis invalidation for rotation | - | not started | no | no |
| P18 | T1 | P18-T15 | /admin/ai-control frontend | - | not started | no | no |
| P18 | T1 | P18-T16 | Rotation reminders | - | not started | no | no |

Task ids follow the numbering in each plan file. P09 and P11 use the T1-T12 numbering of the shared P09-P11 plan (P09 has no T9-T11, P11 has only those).

## Unmapped
PRs that carry no planned slice-1 task. Not counted in the board.

Open:
| PR | Title | Why unmapped |
|---|---|---|
| 135 | feat(p18): multi-provider AI vault (ADR-P18-005) | Not a task in the P18 plan (the plan builds Bedrock first) |
| 131 | feat(p06): owner approval thresholds, seed_approval_policies | Follow-up to P06 T7, not a plan task |
| 128 | fix(cards): lows of PRs 123 and 126 | Review fixes |
| 126 | fix(ai_workspace): strip server-only card keys before chat and hint prompts | REMAINING P2 item, not a plan task |
| 133 | docs(p09,p11): slice 1 audit, plan and 10 ADRs | Plan PR, no task |

Merged, pack era (after the pack began, all after 5f1493c):
| PR | Title | Why unmapped |
|---|---|---|
| 127 | fix(health): report short commit and migrations_pending; verify_production.sh on /api/v1 | Prod 500 hotfix |
| 152 | feat(p09): backup restore drill script, runbook, fake-docker test | ADR-P09-003 item, not a T-task of the plan |
| 89, 94, 88 | Kiro pack, technical report v2, technical report | Docs |
| 124 | execution checklist status 2026-12-05 | Docs |
| 114, 129, 130, 132, 153, 154 | Slice 1 plans and ADRs (P02, P15, P04, P07, P13B, P16) | Plan PRs, no task |
| 117 | ADR-P18-004 vault secret format | ADR |
| 112, 115, 122, 125, 145, 163, 97 | REMAINING rows and notes | Docs |

Merged before the pack (not part of P00-P18). Deployed status of these was not checked; 5f1493c is the last known deploy:
20, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 40, 44, 45, 46, 47, 48, 49, 50, 51, 52, 53, 54, 55, 56, 57, 58, 59, 60, 61, 62, 63, 64, 65, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 79, 80, 81, 82, 83, 84, 85, 86, 87.

## Earlier log (2026-12-05 20:41 UTC, kept as written)

Updated: 2026-12-05 20:41 UTC (checked by the conductor from GitHub and curl). Nothing is marked done without evidence.

## Access found (names and places only)
| Item | Where | State |
|---|---|---|
| GitHub push | git remote origin (branch push works) | found |
| CI | `.github/workflows/ci.yml` | found; Actions may be disabled, see local CI notes |
| Deploy | `deploy/deploy.sh`, `deploy/rollback.sh`, `deploy/nginx-eusam.conf` | found |
| Prod verify | `scripts/verify_production.sh` | found; uses stale paths (`/api/health/`, `/api/courses/`) |
| Server SSH | not available to agents | BLOCKED - owner input |
| Staging server | does not exist | BLOCKED - owner input |
| AWS snapshot | needs owner AWS profile | BLOCKED - owner input |

## BLOCKED - owner input
- Rotate the AWS key and the 2 other secrets that were in old docs (F-01 redacted them in PR 92; rotation still needed). Rotate every credential ever shared in chats or documents before public launch.
- Location of `AI_CREDENTIALS_MASTER_KEY` on the server.
- IAM role for Bedrock.
- Approval to add `django-otp` (P06 task 10).
- Refund and export approval thresholds (P06 task 7).
- Mastercard inputs (`docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`).
- Deploys: the owner runs chat-3's server block. Agents have no server access.
- A staging server does not exist. Staging is not available.

## Main and live state
- main = 8af9579.
- Merged to main (docs only): PRs 89, 90, 92, 97, 105, 112, 114, 115, 117, 122.
- No code PR is merged. No code PR is deployed. No staging exists.
- Live: chat-3 support pack says production runs 5f1493c, deployed and verified 2026-12-05 17:27 UTC. That was before this pack's work. None of this pack's code is live.
- Rollback point for that deploy: tag `pre-closeout` 55522f1 plus the `pg_dump` in the deploy block (no backup id recorded here).
- 2026-12-05 20:41 UTC check: `/api/v1/health/` healthy. `GET /api/v1/courses/` returns 500 (reported to chat-3). `scripts/verify_production.sh`: 4 pass, 3 fail, partly from stale paths.

## Open code PRs
Deploy: chat-3 writes one server block per merge group. The owner runs it. The `pg_dump` inside the block is the backup.
All PRs below have chat-3 review APPROVED, except 121 (r2) and 123 (in review).

| PR | Phase / task | Head | CI |
|---|---|---|---|
| 91 | P00 F-02 throttle | 8749096 | needs re-run |
| 93 | P00 F-03 AI cap | 1cc8393 | needs re-run |
| 95 | P01 | 1bcec18 | needs re-run |
| 99 | P01 | bf2330a | green |
| 103 | P01 | d2fff8e | green |
| 106 | P01 | f83c74a | green |
| 108 | P01 | 559aa93 | FAILED: anonymous-write probe, fix in progress |
| 111 | P01 | 81685dc | failed via 108 |
| 96 | P06 | 7b070f0 | needs re-run |
| 98 | P06 | ee76b89 | green |
| 100 | P06 | 81c6966 | green |
| 107 | P06 | 69cf6ce | green |
| 110 | P06 | 50d60c6 | green |
| 113 | P06 | 27db6db | green |
| 101 | P18 s3 | 49ef710 | green |
| 102 | P18 s3 | b39e544 | green |
| 104 | P18 s3 | 6d909ec | green |
| 109 | P18 s3 | bc12cad | green |
| 116 | P18 s3 | e045f94 | green |
| 118 | P02 | 6cd54a8 | green |
| 119 | P02 | d29ef14 | failed via 108 |
| 120 | P02 | 5aaacaa | failed via 108 |
| 121 | P02 | ad24add | running (review r2) |
| 123 | P02, fixes REMAINING P1 answer leak | 3fa26e3 | running (in review) |

## Phases
| Phase | Status | PRs | Staging | Prod |
|---|---|---|---|---|
| Pack | docs merged (89, 90, 92, 97, 105, 112, 114, 115, 117, 122) | see above | n/a | n/a |
| P00 | done: report PR 90 merged; F-01 docs PR 92 merged; F-02 (91) and F-03 (93) open | 90, 92, 91, 93 | none exists | not deployed |
| P01 | tasks 1-11 built in PRs; task 12 pilot not started | 95, 99, 103, 106, 108, 111 | none exists | not deployed |
| P06 | tasks 1, 2, 4, 5, 6, 7, 8, 9 built; task 3 (wire HasPermission to views), 10 (django-otp, owner approval), 11 not started | 96, 98, 100, 107, 110, 113 | none exists | not deployed |
| P18 s3 | tasks 1-8 built; 9-16 not started | 101, 102, 104, 109, 116 | none exists | not deployed |
| P02 | tasks 1, 2, 3, 4, 6, 15 built; 5, 7-14 not started | 118, 119, 120, 121, 123 | none exists | not deployed |
| P07 | not started | | | |
| P13B | not started | | | |
| P13A | not started | | | |
| P13C | not started | | | |
| P15 | not started | | | |
| P16 | not started | | | |
| P17 | not started | | | |
| P03 | not started | | | |
| P04 | not started | | | |
| P14 | not started | | | |
| P05 | not started | | | |
| P08 | not started | | | |
| P09 | not started | | | |
| P10 | not started | | | |
| P11 | not started | | | |
| P18 full | not started | | | |
| P12 | not started | | | |
