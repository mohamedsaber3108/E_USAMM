# ADR-P13C-002: Price changes go through approval (same style as ADR-P07-005)

Status: proposed. Depends on P06 approvals (`eusam/feat-p06-approval-thresholds`) being merged.

## Context
The task rule: any price change must go through the approval rules. On main, a course price change applies at once (`pricing_ops.apply_course_pricing`, permission `CanEditPricing`, audit row, no approval). Two bundle price writes in `courses/views_pricing.py` also apply at once and write no audit row. P06 `ops.services` has `request`, `decide`, `requires_approval`, `mark_executed`. It fails closed. Its kinds are `export`, `refund`, `role_escalation`, `other`. No view or URL calls it. The owner has not given the percent X from pack P13C.

## Decision
1. Add approval kind `pricing` (additive choices migration in `ops`). Deciding needs an active staff superuser who is not the requester. This is the same rule as refund and export.
2. Publishing a package version (new price or feature removal) always creates `ApprovalRequest(kind="pricing")` and answers 202. The policy threshold JSON is `{"percent_gt": null, "feature_removal": true, "approver": "super_admin"}`. While `percent_gt` is null, `requires_approval` returns true. When the owner sets X, a price rise of X percent or less with no feature removed may publish without approval. A price drop is never below the approval line until the owner says so (open input).
3. The request payload holds the version id, a SHA-256 hash of the features and prices, the before and after summary and the reason. Nothing else. Execution recomputes the hash. A draft changed after the request refuses with 409. Execution happens once, in one transaction, and calls `mark_executed`.
4. Price validity follows approval. `PackagePrice.valid_from` is set at request time. If the request is approved after `valid_from`, the price is valid from the approval time (the later of the two), so no past date gives a backdated price.
5. Existing course writes, bundle writes, rates and surcharge are not gated in slice 1. A flag `PRICING_APPROVALS_ON_COURSES` (default off) is reserved. When on, the same request flow applies to bulk course re-price and price-point list changes. The flag name is a default taken, owner may change.
6. Bundle price writes get an audit row only (task T4); behaviour does not change.
7. Edge cases that need a test: requester tries to decide; second account of the same person (cannot be detected, owner keeps one super-admin per person); request expires (draft stays draft); two decide calls at once; approved request after the draft was edited; `percent_gt` of 0 or negative; currency other than EGP (rejected, EGP only in slice 1).

## Consequences
Until the owner sets X, every package publish needs a second superuser. With one superuser account, no package can go live. The owner must have two. This is intended (fail closed).

## Rollback
Remove the publish endpoint call to `request_publish`. Draft packages stay draft. Nothing live changes because no package is live from code.
