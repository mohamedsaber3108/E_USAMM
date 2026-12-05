# Owner checklist (kickoff, docs only)

Status of the Kiro pack in `docs/kiro-pack/`. Nothing here changes app code.

## Done in this PR
- [x] Pack copied to `docs/kiro-pack/` (35 files, no secrets found by pattern scan).
- [x] `docs/audit/scope.yml` created.
- [x] This checklist created.

## Phases (each = own branch `eusam/feat-pXX-name`, own PR, own P12 gate)
- [ ] P00 Audit baseline (code-only first), fix P0/P1
- [ ] P06 Admin foundation (parallel with P01)
- [ ] P01 Learning journey
- [ ] P02 Cards and mastery
- [ ] P07 Admin education operations
- [ ] P13B Entitlement engine, then P13A seed, then P13C admin pricing
- [ ] P15 Knowledge base, then P16 Canon and quality bar
- [ ] P17 Card experience engine
- [ ] P03 Retention, companion, gamification
- [ ] P04 Simulation core, then P14 Practice, then P05 Simulation UX
- [ ] P08 Admin AI agent
- [ ] P09 Quality, monitoring, security
- [ ] P10 Programs and diplomas
- [ ] P11 UX polish (continuous)
- [ ] P18 Go-live activation and AI keys control
- [ ] P12 Final production verification

## Needed from the owner
- [ ] Test accounts (learner, instructor, admin) for staging.
- [ ] Staging URL and DB snapshot approval (AWS snapshot before any live change).
- [ ] Rotate every credential ever shared in chats or documents.
- [ ] Mastercard / Bank of Alexandria inputs (see `docs/kiro-pack/06_MASTERCARD_GATEWAY_INPUTS.md`).
- [ ] Approval to merge and deploy (OD-10). Agents never merge or deploy.
