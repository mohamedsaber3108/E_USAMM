# Remote branch cleanup list

Nothing is deleted by this file. It is a list for the owner to approve.

Counts (from `git branch -r --merged origin/main`, skipping `origin/main` and `origin/HEAD`):

- Merged into main: 521
- Not merged into main: 38

Dates are the last commit date (`%cs`). Branch names are shown without the `origin/` prefix.

## Rules used

- "Merged" means every commit of the branch is already in `origin/main`.
- KEEP means do not delete: open work, an open PR head, any `claude/*` branch, or a shared base ref (`develop`, `release/*`, `closeout/*`, `mvp-ready-v1`, `production-ready`).
- OK to delete (after owner approval) means merged and not an open PR head.
- Open PR heads are not verified live here (no network). The list given by the Lead was applied. Check each PR page before you delete.

## Owner steps

1. Delete nothing until you approve.
2. Open the GitHub web page of the repo, then the Branches tab.
3. Delete one branch at a time, only rows marked "OK to delete".
4. Skip every row marked KEEP.
5. To restore a deleted branch: open the PR page of that branch, then press "Restore branch". If the branch had no PR, make a new branch from the last commit sha of the branch (the sha is in the repo's Activity view).

## Table 2: branches NOT merged (KEEP, open work)

| Branch | Last commit | Merged? | Action |
|---|---|---|---|
| archive/reflog-pc-2026-11-24 | 2026-11-24 | no | KEEP |
| archive/untracked-docs-2026-11-24 | 2026-11-24 | no | KEEP |
| claude/incoming-from-career-practice-hub | 2026-12-21 | no | KEEP |
| eusam/chore-c5a-dep | 2026-12-17 | no | KEEP |
| eusam/chore-deploy-release-1-script | 2026-12-06 | no | KEEP |
| eusam/chore-deploy-release-2-script | 2026-12-06 | no | KEEP |
| eusam/chore-deploy-release-3-script | 2026-12-06 | no | KEEP |
| eusam/chore-deploy-release-4-script | 2026-12-06 | no | KEEP |
| eusam/chore-deploy-release-5-script | 2026-12-06 | no | KEEP |
| eusam/chore-deploy-release-6-script | 2026-12-07 | no | KEEP |
| eusam/chore-deploy-release-7-script | 2026-12-07 | no | KEEP |
| eusam/chore-deploy-release-8-script | 2026-12-07 | no | KEEP |
| eusam/chore-flags-on-v1 | 2026-12-06 | no | KEEP |
| eusam/docs-launch-state-flags | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-c-ink-story | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-c5a-inbox-fetch | 2026-12-17 | no | KEEP |
| eusam/feat-c5b-inbox-draft | 2026-12-17 | no | KEEP |
| eusam/feat-c6-inbox-page | 2026-12-17 | no | KEEP |
| eusam/feat-c6-inbox-page-pr | 2026-12-17 | no | KEEP |
| eusam/feat-c8-pause-digest | 2026-12-17 | no | KEEP |
| eusam/feat-d-partner-rewards | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-e-p26-copilot-tools | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-f-p25-sim-kinds | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-g-arabic-admin | 2026-12-21 | no | KEEP (open PR head) |
| eusam/feat-p14-next | 2026-12-07 | no | KEEP |
| eusam/feat-p15-t6-ingestion | 2026-12-07 | no | KEEP |
| eusam/feat-p24-free-form-pricing | 2026-12-21 | no | KEEP (open PR head) |
| eusam/fix-partner-attr-dup | 2026-12-21 | no | KEEP |
| eusam/fix-partner-attr-dup-v2 | 2026-12-21 | no | KEEP |
| eusam/fix-partner-dup-only | 2026-12-21 | no | KEEP (open PR head) |
| eusam/test-practice-legal-coach | 2026-11-27 | no | KEEP |
| feat/masar-no-auto-enrol | 2026-11-23 | no | KEEP |
| fix/phase-0-critical-fixes | 2026-08-09 | no | KEEP |
| local/docs/legal-privacy-master-audit | 2026-10-20 | no | KEEP |
| local/server-agentai/fix-phase-0-critical-fixes | 2026-08-10 | no | KEEP |
| local/server-agentai/stash-mvp-ready-v1 | 2026-06-26 | no | KEEP |
| production-ready | 2026-07-14 | no | KEEP |
| setup/local-development | 2026-06-26 | no | KEEP |

## Table 1: branches merged into main

| Branch | Last commit | Merged? | Action |
|---|---|---|---|
| claude/ci-parallel-backend-tests | 2026-12-20 | yes | KEEP (claude/*) |
| claude/deploy-playbook | 2026-12-20 | yes | KEEP (claude/*) |
| claude/docs-branch-triage | 2026-12-19 | yes | KEEP (claude/*) |
| claude/p28-strategy-studio | 2026-12-21 | yes | KEEP (claude/*) |
| claude/people-import-template | 2026-12-21 | yes | KEEP (claude/*) |
| claude/playbook-history-1220 | 2026-12-21 | yes | KEEP (claude/*) |
| claude/rg2-on-main | 2026-12-20 | yes | KEEP (claude/*) |
| claude/rg3-batch | 2026-12-20 | yes | KEEP (claude/*) |
| claude/rg4-batch | 2026-12-21 | yes | KEEP (claude/*) |
| closeout/2026-12-05 | 2026-12-05 | yes | KEEP (safety ref) |
| closeout/2026-12-05-live | 2026-12-05 | yes | KEEP (safety ref) |
| closeout/2026-12-05-pass2 | 2026-12-05 | yes | KEEP (safety ref) |
| develop | 2026-02-26 | yes | KEEP (base ref) |
| docs/legal-privacy-master-audit | 2026-10-19 | yes | OK to delete |
| docs/technical-report | 2026-12-05 | yes | OK to delete |
| docs/technical-report-v2 | 2026-12-05 | yes | OK to delete |
| eusam/audit-p00 | 2026-12-05 | yes | OK to delete |
| eusam/chore-ci-concurrency | 2026-12-07 | yes | OK to delete |
| eusam/chore-nginx-admin-hotfix | 2026-12-07 | yes | OK to delete |
| eusam/chore-reg3-w3-registry | 2026-12-16 | yes | OK to delete |
| eusam/chore-release-11-email-cutover | 2026-12-08 | yes | OK to delete |
| eusam/chore-release-12-integration | 2026-12-09 | yes | OK to delete |
| eusam/chore-rq088-licence-sbom | 2026-12-09 | yes | OK to delete |
| eusam/chore-secret-key-fallbacks | 2026-12-10 | yes | OK to delete |
| eusam/docs-adr-p18-vault-format | 2026-12-05 | yes | OK to delete |
| eusam/docs-all-slices-plan | 2026-12-07 | yes | OK to delete |
| eusam/docs-checklist-board | 2026-12-05 | yes | OK to delete |
| eusam/docs-checklist-status-2026-12-05 | 2026-12-05 | yes | OK to delete |
| eusam/docs-features-launch-state | 2026-12-07 | yes | OK to delete |
| eusam/docs-kiro-pack | 2026-12-05 | yes | OK to delete |
| eusam/docs-learning-research-t16a | 2026-11-28 | yes | OK to delete |
| eusam/docs-next-phases-audit | 2026-12-08 | yes | OK to delete |
| eusam/docs-owner-actions | 2026-12-08 | yes | OK to delete |
| eusam/docs-owner-actions-r13 | 2026-12-09 | yes | OK to delete |
| eusam/docs-owner-actions-r14 | 2026-12-10 | yes | OK to delete |
| eusam/docs-p02-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p03-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p04-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p05-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p06-matrix-checklist | 2026-12-05 | yes | OK to delete |
| eusam/docs-p07-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p08-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p09-p11-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p09-runbooks | 2026-12-05 | yes | OK to delete |
| eusam/docs-p10-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p11-design-tokens | 2026-12-05 | yes | OK to delete |
| eusam/docs-p12-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p12-t2-t12-runbooks | 2026-12-06 | yes | OK to delete |
| eusam/docs-p13a-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p13b-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p13c-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p14-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p15-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p16-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p17-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-p18f-plan | 2026-12-05 | yes | OK to delete |
| eusam/docs-pricing-t19 | 2026-11-28 | yes | OK to delete |
| eusam/docs-progress-2026-12-06 | 2026-12-06 | yes | OK to delete |
| eusam/docs-progress-20261215 | 2026-12-16 | yes | OK to delete |
| eusam/docs-progress-20261219 | 2026-12-20 | yes | OK to delete |
| eusam/docs-progress-md | 2026-12-05 | yes | OK to delete |
| eusam/docs-progress-round4 | 2026-12-06 | yes | OK to delete |
| eusam/docs-queue-status-refresh | 2026-12-08 | yes | OK to delete |
| eusam/docs-readiness | 2026-11-27 | yes | OK to delete |
| eusam/docs-redact-hostname | 2026-12-05 | yes | OK to delete |
| eusam/docs-redact-key-id | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-batch5 | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-batch6 | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-batch7 | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-batch8 | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-p1-answer-leak | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-p18-lows | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-p2 | 2026-12-05 | yes | OK to delete |
| eusam/docs-remaining-p2-batch2 | 2026-12-05 | yes | OK to delete |
| eusam/docs-rq089-audit | 2026-12-10 | yes | OK to delete |
| eusam/docs-rq092-ops | 2026-12-11 | yes | OK to delete |
| eusam/docs-staging-guard | 2026-12-08 | yes | OK to delete |
| eusam/feat-admin-ai-previews | 2026-11-29 | yes | OK to delete |
| eusam/feat-admin-ai-readonly | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-approvals-xp-pages | 2026-12-07 | yes | OK to delete |
| eusam/feat-admin-backup-page | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-backup-status | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-feature-flags | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-feature-flags-page | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-integrations | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-integrations-page | 2026-11-27 | yes | OK to delete |
| eusam/feat-admin-palette | 2026-11-30 | yes | OK to delete |
| eusam/feat-admin-programs-scenarios | 2026-12-07 | yes | OK to delete |
| eusam/feat-admin-shell | 2026-11-28 | yes | OK to delete |
| eusam/feat-admin-user-packages | 2026-12-07 | yes | OK to delete |
| eusam/feat-admin-users-part1 | 2026-12-02 | yes | OK to delete |
| eusam/feat-admin-users-part2 | 2026-12-05 | yes | OK to delete |
| eusam/feat-age-gate-18plus | 2026-12-06 | yes | OK to delete |
| eusam/feat-ai-cost-cap | 2026-11-27 | yes | OK to delete |
| eusam/feat-ai-cost-limits | 2026-12-10 | yes | OK to delete |
| eusam/feat-ai-cost-reports | 2026-12-10 | yes | OK to delete |
| eusam/feat-ai-cost-ui | 2026-12-10 | yes | OK to delete |
| eusam/feat-ai-health | 2026-11-27 | yes | OK to delete |
| eusam/feat-ai-pii-masking | 2026-11-27 | yes | OK to delete |
| eusam/feat-ar7-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar7a-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar7b-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar8-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar8b-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar9-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar9b-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar9c-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-ar9d-admin-arabic | 2026-12-16 | yes | OK to delete |
| eusam/feat-audit-feature-wiring | 2026-12-07 | yes | OK to delete |
| eusam/feat-audit-viewer | 2026-11-30 | yes | OK to delete |
| eusam/feat-b1b-builder-sessions | 2026-12-15 | yes | OK to delete |
| eusam/feat-b1c-builder-pricing | 2026-12-15 | yes | OK to delete |
| eusam/feat-b2-builder-wizard | 2026-12-17 | yes | OK to delete |
| eusam/feat-c7-approval-center | 2026-12-17 | yes | OK to delete |
| eusam/feat-c9-feedback-outbox | 2026-12-15 | yes | OK to delete |
| eusam/feat-career-course-api | 2026-11-27 | yes | OK to delete |
| eusam/feat-career-goals-seed | 2026-12-07 | yes | OK to delete |
| eusam/feat-coach-server-history | 2026-11-27 | yes | OK to delete |
| eusam/feat-continue-learning | 2026-12-02 | yes | OK to delete |
| eusam/feat-copilot-readonly-tools | 2026-12-09 | yes | OK to delete |
| eusam/feat-course-cards | 2026-11-28 | yes | OK to delete |
| eusam/feat-d2-build | 2026-12-16 | yes | OK to delete |
| eusam/feat-dashboard-continue-learning | 2026-12-07 | yes | OK to delete |
| eusam/feat-deploy-script | 2026-11-27 | yes | OK to delete |
| eusam/feat-e3-offline-bundle | 2026-12-16 | yes | OK to delete |
| eusam/feat-e4-room-points | 2026-12-16 | yes | OK to delete |
| eusam/feat-e5-pdf-handout | 2026-12-16 | yes | OK to delete |
| eusam/feat-e6-decks | 2026-12-17 | yes | OK to delete |
| eusam/feat-email-recovery-tools | 2026-12-08 | yes | OK to delete |
| eusam/feat-free-form-prices | 2026-12-08 | yes | OK to delete |
| eusam/feat-g1a-card-blocks | 2026-12-15 | yes | OK to delete |
| eusam/feat-g1j-card-blocks | 2026-12-15 | yes | OK to delete |
| eusam/feat-g1k-card-blocks | 2026-12-16 | yes | OK to delete |
| eusam/feat-g2-card-ai-judge | 2026-12-16 | yes | OK to delete |
| eusam/feat-g4-domain-packs | 2026-12-16 | yes | OK to delete |
| eusam/feat-guided-mode | 2026-12-02 | yes | OK to delete |
| eusam/feat-h1-content-checks | 2026-12-16 | yes | OK to delete |
| eusam/feat-h5-simulations | 2026-12-17 | yes | OK to delete |
| eusam/feat-h5b-instructor-hardening | 2026-12-17 | yes | OK to delete |
| eusam/feat-i1-agent-plans | 2026-12-16 | yes | OK to delete |
| eusam/feat-j02-fsrs | 2026-12-16 | yes | OK to delete |
| eusam/feat-j04b-hints-ui | 2026-12-15 | yes | OK to delete |
| eusam/feat-j05-doer-kpi | 2026-12-16 | yes | OK to delete |
| eusam/feat-j07b-sim-a11y | 2026-12-15 | yes | OK to delete |
| eusam/feat-j08b-h5p-player | 2026-12-16 | yes | OK to delete |
| eusam/feat-j13a-lia-import | 2026-12-15 | yes | OK to delete |
| eusam/feat-j15-experiments | 2026-12-16 | yes | OK to delete |
| eusam/feat-landing-intro | 2026-11-30 | yes | OK to delete |
| eusam/feat-leaderboard-optout-ui | 2026-12-07 | yes | OK to delete |
| eusam/feat-learner-ops-nav | 2026-12-08 | yes | OK to delete |
| eusam/feat-learning-mode-admin | 2026-12-02 | yes | OK to delete |
| eusam/feat-live-presence | 2026-12-08 | yes | OK to delete |
| eusam/feat-logical-css-2 | 2026-11-29 | yes | OK to delete |
| eusam/feat-mailbox-adapters | 2026-12-08 | yes | OK to delete |
| eusam/feat-mailbox-model-secrets | 2026-12-08 | yes | OK to delete |
| eusam/feat-mode-change-notice | 2026-12-05 | yes | OK to delete |
| eusam/feat-monthly-report | 2026-11-27 | yes | OK to delete |
| eusam/feat-motion-part2 | 2026-12-05 | yes | OK to delete |
| eusam/feat-motion-tokens | 2026-11-30 | yes | OK to delete |
| eusam/feat-origin-check | 2026-11-27 | yes | OK to delete |
| eusam/feat-p01-journey-models | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-journey-service | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-journeyize | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-learn-player | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-learning-journey | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-progress-models | 2026-12-05 | yes | OK to delete |
| eusam/feat-p01-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p01-t12-pilot-journey | 2026-12-07 | yes | OK to delete |
| eusam/feat-p02-card-objectives | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-card-public | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-card-renderers | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-concept-mastery | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-grade-attempt | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-module-mastery-check | 2026-12-07 | yes | OK to delete |
| eusam/feat-p02-quality-rules | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p02-t9-dnd-renderers | 2026-12-05 | yes | OK to delete |
| eusam/feat-p02-variants-grader | 2026-12-05 | yes | OK to delete |
| eusam/feat-p03-discussions | 2026-12-07 | yes | OK to delete |
| eusam/feat-p03-s2-batch2 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p03-skill-tree | 2026-12-07 | yes | OK to delete |
| eusam/feat-p03-t1-learning-events | 2026-12-06 | yes | OK to delete |
| eusam/feat-p03-t2-emit-events | 2026-12-06 | yes | OK to delete |
| eusam/feat-p03-t3-xp-rules | 2026-12-06 | yes | OK to delete |
| eusam/feat-p03-t9-leaderboard-nearby | 2026-12-07 | yes | OK to delete |
| eusam/feat-p03-weekly-leagues | 2026-12-07 | yes | OK to delete |
| eusam/feat-p04-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p04-t10-legacy-adapter | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-t5-runtime-api | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-t7-competency | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-t8-certification | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-t9-balance-job | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-task2 | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-task3 | 2026-12-05 | yes | OK to delete |
| eusam/feat-p04-task4 | 2026-12-05 | yes | OK to delete |
| eusam/feat-p05-next | 2026-12-07 | yes | OK to delete |
| eusam/feat-p05-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p05-t1 | 2026-12-06 | yes | OK to delete |
| eusam/feat-p05-t2-presentation | 2026-12-06 | yes | OK to delete |
| eusam/feat-p05-t3-t4-briefing | 2026-12-07 | yes | OK to delete |
| eusam/feat-p05-t5-t6-operate | 2026-12-07 | yes | OK to delete |
| eusam/feat-p05-t7-t12-advisor-debrief | 2026-12-07 | yes | OK to delete |
| eusam/feat-p06-access-models | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-admin-foundation | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-admin-shell | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-approval-thresholds | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-approvals | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-feature-flags | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-otp-mfa | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-permission-class-audit-cols | 2026-12-05 | yes | OK to delete |
| eusam/feat-p06-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p07-bundle-adapter | 2026-12-05 | yes | OK to delete |
| eusam/feat-p07-first-task | 2026-12-05 | yes | OK to delete |
| eusam/feat-p07-promo-adapter | 2026-12-05 | yes | OK to delete |
| eusam/feat-p07-promo-preview | 2026-12-05 | yes | OK to delete |
| eusam/feat-p07-receipts | 2026-12-05 | yes | OK to delete |
| eusam/feat-p07-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p07-t10-order-bundle-v2 | 2026-12-06 | yes | OK to delete |
| eusam/feat-p07-t11-order-expiry | 2026-12-07 | yes | OK to delete |
| eusam/feat-p07-t14-payment-result-pages | 2026-12-07 | yes | OK to delete |
| eusam/feat-p07-task-next | 2026-12-05 | yes | OK to delete |
| eusam/feat-p08-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p08-t1-usage-writer | 2026-12-06 | yes | OK to delete |
| eusam/feat-p08-t2-tool-registry | 2026-12-06 | yes | OK to delete |
| eusam/feat-p08-t3-t6-agent-gate-budget | 2026-12-07 | yes | OK to delete |
| eusam/feat-p08-t5-agent-plans | 2026-12-06 | yes | OK to delete |
| eusam/feat-p08-t9-cert-template-drafts | 2026-12-06 | yes | OK to delete |
| eusam/feat-p09-backup-drill | 2026-12-06 | yes | OK to delete |
| eusam/feat-p09-model-gaps | 2026-12-05 | yes | OK to delete |
| eusam/feat-p09-request-id | 2026-12-05 | yes | OK to delete |
| eusam/feat-p09-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p09-task-next | 2026-12-05 | yes | OK to delete |
| eusam/feat-p10-programs-models | 2026-12-06 | yes | OK to delete |
| eusam/feat-p10-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p10-t2-t3-programs-api | 2026-12-06 | yes | OK to delete |
| eusam/feat-p10-t4-program-certificate | 2026-12-07 | yes | OK to delete |
| eusam/feat-p10-t6-programs-pages | 2026-12-06 | yes | OK to delete |
| eusam/feat-p11-ux-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p12-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p12-t1-deploy-sha | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t11-synthetic-timer | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t4-release-notes | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t5-t6-synthetic | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t7-synthetic-job | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t8-release-watch | 2026-12-06 | yes | OK to delete |
| eusam/feat-p12-t9-rq-worker-unit | 2026-12-06 | yes | OK to delete |
| eusam/feat-p13b-billing-skeleton | 2026-12-05 | yes | OK to delete |
| eusam/feat-p13b-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p13b-t2-registry-seed | 2026-12-05 | yes | OK to delete |
| eusam/feat-p13b-t3-resolver | 2026-12-05 | yes | OK to delete |
| eusam/feat-p13b-t4-usage-counter | 2026-12-06 | yes | OK to delete |
| eusam/feat-p13b-t5-enforce | 2026-12-07 | yes | OK to delete |
| eusam/feat-p13c-packages-editor-ui | 2026-12-07 | yes | OK to delete |
| eusam/feat-p13c-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p13c-t1-t2-package-catalog | 2026-12-06 | yes | OK to delete |
| eusam/feat-p13c-t5-t8-pricing-admin-read | 2026-12-06 | yes | OK to delete |
| eusam/feat-p13c-t6-t7-t10-pricing-publish | 2026-12-07 | yes | OK to delete |
| eusam/feat-p13c-t9-pricing-draft-write | 2026-12-06 | yes | OK to delete |
| eusam/feat-p14-runner | 2026-12-15 | yes | OK to delete |
| eusam/feat-p14-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p14-t1-item-template | 2026-12-06 | yes | OK to delete |
| eusam/feat-p14-t13-ratings | 2026-12-07 | yes | OK to delete |
| eusam/feat-p14-t2-item-instance | 2026-12-06 | yes | OK to delete |
| eusam/feat-p14-t3-generator | 2026-12-06 | yes | OK to delete |
| eusam/feat-p14-t4-graders | 2026-12-06 | yes | OK to delete |
| eusam/feat-p14-t5-t6-practice-v2-api | 2026-12-07 | yes | OK to delete |
| eusam/feat-p14-t7-t11-validator-pilot | 2026-12-07 | yes | OK to delete |
| eusam/feat-p14-t9-drill-tab | 2026-12-07 | yes | OK to delete |
| eusam/feat-p15-blueprint | 2026-12-05 | yes | OK to delete |
| eusam/feat-p15-grounded-generation | 2026-12-05 | yes | OK to delete |
| eusam/feat-p15-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p15-t11-update-alerts | 2026-12-06 | yes | OK to delete |
| eusam/feat-p15-t2-rights | 2026-12-07 | yes | OK to delete |
| eusam/feat-p15-task-next | 2026-12-05 | yes | OK to delete |
| eusam/feat-p15-task2 | 2026-12-05 | yes | OK to delete |
| eusam/feat-p16-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p16-t4-gate-registry | 2026-12-06 | yes | OK to delete |
| eusam/feat-p17-guided-explore | 2026-12-07 | yes | OK to delete |
| eusam/feat-p17-next | 2026-12-07 | yes | OK to delete |
| eusam/feat-p17-pilot-scenes | 2026-12-07 | yes | OK to delete |
| eusam/feat-p17-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p17-t1-scene-validator | 2026-12-07 | yes | OK to delete |
| eusam/feat-p17-t5-t7-t9 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p18-ai-control | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-credential-resolver | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-credentials-api | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-model-discovery | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-multi-provider-vault | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-probe-perms | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-s2-batch1 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p18-s2-batch2 | 2026-12-07 | yes | OK to delete |
| eusam/feat-p18-secret-box | 2026-12-05 | yes | OK to delete |
| eusam/feat-p18-t11-t13-ai-routing-kill | 2026-12-07 | yes | OK to delete |
| eusam/feat-p18-t12-budgets | 2026-12-07 | yes | OK to delete |
| eusam/feat-p18-t15-ai-control-page | 2026-12-06 | yes | OK to delete |
| eusam/feat-p18-vault-models | 2026-12-05 | yes | OK to delete |
| eusam/feat-p19-cohorts | 2026-12-08 | yes | OK to delete |
| eusam/feat-p19-roster | 2026-12-09 | yes | OK to delete |
| eusam/feat-p20-unsubscribe-outbox | 2026-12-08 | yes | OK to delete |
| eusam/feat-p23-richness-gate | 2026-12-08 | yes | OK to delete |
| eusam/feat-p25-kinds-batch1 | 2026-12-08 | yes | OK to delete |
| eusam/feat-p25-kinds-batch2 | 2026-12-08 | yes | OK to delete |
| eusam/feat-p25-kinds-batch3 | 2026-12-09 | yes | OK to delete |
| eusam/feat-people-import-commit | 2026-12-08 | yes | OK to delete |
| eusam/feat-people-import-parser | 2026-12-08 | yes | OK to delete |
| eusam/feat-practice-standard | 2026-12-05 | yes | OK to delete |
| eusam/feat-practice-standard-page | 2026-12-05 | yes | OK to delete |
| eusam/feat-privacy-retention-400d | 2026-12-07 | yes | OK to delete |
| eusam/feat-promo-field-switch | 2026-12-09 | yes | OK to delete |
| eusam/feat-reduced-motion-loops | 2026-11-30 | yes | OK to delete |
| eusam/feat-route-focus | 2026-12-02 | yes | OK to delete |
| eusam/feat-rq001-admin-presence | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq003-slice1-set2 | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq004-slice1-set3 | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq007-people-import | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq008-users-bulk | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq009-promo-codes | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq013-admin-mailboxes | 2026-12-11 | yes | OK to delete |
| eusam/feat-rq017-sessions-qr | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq019-cohort-signup | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq023-mail-automation | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq027-card-patterns | 2026-12-11 | yes | OK to delete |
| eusam/feat-rq029-blocks-batch2 | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq029-blocks-second7 | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq032-sim-db-store | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq040-decks-app | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq042-presenter-view | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq043-ai-deck-builder | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq044-atrisk-automations | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq045-assessment-items | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq047-simplay-v3-dashboard | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq048-sim-stakeholders | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq049-sim-publish-gate | 2026-12-11 | yes | OK to delete |
| eusam/feat-rq050-materials-templates | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq051-cohort-automations | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq054-learner-path-teach | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq055-program-version | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq058-learner-state | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq059-cohort-dashboard | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq060-assignments | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq061-assessment-gate | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq063-live-blocks | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq064-asgi | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq065-live-sessions | 2026-12-13 | yes | OK to delete |
| eusam/feat-rq068-program-context | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq069-tutor-hints | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq070-masar-staff-assistant | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq071-masar-settings | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq078-sim-inventory | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq081-sponsor-seatpool | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq082-cert-rules | 2026-12-15 | yes | OK to delete |
| eusam/feat-rq082-cert-ui | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq090-csp-metrics | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq092-health-synthetic | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq092-ops-drills | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq093-vault-tools | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq094-totp-encrypt | 2026-12-11 | yes | OK to delete |
| eusam/feat-rq095-ai-credentials | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq098-launch-state | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq102-entitlements-wire-a | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq103-entitlements-wire-b | 2026-12-08 | yes | OK to delete |
| eusam/feat-rq104-entitlement-enforce | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq104b-access-gate-rest | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq107-payments-leftovers | 2026-12-09 | yes | OK to delete |
| eusam/feat-rq110-permission-catalogue | 2026-12-10 | yes | OK to delete |
| eusam/feat-rq111-admin-security | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq129-sim-p05 | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq135-practice | 2026-12-15 | yes | OK to delete |
| eusam/feat-rq139-knowledge | 2026-12-15 | yes | OK to delete |
| eusam/feat-rq143-landing | 2026-12-11 | yes | OK to delete |
| eusam/feat-rq145-146-card-blocks | 2026-12-12 | yes | OK to delete |
| eusam/feat-rq148-admin-roles | 2026-12-15 | yes | OK to delete |
| eusam/feat-segments | 2026-12-09 | yes | OK to delete |
| eusam/feat-self-hosted-fonts | 2026-11-29 | yes | OK to delete |
| eusam/feat-seo-course-pages | 2026-11-27 | yes | OK to delete |
| eusam/feat-session-buttons | 2026-11-30 | yes | OK to delete |
| eusam/feat-staff-stepup-mfa | 2026-12-08 | yes | OK to delete |
| eusam/feat-unsubscribe-owner-text | 2026-12-09 | yes | OK to delete |
| eusam/feat-usam-png-logo | 2026-11-30 | yes | OK to delete |
| eusam/feat-wg1-grading-queue | 2026-12-17 | yes | OK to delete |
| eusam/feat-wg2-segments | 2026-12-16 | yes | OK to delete |
| eusam/feat-wg3-automations | 2026-12-16 | yes | OK to delete |
| eusam/feat-wg4-people-import | 2026-12-16 | yes | OK to delete |
| eusam/feat-wg5-campaigns | 2026-12-16 | yes | OK to delete |
| eusam/feat-wg6-funnels | 2026-12-16 | yes | OK to delete |
| eusam/feat-wg7-cohort-tabs | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt01-sitemap | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt02a-seo-shell | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt02b-nginx-bot-routing | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt04-color-tokens | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt05a-type-scale | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt05b-font-preload | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt06-motion-tokens | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt07-color-guard | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt08-share-assets | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt10-page-titles | 2026-12-17 | yes | OK to delete |
| eusam/feat-wt14-live-regions | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt15-error-boundary | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt16-query-retry | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt17-button-cursor | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt18a-lazy-widgets | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt22-save-data | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt27a-arabic-search | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt28-empty-state | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt40-motion-switch | 2026-12-16 | yes | OK to delete |
| eusam/feat-wt51-auth-flow | 2026-12-17 | yes | OK to delete |
| eusam/fix-admin-courses-page | 2026-12-02 | yes | OK to delete |
| eusam/fix-admin-escalation | 2026-11-27 | yes | OK to delete |
| eusam/fix-admin-page-crashes | 2026-12-07 | yes | OK to delete |
| eusam/fix-admin-permission-gaps | 2026-11-27 | yes | OK to delete |
| eusam/fix-admin-spa-access | 2026-12-07 | yes | OK to delete |
| eusam/fix-admin-system-health-page | 2026-12-06 | yes | OK to delete |
| eusam/fix-admin-users-lows | 2026-12-05 | yes | OK to delete |
| eusam/fix-ai-per-user-budget | 2026-12-05 | yes | OK to delete |
| eusam/fix-ai-workspace-prompt-keys | 2026-12-05 | yes | OK to delete |
| eusam/fix-archived-badge-tests | 2026-12-02 | yes | OK to delete |
| eusam/fix-auth-rate-limits | 2026-11-27 | yes | OK to delete |
| eusam/fix-authprovider-verify-mfa | 2026-12-05 | yes | OK to delete |
| eusam/fix-automation-batch-starvation | 2026-12-09 | yes | OK to delete |
| eusam/fix-bad-input-500s | 2026-11-27 | yes | OK to delete |
| eusam/fix-bundle-enrol-payment | 2026-11-27 | yes | OK to delete |
| eusam/fix-button-aschild | 2026-11-27 | yes | OK to delete |
| eusam/fix-card-hardening-lows | 2026-12-05 | yes | OK to delete |
| eusam/fix-certificate-verify-field | 2026-12-07 | yes | OK to delete |
| eusam/fix-contrast-careerpath-coach | 2026-12-16 | yes | OK to delete |
| eusam/fix-cookie-refresh | 2026-12-02 | yes | OK to delete |
| eusam/fix-cron-settings | 2026-12-16 | yes | OK to delete |
| eusam/fix-cutover-step4-list | 2026-12-08 | yes | OK to delete |
| eusam/fix-dashboard-csv-guard | 2026-12-10 | yes | OK to delete |
| eusam/fix-default-throttle | 2026-12-05 | yes | OK to delete |
| eusam/fix-deploy-uv-run | 2026-11-28 | yes | OK to delete |
| eusam/fix-deploy-uv-run-ready | 2026-11-30 | yes | OK to delete |
| eusam/fix-django-request-logging | 2026-12-06 | yes | OK to delete |
| eusam/fix-email-send-kwarg | 2026-12-08 | yes | OK to delete |
| eusam/fix-featureflag-race | 2026-11-29 | yes | OK to delete |
| eusam/fix-flaky-refresh-ratelimit-test | 2026-12-05 | yes | OK to delete |
| eusam/fix-frontend-tsc-types | 2026-12-05 | yes | OK to delete |
| eusam/fix-health-commit-verify-paths | 2026-12-05 | yes | OK to delete |
| eusam/fix-health-errors | 2026-12-05 | yes | OK to delete |
| eusam/fix-hide-django-admin | 2026-12-07 | yes | OK to delete |
| eusam/fix-journeyize-structural-save | 2026-12-07 | yes | OK to delete |
| eusam/fix-kb-sources-permission | 2026-12-05 | yes | OK to delete |
| eusam/fix-legacy-answer-leak | 2026-12-05 | yes | OK to delete |
| eusam/fix-live-careers-sim-mypath | 2026-12-07 | yes | OK to delete |
| eusam/fix-logical-css | 2026-11-27 | yes | OK to delete |
| eusam/fix-main-mailbox-stepup | 2026-12-08 | yes | OK to delete |
| eusam/fix-masar-no-auto-enrol | 2026-11-27 | yes | OK to delete |
| eusam/fix-materials-release-rules | 2026-12-09 | yes | OK to delete |
| eusam/fix-nav-back | 2026-11-28 | yes | OK to delete |
| eusam/fix-nginx-hotfix-probe | 2026-12-07 | yes | OK to delete |
| eusam/fix-p16-publish-routes-gate | 2026-12-05 | yes | OK to delete |
| eusam/fix-p16-review-gate | 2026-12-05 | yes | OK to delete |
| eusam/fix-p16-t3-store-gate-result | 2026-12-06 | yes | OK to delete |
| eusam/fix-palette-key-layout | 2026-11-30 | yes | OK to delete |
| eusam/fix-palette-shift-ime | 2026-11-30 | yes | OK to delete |
| eusam/fix-personal-bundle-privacy | 2026-11-27 | yes | OK to delete |
| eusam/fix-pilot-flags-env | 2026-12-07 | yes | OK to delete |
| eusam/fix-promo-redemption | 2026-11-27 | yes | OK to delete |
| eusam/fix-public-endpoints | 2026-11-27 | yes | OK to delete |
| eusam/fix-qc-sim-practice-drafts | 2026-12-07 | yes | OK to delete |
| eusam/fix-r11-core-leaderboard-test | 2026-12-06 | yes | OK to delete |
| eusam/fix-r11-hint-server-level | 2026-12-06 | yes | OK to delete |
| eusam/fix-r11-leaderboard-privacy | 2026-12-06 | yes | OK to delete |
| eusam/fix-r11-practice-server-grading | 2026-12-05 | yes | OK to delete |
| eusam/fix-ratelimit-redis-down | 2026-12-05 | yes | OK to delete |
| eusam/fix-reduced-motion | 2026-11-27 | yes | OK to delete |
| eusam/fix-refresh-blacklist | 2026-12-05 | yes | OK to delete |
| eusam/fix-release1-postgres-ci | 2026-12-05 | yes | OK to delete |
| eusam/fix-release1-tests | 2026-12-05 | yes | OK to delete |
| eusam/fix-route-matrix-session-checkin | 2026-12-09 | yes | OK to delete |
| eusam/fix-rq104c-bundle-access | 2026-12-12 | yes | OK to delete |
| eusam/fix-rtl-guard-mcqcard | 2026-12-05 | yes | OK to delete |
| eusam/fix-sandbox-staff-only | 2026-11-26 | yes | OK to delete |
| eusam/fix-sec10-staff-sessions | 2026-11-30 | yes | OK to delete |
| eusam/fix-sec11-lows | 2026-12-05 | yes | OK to delete |
| eusam/fix-sec11-part2 | 2026-12-05 | yes | OK to delete |
| eusam/fix-sec11-part3 | 2026-11-30 | yes | OK to delete |
| eusam/fix-sec11-public-writes | 2026-11-30 | yes | OK to delete |
| eusam/fix-sec15-ai-tools | 2026-12-02 | yes | OK to delete |
| eusam/fix-seed-arabic-length | 2026-12-07 | yes | OK to delete |
| eusam/fix-seo-account-pages | 2026-12-16 | yes | OK to delete |
| eusam/fix-sim-404-text | 2026-12-07 | yes | OK to delete |
| eusam/fix-sim-available-actions-leak | 2026-12-06 | yes | OK to delete |
| eusam/fix-sim-kpi-clamp | 2026-12-05 | yes | OK to delete |
| eusam/fix-tutor-hint-lows | 2026-12-10 | yes | OK to delete |
| eusam/fix-verify-production-admin-302 | 2026-12-06 | yes | OK to delete |
| eusam/fix-webhook-signature-first | 2026-11-27 | yes | OK to delete |
| eusam/fix-worker-health | 2026-12-02 | yes | OK to delete |
| eusam/fix-wt03-dark-404 | 2026-12-17 | yes | OK to delete |
| eusam/fix-wt09-seo | 2026-12-16 | yes | OK to delete |
| eusam/fix-wt12-a11y-names | 2026-12-16 | yes | OK to delete |
| eusam/release-r16-batch | 2026-12-15 | yes | KEEP (release ref) |
| eusam/release-rg1-batch | 2026-12-15 | yes | KEEP (release ref) |
| eusam/release-rg1b-batch | 2026-12-17 | yes | KEEP (release ref) |
| eusam/release-rg2-int | 2026-12-17 | yes | KEEP (release ref) |
| eusam/test-ai-budget-enforcement | 2026-12-15 | yes | OK to delete |
| eusam/test-fix-flaky-ratelimit | 2026-11-27 | yes | OK to delete |
| eusam/test-i18n-parity | 2026-12-05 | yes | OK to delete |
| eusam/test-p09-rtl-guard | 2026-12-05 | yes | OK to delete |
| eusam/test-playwright-role-matrix | 2026-12-07 | yes | OK to delete |
| eusam/test-route-permissions | 2026-11-27 | yes | OK to delete |
| eusam/test-rq033-queue-ops-bench | 2026-12-11 | yes | OK to delete |
| eusam/test-rq072-masar-safety | 2026-12-11 | yes | OK to delete |
| eusam/test-users-auth | 2026-11-27 | yes | OK to delete |
| feat/course-pricing-egp-tiers | 2026-11-10 | yes | OK to delete |
| feat/legal-privacy-completion | 2026-10-18 | yes | OK to delete |
| feat/platform-egp-fx-payment-completion | 2026-10-18 | yes | OK to delete |
| feat/pricing-usd-surcharge-ceiling | 2026-11-10 | yes | OK to delete |
| feat/production-finalization-neutral-ux | 2026-10-20 | yes | OK to delete |
| feature/arabic-engine-and-hardening | 2026-09-13 | yes | OK to delete |
| feature/dark-mode-ai-coach-fixes | 2026-06-28 | yes | OK to delete |
| fix/legal-footer-unpublished-ux | 2026-10-19 | yes | OK to delete |
| fix/users-migration-reconciliation | 2026-10-15 | yes | OK to delete |
| implementation/phase-0-start | 2026-06-22 | yes | OK to delete |
| local/setup/local-development | 2026-02-26 | yes | OK to delete |
| mvp-ready-v1 | 2026-06-22 | yes | KEEP (base ref) |
| release/1 | 2026-12-06 | yes | KEEP (release ref) |
| release/1.1 | 2026-12-06 | yes | KEEP (release ref) |
| release/1.1.1 | 2026-12-06 | yes | KEEP (release ref) |
| release/2 | 2026-12-06 | yes | KEEP (release ref) |
| worktree-agent-a74669636267cfd47 | 2026-08-31 | yes | OK to delete |
