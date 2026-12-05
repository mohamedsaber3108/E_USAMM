# EXECUTION CHECKLIST (single source of truth)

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
