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
- Rotate every credential ever shared in chats or documents (before public launch).
- Merge and deploy permission: workspace rules (OD-10) say agents never merge or deploy. The owner must confirm that the new EXECUTE NOW order overrides them.

## Phases
Columns per task: Status | Branch | PR | Commit | Tests | Staging | Prod | Rollback | Date | Notes

| Phase | Task | Status | Branch | PR | Staging | Prod |
|---|---|---|---|---|---|---|
| Pack | Add pack, scope, checklist | doing | eusam/docs-kiro-pack | - | n/a | n/a |
| P00 | Audit code-only, fix P0/P1 | todo | | | | |
| P06 | Admin foundation | todo | | | | |
| P01 | Learning journey | todo | | | | |
| P18 s3 | AI Control partition | todo | | | | |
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
