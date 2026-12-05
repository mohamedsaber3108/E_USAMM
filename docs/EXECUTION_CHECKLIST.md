# EXECUTION CHECKLIST (single source of truth)

Updated: 2026-12-05. Nothing is marked done without evidence.

## Access found (names and places only)
| Item | Where | State |
|---|---|---|
| GitHub push | git remote origin (branch push works) | found |
| CI | `.github/workflows/ci.yml` | found; Actions may be disabled, see local CI notes |
| Deploy | `deploy/deploy.sh`, `deploy/rollback.sh`, `deploy/nginx-eusam.conf` | found |
| Prod verify | `scripts/verify_production.sh` | found |
| Server SSH | not available to this agent | BLOCKED - owner input |
| AWS snapshot | needs owner AWS profile | BLOCKED - owner input |

## BLOCKED - owner input
- Server SSH access for deploy and the snapshot ID (rollback point).
- Mastercard inputs (`docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`).
- Rotate every credential ever shared in chats or documents (before public launch). Includes the AWS key and the 2 other secrets that were in docs (F-01 redacted them in PR 92, rotation still needed).
- Merge and deploy permission: workspace rules (OD-10) say agents never merge or deploy. The owner must confirm that the new EXECUTE NOW order overrides them.
- CI: private-repo Actions minutes.
- Location of `AI_CREDENTIALS_MASTER_KEY`.
- IAM role for Bedrock.
- Approval to add `django-otp` (P06 task 10).
- Refund and export approval thresholds (P06 tasks 7).

## PR state (2026-12-05, from the conductor; PR state not re-read from GitHub by this doc)
Deploy: chat-3 writes one server block per merge group. The owner runs it. The `pg_dump` inside the block is the backup. Staging and Prod: not deployed for every PR below.

| PR | Task | Head | State |
|---|---|---|---|
| 90 | P00 audit | - | merged |
| 92 | F-01 docs redaction | - | merged |
| 97 | REMAINING P2 row | - | merged |
| 91 | F-02 default throttle | 8749096 | approved, waiting CI |
| 95 | P01 task 1 structure_version | 1bcec18 | approved, waiting CI |
| 99 | P01 tasks 2-5 | bf2330a | approved, waiting CI |
| 96 | P06 slice 1 catalogue | 7b070f0 | approved, waiting CI |
| 98 | P06 tasks 2 and 4 | ee76b89 | approved, waiting CI |
| 101 | P18 s3 slice 1 | 49ef710 | approved, waiting CI |
| 93 | F-03 per-user AI cap | 1cc8393 | approved, waiting CI |
| 100 | P06 task 5 flags | 81c6966 | approved, waiting CI |
| 102 | P18 tasks 2-3 | b39e544 | in judges |
| 103 | P01 tasks 6-7 | d2fff8e | in judges |

Doing: P01 tasks 8-9, P18 task 4, P01 task 10, P06 task 6. P06 task 8 is the capability matrix in `docs/admin/ADMIN_CAPABILITY_MATRIX.md` (this branch).

Merge order: 91, 95, 99, 103, 96, 98, 101, 102, 93, 100.

## Phases
Columns per task: Status | Branch | PR | Commit | Tests | Staging | Prod | Rollback | Date | Notes

| Phase | Task | Status | Branch | PR | Staging | Prod |
|---|---|---|---|---|---|---|
| Pack | Add pack, scope, checklist | doing | eusam/docs-kiro-pack | - | n/a | n/a |
| P00 | Audit code-only, fix P0/P1 | done (PR 90 merged; F-01 PR 92 merged; F-02 PR 91 and F-03 PR 93 waiting CI) | | 90, 92, 97, 91, 93 | not deployed | not deployed |
| P06 | Admin foundation | doing (PRs 96, 98, 100 waiting CI; task 6 doing; task 8 matrix on docs branch) | eusam/feat-p06-admin-foundation | 96, 98, 100 | not deployed | not deployed |
| P01 | Learning journey | doing (PRs 95, 99 waiting CI; 103 in judges; tasks 8-10 doing) | | 95, 99, 103 | not deployed | not deployed |
| P18 s3 | AI Control partition | doing (PR 101 waiting CI; 102 in judges; task 4 doing) | | 101, 102 | not deployed | not deployed |
| P02 | Cards and mastery | todo | | | | |
| P07 | Admin education operations | todo | | | | |
| P13B | Entitlement engine | todo | | | | |
| P13A | Pricing seed | todo | | | | |
| P13C | Admin pricing center | todo | | | | |
| P15 | Knowledge base RAG | todo | | | | |
| P16 | Canon and quality bar | todo | | | | |
| P17 | Card experience engine | todo | | | | |
| P03 | Retention, companion, gamification | todo | | | | |
| P04 | Simulation core | todo | | | | |
| P14 | Practice engine | todo | | | | |
| P05 | Simulation experience | todo | | | | |
| P08 | Admin AI agent | todo | | | | |
| P09 | Quality, monitoring, security | todo | | | | |
| P10 | Programs and diplomas | todo | | | | |
| P11 | UX polish | todo | | | | |
| P18 | Full activation | todo | | | | |
| P12 | Final production verification | todo | | | | |
