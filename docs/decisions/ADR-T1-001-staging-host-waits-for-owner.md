# ADR-T1-001: Staging host waits for the owner (P12-S2-T01)

Status: accepted as default taken, owner may change.
Date: 2026-12-08. Source: AUDIT-P20-P24-ADR.md section 4, "ADR-T1 W1 scope".

## Context

The order says "create staging". No staging host exists. `P12-SLICE1-PLAN.md` says not to
invent one, and open input O1 asks the owner for a host. A new server spends money outside the
approved accounts. That is hard stop 5 of the standing approval.

## Decision

1. W1 builds everything that needs no new server:
   - `docs/runbooks/staging.md`
   - `deploy/staging.env.example` (names only)
   - a staging mode in `deploy/deploy.sh` (`DEPLOY_MODE=staging`) that refuses production names
   - test `deploy/tests/test_staging_guard.sh`
2. Staging uses a separate database name, a separate service unit, a separate web root, and
   flags off. Smoke runs through `scripts/post_deploy_verify.sh`.
3. The staging host itself is not created. Row P12-S2-T01 stays "N" (owner host decision).
   The owner names the host, or says no staging.

## Consequences

- Until a host exists, migrations are checked in CI and on a restored copy of a production dump.
  This is weaker than a real staging host. It is a known risk.
- The guard is a safety net. It does not prove a host is staging. The owner-chosen host name in
  `DEPLOY_EXPECTED_HOST` and the production host name in `DEPLOY_PRODUCTION_HOST` do that.
- Reversible: remove `DEPLOY_MODE` and the guard is off. Production deploys do not change.

## Needs owner

- Choose a staging host (or decline), and approve any monthly cost.
