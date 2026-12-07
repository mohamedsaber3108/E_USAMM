# ADR-P18-009: Flag activation order, read-only launch state, fewer columns

Status: proposed. Default taken, owner may change.

## Context
The pack wants every feature on at launch, controlled from the dashboard, with a launch-state register. The repo's flags are process environment (`os.getenv` in `config/settings/base.py`): `ADMIN_MFA_REQUIRED`, `AI_VAULT_ENABLED`, `AI_VAULT_STRICT`, `JOURNEY_V2_ENABLED`, `SIM_ENGINE_V2_ENABLED`, `ENTITLEMENTS_ENFORCE`, `PAYMENTS_ENABLED`, `ORDER_REF_V2`, `RECEIPTS_ENABLED`, `PROMO_ENGINE_V2`, `KB_GROUNDING_ENABLED`, `KB_PUBLIC_LIBRARY_ENABLED`, `ORIGIN_CHECK_MODE`, `PUBLISH_FLOOR_MODE`. Only registry modules (`FeatureFlag` rows) are editable from the dashboard, and none is enforced yet.

## Decision
1. **Order** is the table in section 5 of `P18-FULL-PLAN.md`: base deploy, master key, origin check, staff MFA, first credential, vault, other providers, budgets, strict vault, kill-switch drill, entitlements, journey, grounding, simulations, money flags, publish floor, payments (not in this plan), Bedrock IAM role last. Each step has a verify line and one rollback step.
2. **Env flags stay env flags.** The dashboard shows them read-only, with each precondition as pass or fail (T28, T29). A person with server access changes them. Reason: a dashboard switch for `AI_VAULT_ENABLED` or `PAYMENTS_ENABLED` would let one stolen admin session change the security posture.
3. **Preflight command** `go_live_preflight --flag NAME` (T30) prints PASS or FAIL per check, never a secret. The deploy sheet runs it before each flag.
4. **One flag at a time**, with a recorded backup id and previous SHA, and a 24 hour wait on money and AI flags unless the owner says otherwise.
5. **Fewer columns than the pack.** No `auth_mode` or `environment` on the credential (auth follows the provider; one server is one environment), no per-route credential FK or per-call limits. Status is computed. Owner may change.
6. **Launch state register** `docs/LAUNCH_STATE.md` is a doc plus a test that fails when a flag in settings is not listed (T40). Default ON; known OFF by design: `kb.public_library`; `PAYMENTS_ENABLED` is OFF until its hard stop clears.
7. `PAYMENTS_ENABLED` is never turned on by this plan.

## Alternatives
- Editable env flags in the dashboard: rejected (see 2).
- Turn all flags on in one release: a failure could not be traced to one flag. Rejected.

## Consequences
Launch takes about 18 small steps. Each is reversible by one flag change, except the master key (S1), which is additive.

## Risks and undo
A missed precondition could turn on a half-built feature. The preflight and the read-only card reduce that. Undo per row in the plan.
