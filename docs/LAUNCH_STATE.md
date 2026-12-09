# Launch state

This file did not exist on this branch (release/1.1 720f559). It was created for the 18+ ruling. Add other launch facts here as they are decided.

## Flag state

Facts as of 2026-12-07: live = tag `release-20261206-5` (`090ae91`). `AGE_GATE_EFFECTIVE_AT` is set. `PAYMENTS_ENABLED` and the other flags checked by the off-check pass it. No other live value was read on the server.

Order to turn flags on. Do one row at a time. Money and AI flags stay OFF until the owner decides.

| Order | Flag | Default | Live value | Turn on when |
|---|---|---|---|---|
| 1 | `JOURNEY_V2_ENABLED` | off | unknown, not read on server | Ready. Use the script on branch `eusam/chore-flags-on-v1`. Shows only for courses converted to structure_version 2 |
| 1 | `SIM_ENGINE_V2_ENABLED` | off | unknown, not read on server | Ready. Same script. API only, no React screen |
| 2 | `PROGRAMS_ENABLED` | not in settings on main | unknown, not read on server | After its PR ships |
| 2 | `PRACTICE_V2_ENABLED` | off | unknown, not read on server | After its PRs ship (generator and checkers) |
| 2 | `LEADERBOARD_NEARBY_ENABLED` | not in settings on main | unknown, not read on server | After its PR ships |
| Owner | `KB_PUBLIC_LIBRARY_ENABLED` | off | unknown, not read on server | Owner decides. Makes the knowledge library public |
| Owner | `KB_GROUNDING_ENABLED`, `PUBLISH_FLOOR_MODE=block` | off, warn | unknown, not read on server | Owner decides |
| Off | `PAYMENTS_ENABLED` | off | off (passes the off check) | Owner decides, after sandbox end-to-end test |
| Off | `PROMO_ENGINE_V2`, `ORDER_REF_V2`, `RECEIPTS_ENABLED`, `ORDER_BUNDLE_V2_ENABLED` | off | unknown, not read on server | Money flags. Owner decides |
| Off | `ENTITLEMENTS_ENFORCE` | off | unknown, not read on server | Owner decides |
| Off | `AI_VAULT_ENABLED`, `AI_VAULT_STRICT`, `AGENT_PLANS_DB` | off | unknown, not read on server | AI flags. Owner decides. The vault needs its master key on the server first |
| Set | `AGE_GATE_EFFECTIVE_AT` | empty | set | Already set |

## Rules decided by the owner

- 18+ only (owner ruling 2026-12-06): signup age checkbox, terms clause, under-18 blocked
  - Sign-up (`/api/v1/auth/register/`) and Cognito sign-up need `age_confirmed=true`. Anything else gets 400 with an English and Arabic message.
  - A new Google or GitHub account needs `age_confirmed=true` too. Existing accounts sign in as before.
  - `age_confirmed_at` on the user profile records when it was confirmed. It is empty for older accounts. No birth date is asked or stored.
  - The Terms 18+ clause is a new DRAFT version `1.1.0-draft-18plus` (en and ar). It is not public until the owner publishes it in the Legal admin.
  - Minors support (parental consent) is later and needs legal review. See `docs/closeout/REMAINING.md`.
- Retention 400 days, approved 2026-12-06: learning-event records (LearningEvent) are kept 400 days, then deleted. The Privacy Policy clause is a new DRAFT version `1.1.0-draft-ret400` (en and ar), not public until the owner publishes it in the Legal admin. The prune command is `manage.py prune_learning_events` (`--days 400 --dry-run`); the schedule is an owner install, see `docs/closeout/REMAINING.md`.
