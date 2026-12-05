# ADR-P06-007: Approval thresholds are pending

Status: accepted, thresholds open (owner decision).

## Context
The P06 pack (A6) asks for approvals on refunds and exports with limits
X, N, Y, Z. It gives no values.

## Decision
- `ApprovalPolicy.threshold` stays null. `required_approvals` defaults to 1.
- Nothing is enforced on refunds or exports yet. No view or URL calls
  `api.ops.services`, so no existing flow changes.
- `decide()` already refuses self-approval, non-pending or expired requests,
  and a decider without the catalogue code for the kind.
- Kind to code: export = `finance.report.export`, refund =
  `finance.refund.approve`. `role_escalation` and `other` have no catalogue
  code, so only a superuser may decide them.

## Round 2 notes
- `decide()` refuses an approver who is not active staff, also a superuser.
- A second account of the same person cannot be detected. Self-approval is
  only blocked for the same account.
- `requires_approval(kind)` fails closed: missing, disabled or null-threshold
  policy means approval is required. A set threshold is not read yet.
- `ApprovalPolicy.clean()` rejects `required_approvals` above 1.
- `request()`, `decide()`, `mark_executed()` and `mark_expired()` each write an
  audit row with `approval_id`. Expiry is not lazy only: run `mark_expired()`
  on a schedule (no scheduler wired yet).
- Status `executed` is set only from `approved`, once, under `select_for_update`.
- Concurrency was checked by reading the code only. It was not run on
  Postgres. SQLite ignores `select_for_update`.

## Owner values (2026-12-05)
Starting values, editable from admin later:
- Refund above 1000 EGP needs a second approval by a super admin.
- Any export containing users' personal data needs super admin approval.

Stored as `ApprovalPolicy.threshold` JSON:
- refund: `{"currency": "EGP", "amount_gt": 1000, "approver": "super_admin"}`
- export: `{"contains_pii": true, "approver": "super_admin"}`

`manage.py seed_approval_policies` creates them (enabled, one approval). It
keeps a threshold an admin already changed unless `--force`. Nothing runs it
automatically. No migration.

`requires_approval(kind, context=None)`: refund is needed when
`context["amount"]` is above `amount_gt` in the same currency; export is needed
unless `contains_pii` is false. Missing or odd context, other currency, other
kinds, and a missing or disabled policy all mean approval is required.
`decide()` for refund and export needs a superuser (also active staff).

## PR 131 review notes
- `is_superuser` is the super-admin flag. The decider must also be active staff.
- A refund amount that is zero, negative, NaN, infinite or unreadable needs
  approval. A bad threshold needs approval too. Nothing raises a 500.
- A disabled policy means approval is always required (fail closed).
- Seed and `--force` write an audit row (`approval_policy_seeded`).
- Nothing is wired to refund or export endpoints yet.
- When exports are wired, the PII flag must be computed on the server from the
  export type and field list. It is never taken from the client.
- Run `manage.py seed_approval_policies` on deploy. Without it a missing policy
  still fails closed.

## Not wired yet
No refund or export endpoint calls `requires_approval` or `request()`. That is
a later slice. Until then no existing flow changes.
