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

## Open for the owner
Give the values for X, N, Y, Z. Then a later task reads `threshold` and
`required_approvals`, adds views, and wires refunds and exports.
