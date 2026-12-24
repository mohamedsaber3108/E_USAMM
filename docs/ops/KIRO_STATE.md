# KIRO State

Updated: 2026-12-24 01:45 UTC

Main sha: ad0f499a (RG7 #568 merged). Live on production: 6ebb6fa0 since 2026-12-23 13:34 UTC (owner: health OK; migrations courses 0131, notifications 0013, payments 0025 and 0026 applied; rollback 6b467f5).

| item | branch | PR URL | CI | next step |
|---|---|---|---|---|
| 1 Copilot execute | eusam/feat-p26-copilot-execute-v2 | https://github.com/mohamedsaber3108/E_USAMM/pull/549 | merged in RG6 #558, live | flag ADMIN_COPILOT_WRITE_ENABLED stays OFF; API only, no admin page |
| 2 Arabic admin | eusam/feat-ar10-admin-arabic-1 | https://github.com/mohamedsaber3108/E_USAMM/pull/547 | merged in RG6 #558, live | only AdminDashboard had hard-coded English |
| 3 Partner Rewards learner | eusam/feat-partner-rewards-learner | https://github.com/mohamedsaber3108/E_USAMM/pull/554 | merged in RG6 #558, live | flag OFF; gap: rewards created in Django admin only, no staff create page |
| 4 Dead flags | eusam/feat-admin-language-flag + eusam/chore-dead-flags | https://github.com/mohamedsaber3108/E_USAMM/pull/548 + https://github.com/mohamedsaber3108/E_USAMM/pull/551 | merged in RG6 #558, live | blocker: CARD_AI_JUDGE needs a decision where the judge runs |
| 5 Mailbox pools | eusam/feat-mailbox-pools | https://github.com/mohamedsaber3108/E_USAMM/pull/550 | merged in RG6 #558, live | flag OFF; API only, no admin page |
| 6 Sims playable | eusam/feat-p25-sims-playable | https://github.com/mohamedsaber3108/E_USAMM/pull/556 | merged in RG6 #558, live | SIM_V3_KINDS_ENABLED stays OFF until checked |
| 7 C6 fix1 | eusam/fix-c6-inbox-review-fix1 | https://github.com/mohamedsaber3108/E_USAMM/pull/557 | merged in RG6 #558, live | none |
| 8 Trace | eusam/docs-trace-after-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/555 | merged in RG6 #558 | updated again on eusam/docs-trace-state-after-rg6 (this branch) |
| AI operator fail closed | eusam/fix-ai-operator-fail-closed | https://github.com/mohamedsaber3108/E_USAMM/pull/552 | merged in RG6 #558, live | server .env needs ADMIN_AI_OPERATOR_ENABLED=1 to keep it on |
| RG5 deploy sheet | eusam/docs-deploy-sheet-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/553 | merged in RG6 #558 | done: RG5 and RG6 are live |

Also in RG6 #558: #546.

## Close-out rows (2026-12-24, main ad0f499a)

| row | branch | PR URL | CI | next step |
|---|---|---|---|---|
| 5 Sponsor proposals staff page | eusam/feat-sponsor-proposals-staff-page | https://github.com/mohamedsaber3108/E_USAMM/pull/570 | green | Claude merge |
| 14 Sim kinds play-through | eusam/docs-row14-sim-kinds-proof | https://github.com/mohamedsaber3108/E_USAMM/pull/571 | docs | Claude merge |
| 10 Partner Rewards staff page | eusam/feat-partner-rewards-staff-page | https://github.com/mohamedsaber3108/E_USAMM/pull/562 | not read yet | Claude merge |
| 13 Copilot admin page | eusam/feat-copilot-admin-page | https://github.com/mohamedsaber3108/E_USAMM/pull/563 | not read yet | Claude merge |
| 11 Arabic admin wave 2 | eusam/feat-arabic-admin-wave-2 | https://github.com/mohamedsaber3108/E_USAMM/pull/564 | not read yet | Claude merge |
| 24 READY flag turn-on + smoke | eusam/docs-ready-flags-turn-on | this PR | not read yet | Claude merge; owner turns flags on one per run |
| 23, 25 | next branches | pending | | |

## Proof rows (branch eusam/docs-row14-sim-kinds-proof)

Rows 2, 5, 6, 8, 14, 19, 20, 21: see docs/ops/CLOSEOUT_PROOF.md. Row 5 now has a staff page (PR #570). Row 14 proof added (PR #571). Owner gaps: flag values in production, AI caps (OA-24), AGE_GATE_EFFECTIVE_AT value.

## Rows 23 and 25 (branch eusam/docs-card-judge-options-live-history)

Row 23: docs/ops/CARD_AI_JUDGE_OPTIONS.md written, waits for the owner's A or B. Row 25: DEPLOY_PLAYBOOK.md Live history has the 6ebb6fa0 row and the STRATEGY_STUDIO_ENABLED row.

## Next steps

1. Next deploy: after Claude's #559 (uv.lock: imapclient, email-reply-parser) merges. Live stays 6ebb6fa0 until then.
2. Done on eusam/docs-card-judge-options-live-history: 6ebb6fa0 line in DEPLOY_PLAYBOOK.md Live history.

## Close-out rows 10, 13, 11 (2026-12-23, branches pushed by the owner or waiting for Lead to push)

| row | branch | PR URL | CI | next step |
|---|---|---|---|---|
| 10 Partner Rewards staff page | eusam/feat-partner-rewards-staff-page (dfafa29b) | Claude opens | not run | Claude PR and merge |
| 13 Copilot admin page | eusam/feat-copilot-admin-page (207e9460) | Claude opens | not run | Claude PR and merge |
| 11 Arabic admin wave 2 | eusam/feat-arabic-admin-wave-2 | Lead pushes | not run | wider scan found 1 hard-coded prop (AdminUsers description) and 1 English fallback (pricing errorMessage); both fixed; gate now also scans admin-pricing, admin/packages and the description, subtitle, tooltip props |

## Blocked

- CARD_AI_JUDGE_ENABLED: owner picks Option A or B in docs/ops/CARD_AI_JUDGE_OPTIONS.md (no production code calls services/card_ai_judge.py; recommendation A).

## Owner questions

- answered: AI operator fails closed (PR 552). The server .env needs ADMIN_AI_OPERATOR_ENABLED=1 to keep it on.
