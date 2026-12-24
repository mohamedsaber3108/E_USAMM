# KIRO State

Updated: 2026-12-24 02:05 UTC

Main sha: 31584505 (RG8: rows 5, 14, public throttle fix). Live on production: 6ebb6fa0 since 2026-12-23 13:34 UTC.

| item | branch | PR URL | CI | next step |
|---|---|---|---|---|
| 1 Copilot execute | eusam/feat-p26-copilot-execute-v2 | https://github.com/mohamedsaber3108/E_USAMM/pull/549 | merged in RG6 #558, live | flag ADMIN_COPILOT_WRITE_ENABLED stays OFF; API only, no admin page |
| 2 Arabic admin | eusam/feat-ar10-admin-arabic-1 | https://github.com/mohamedsaber3108/E_USAMM/pull/547 | merged in RG6 #558, live | only AdminDashboard had hard-coded English |
| 3 Partner Rewards learner | eusam/feat-partner-rewards-learner | https://github.com/mohamedsaber3108/E_USAMM/pull/554 | merged in RG6 #558, live | flag OFF; staff page added in row 10 |
| 4 Dead flags | eusam/feat-admin-language-flag + eusam/chore-dead-flags | https://github.com/mohamedsaber3108/E_USAMM/pull/548 + https://github.com/mohamedsaber3108/E_USAMM/pull/551 | merged in RG6 #558, live | blocker: CARD_AI_JUDGE needs a decision where the judge runs |
| 5 Mailbox pools | eusam/feat-mailbox-pools | https://github.com/mohamedsaber3108/E_USAMM/pull/550 | merged in RG6 #558, live | flag OFF; API only, no admin page |
| 6 Sims playable | eusam/feat-p25-sims-playable | https://github.com/mohamedsaber3108/E_USAMM/pull/556 | merged in RG6 #558, live | proof added in row 14 |
| 7 C6 fix1 | eusam/fix-c6-inbox-review-fix1 | https://github.com/mohamedsaber3108/E_USAMM/pull/557 | merged in RG6 #558, live | none |
| 8 Trace | eusam/docs-trace-after-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/555 | merged in RG6 #558 | done |
| AI operator fail closed | eusam/fix-ai-operator-fail-closed | https://github.com/mohamedsaber3108/E_USAMM/pull/552 | merged in RG6 #558, live | server .env needs ADMIN_AI_OPERATOR_ENABLED=1 to keep it on |
| RG5 deploy sheet | eusam/docs-deploy-sheet-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/553 | merged in RG6 #558 | done: RG5 and RG6 are live |

Also in RG6 #558: #546.

## Close-out rows (2026-12-24, main 31584505) - DONE

| row | branch | PR URL | CI | status |
|---|---|---|---|---|
| 5 Sponsor proposals staff page | eusam/feat-sponsor-proposals-staff-page | https://github.com/mohamedsaber3108/E_USAMM/pull/570 | merged | ✅ done |
| 14 Sim kinds play-through | eusam/docs-row14-sim-kinds-proof | https://github.com/mohamedsaber3108/E_USAMM/pull/571 | merged | ✅ done |
| 10 Partner Rewards staff page | origin/eusam/feat-partner-rewards-staff-page | - | merged in RG7 | ✅ done |
| 13 Copilot admin page | origin/eusam/feat-copilot-admin-page | - | merged in RG7 | ✅ done |
| 11 Arabic admin wave 2 | origin/eusam/feat-arabic-admin-wave-2 | - | merged in RG7 | ✅ done |
| Public throttle fix | claude/fix-public-throttle | https://github.com/mohamedsaber3108/E_USAMM/pull/572 | merged | ✅ done |

## Proof rows (merged in main)

Rows 2, 5, 6, 8, 14, 19, 20, 21: see docs/ops/CLOSEOUT_PROOF.md. All have code and tests proven. Owner gaps: flag values in production, AI caps (OA-24), AGE_GATE_EFFECTIVE_AT value.

## Blocked

- CARD_AI_JUDGE_ENABLED: owner picks Option A or B in docs/ops/CARD_AI_JUDGE_OPTIONS.md (no production code calls services/card_ai_judge.py; recommendation A).

## Next steps

1. Deploy main 31584505 to production
2. Owner turns on flags: PROGRAMS_SPONSORS_ENABLED, SIM_V3_KINDS_ENABLED
3. Owner sets AI budget caps (OA-24)
4. Owner confirms AGE_GATE_EFFECTIVE_AT value
