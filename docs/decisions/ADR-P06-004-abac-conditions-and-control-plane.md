# ADR-P06-004: ABAC conditions to support now, and the future control plane

Status: proposed.

## Context
Pack A3 gives `RolePermission.scope` and `conditions` JSON. PART B asks which conditions to support
now and how this becomes a shared control plane later.

## Conditions supported in v1 (small, checkable in code)
| Condition | Example | Checked against |
|---|---|---|
| `category_in` | edit courses only in category X | object's category |
| `max_amount_minor` | refund only below 500 EGP | request amount |
| `own_content` | edit only what I created | `created_by` |
| `max_items` | publish at most N items per call | request size |
| `expires_at` | grant ends on a date | clock |

Anything above these thresholds does not deny by itself; it creates an `ApprovalRequest` (task 7).
Unknown condition keys deny (fail closed).

## Control plane later
Keep the catalogue code strings product-neutral (`resource.action`) and keep `platform` as a scope
type. A product adapter later maps its own resources to codes. The module registry keeps `code`,
`route`, `required_permission`, so another product can register modules. Nothing in this slice
couples E-USAM to another product.

## Consequences
Condition evaluation lives in one function, so adding a key is one place plus one test.
