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

## Open for the owner
Give the values for X, N, Y, Z. Then a later task reads `threshold` and
`required_approvals`, adds views, and wires refunds and exports.
