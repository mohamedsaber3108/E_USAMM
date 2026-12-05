# ADR-P10-006: Flag, access mode and pricing of programs

Status: proposed. Default taken, owner may change. Phase P10 (A1).

## Context
The pack says price comes from existing pricing and a bundle may point to a program. On main: `Order.item_type` is `course` or `bundle` (`payments/models.py`), `bundle` is an FK to `courses.CourseBundle`, and `Order.grant_entitlement` only enrols courses. `bundles.Bundle` cannot be ordered yet (P07 plan fact 5, ADR-P07-003). P13B has no code on main. Course prices are limited to a point list. Module switches live in `admin_ai/flags.py` MODULES; a key not listed cannot be set.

## Decision
- Flag: add key `programs` to MODULES, group `learn`, default off. Off means the new API answers 404 and the UI shows no route or link. This follows the P13B pattern of one explicit key.
- `Program` has no price field. A new money model would clash with P13A/C and with PR4 (integer minor units, no second money model).
- `access_mode` is `free` or `paid`, default `paid` (safe default).
  - `free`: a signed-in learner can enrol themselves.
  - `paid`: self-enrolment answers 402 with code `purchase_required`. Staff can enrol a user by hand with a reason and an audit row.
- The commercial link comes later: nullable `Bundle.program` FK, the order of such a bundle, and the grant on verified payment. These wait for P07 T9 and T10 and for P13B T3 and T6 (plan section 4). Until then no program can be sold, so slice 1 cannot create a paid-access bug.
- Courses inside a program keep their own access. A learner with no entitlement to a paid course in the program sees that item as locked. Slice 1 does not grant course access.
- No promo, no refund and no certificate-revoke link in slice 1 (edge cases 11, 12, 34 need owner and legal input).

## Consequences
- Slice 1 programs can only be free or staff-enrolled. This is enough to test the path and the certificate record.
- The flag name `programs` is new and needs a yes from the owner (plan section 6, item 10).
