# ADR-P07-005: Refund and PII export approvals

Status: proposed. Depends on P06 approvals (`eusam/feat-p06-approvals`) being merged.

## Context
Owner rules (task brief): a refund over 1000 EGP needs approval by a second super-admin. A PII export needs super-admin approval. P06 built `api.ops.services` (`request`, `decide`, `mark_executed`, `requires_approval`) and a catalogue (`finance.refund.approve`, `finance.report.export`). Its ADR-P06-007 says thresholds are open, nothing is enforced and no view calls the service. P07 today: `RefundViewSet.approve` needs only `CanApproveRefund`; there is no export endpoint.

## Decision
1. After P06 merges, a refund with `amount_minor` greater than 100000 (EGP minor units; other currencies compared by `base_amount_minor`) is not executed by `approve`. The call creates an `ApprovalRequest(kind="refund")` with the refund id and reason, answers 202, and the provider call runs only after another super-admin decides "approved" and the request is moved to executed once.
2. At 100000 or less, the current rule stays: `refund.approve` permission, reason, audit row.
3. A PII export always creates `ApprovalRequest(kind="export")`; the file is built only for an approved request, once, and expires.
4. The requester can never decide the request (P06 `decide` already refuses it). A second account of the same person cannot be detected; the owner must keep one super-admin account per person.
5. The threshold lives in `ApprovalPolicy.threshold` (1000 EGP) when P06 reads it; until then a constant `REFUND_APPROVAL_THRESHOLD_MINOR = 100000` in `payments/approval_rules.py` with a comment.
6. Edge cases: exactly 1000.00 EGP needs no second approval (over, not at); partial refunds are summed per order (the refund total, not each part, is compared); a request that expires leaves the refund `requested`.

## Consequences
Owner must also set P06's open values (X, N, Y, Z) or accept these. If P06 is not merged, T13 does not start. Tests must cover boundary 100000 and 100001 minor units.

## Rollback
Remove the call site; refunds follow the old rule.
