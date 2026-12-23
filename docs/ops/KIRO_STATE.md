# KIRO State

Updated: 2026-12-23 13:45 UTC

Main sha: 6ebb6fa0 (RG6 #558 merged). Live on production: 6b467f5 (RG5 and RG6 are not deployed yet).

| item | branch | PR URL | CI | next step |
|---|---|---|---|---|
| 1 Copilot execute | eusam/feat-p26-copilot-execute-v2 | https://github.com/mohamedsaber3108/E_USAMM/pull/549 | merged in RG6 #558 | deploy with RG5+RG6; flag ADMIN_COPILOT_WRITE_ENABLED stays OFF; API only, no admin page |
| 2 Arabic admin | eusam/feat-ar10-admin-arabic-1 | https://github.com/mohamedsaber3108/E_USAMM/pull/547 | merged in RG6 #558 | deploy with RG5+RG6; only AdminDashboard had hard-coded English |
| 3 Partner Rewards learner | eusam/feat-partner-rewards-learner | https://github.com/mohamedsaber3108/E_USAMM/pull/554 | merged in RG6 #558 | deploy (migrations 0025, 0026); gap: rewards and codes created in Django admin only, no staff create page |
| 4 Dead flags | eusam/feat-admin-language-flag + eusam/chore-dead-flags | https://github.com/mohamedsaber3108/E_USAMM/pull/548 + https://github.com/mohamedsaber3108/E_USAMM/pull/551 | merged in RG6 #558 | deploy; blocker: CARD_AI_JUDGE needs a decision where the judge runs |
| 5 Mailbox pools | eusam/feat-mailbox-pools | https://github.com/mohamedsaber3108/E_USAMM/pull/550 | merged in RG6 #558 | deploy (migration notifications 0013); API only, no admin page |
| 6 Sims playable | eusam/feat-p25-sims-playable | https://github.com/mohamedsaber3108/E_USAMM/pull/556 | merged in RG6 #558 | deploy; SIM_V3_KINDS_ENABLED stays OFF until checked |
| 7 C6 fix1 | eusam/fix-c6-inbox-review-fix1 | https://github.com/mohamedsaber3108/E_USAMM/pull/557 | merged in RG6 #558 | deploy |
| 8 Trace | eusam/docs-trace-after-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/555 | merged in RG6 #558 | updated again on eusam/docs-trace-state-after-rg6 (this branch) |
| AI operator fail closed | eusam/fix-ai-operator-fail-closed | https://github.com/mohamedsaber3108/E_USAMM/pull/552 | merged in RG6 #558 | server .env needs ADMIN_AI_OPERATOR_ENABLED=1 to keep it on |
| RG5 deploy sheet | eusam/docs-deploy-sheet-rg5 | https://github.com/mohamedsaber3108/E_USAMM/pull/553 | merged in RG6 #558 | replace with one sheet for RG5+RG6 |

Also in RG6 #558: #546.

## Next steps

1. Claude's #559 (uv.lock: imapclient, email-reply-parser) must merge before deploy.
2. Then write the deploy sheet for RG5 and RG6 together (live is still 6b467f5).

## Blocked

- CARD_AI_JUDGE_ENABLED: needs a decision where the judge runs (no production code calls services/card_ai_judge.py).

## Owner questions

- answered: AI operator fails closed (PR 552). The server .env needs ADMIN_AI_OPERATOR_ENABLED=1 to keep it on.
