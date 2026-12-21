# Launch state

Table of every launch flag. The same list is served at `/api/v1/admin/launch-state/` (super admin only) and checked by `manage.py go_live_preflight`. A test fails when a flag in `api/admin_ai/launch_state.py` is missing here. "Blocked by" is an id from `docs/OWNER_ACTIONS.md`.

| Flag | Where it is read | Target at launch | Owner | Blocked by | Why |
|---|---|---|---|---|---|
| `AI_CREDENTIALS_MASTER_KEY` | env, key present only | set | Owner | OA-07 | Encrypts AI vault keys. Value is never shown. |
| `ADMIN_MFA_REQUIRED` | setting | on | Owner | OA-08 | Turn on after MFA readiness is 100%. |
| `AI_VAULT_ENABLED` | setting | on | Owner | OA-07 | Needs the master key first. |
| `AI_VAULT_STRICT` | setting | on | Owner | OA-07 | Turn on after the vault works. |
| `ORIGIN_CHECK_MODE` | setting | enforce | Release | none | Move from log to enforce after a clean log week. |
| `entitlements.enforce` | DB feature flag | on | Release | none | Plan limits start to apply. |
| `JOURNEY_V2_ENABLED` | setting | on | Release | none | Verified READY. |
| `SIM_ENGINE_V2_ENABLED` | setting | on | Release | none | Verified READY. |
| `KB_GROUNDING_ENABLED` | setting | on | Release | none | Grounded answers from the knowledge base. |
| `PUBLISH_FLOOR_MODE` | setting | block | Release | none | Course publish blocks under the card minimum. |
| `PAYMENTS_ENABLED` | setting | off | Owner | OA-15 | Stays off until sandbox E2E and Mastercard inputs (hard stop). |

`kb.public_library` stays OFF by design.

## Checks

- `manage.py go_live_preflight` lists PASS, FAIL or UNKNOWN per check. It reads only and never prints a secret value.
- `manage.py go_live_preflight --flag NAME` checks one flag. An unknown name fails.
- `manage.py go_live_preflight --scan` also runs the static scan (hardcoded model ids, key patterns, prints of env values).
- SES and AI vault reachability show UNKNOWN because they can not be tested from the command.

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

## Free-form pricing (P24)

To turn free-form prices ON (allow any whole EGP price, not just the ladder):

**Admin UI**: `/admin/payments/pricingsettings/` → check `enforce_price_points` OFF → Save

**Shell**:
```bash
# Via Django shell
python manage.py shell
>>> from api.payments.models import PricingSettings
>>> s = PricingSettings.load()
>>> s.enforce_price_points = False  # OFF = free-form
>>> s.save()

# Or via management command (if exists)
python manage.py set_pricing_mode --free-form
```

When `enforce_price_points` is ON (default): only 200/250/300/350/400/450 EGP are accepted.
When OFF: any whole EGP >= 0 is accepted. Prices outside the ladder show a warning in admin.

**Security**: On DB error, the system fails closed (enforces the ladder). This prevents unvalidated prices during outages.
