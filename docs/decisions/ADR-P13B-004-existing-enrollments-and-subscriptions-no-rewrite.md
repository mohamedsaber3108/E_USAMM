# ADR-P13B-004: Existing enrollments and subscriptions are read as they are, no row is rewritten

Status: proposed (slice 1). Default taken, owner may change.

## Context
`courses.CourseEnrollment` has `user`, `course`, `status` (active, completed, dropped), progress fields, `enrolled_at`. It has no source, no price and no expiry. It is unique on (`user`, `course`). Orders that paid are linked only through `Order.course` or `Order.bundle` plus `Order.entitlement_granted`. A full refund (`Refund.mark_completed` in `payments/models.py`) updates the order status and the promo use, and does **not** remove the enrollment (no revoke code exists on main). Edge cases 11, 14 and 34 need revoke.

`Course.pricing_type` is `free`, `one_time`, `subscription` or `both`. `enroll` returns 402 only when `pricing_type != "free" and price > 0`. A `subscription`-only course whose `price` is 0 would therefore enrol for free. That follows from the code; no database was read, so it is not known whether such rows exist. `pricing_tiers.py` says subscription-only courses are left untouched, so a zero price is plausible.

## Options
1. Backfill one `UserPackage` or purchase row for every enrollment, then switch reads. Writes millions of rows, and the origin of old rows (paid, free, promo) cannot be told apart.
2. Treat an existing `CourseEnrollment` as a valid grant with reason `purchased` (legacy) and leave it alone.
3. Add a `source` column to `CourseEnrollment` and backfill. Edits a hot table.

## Decision
Option 2.
- `can_access_course` returns `reason="purchased"` for any enrollment with status `active` or `completed`. `dropped` is not access. No change to `CourseEnrollment`.
- A `payments.Subscription` is read at request time as the virtual source `legacy_subscription` (ADR-P13B-002). No row is copied.
- An optional management command `backfill_legacy_userpackages` (slice 2, dry run by default, prints counts, needs `--apply`) can create `UserPackage` rows with `source="migration"` for current subscriptions only. It is idempotent by the unique constraint and never edits an existing row.
- Revoke on refund is a new, separate behaviour and is NOT part of slice 1 (it changes what learners see). It is a slice 2 task with owner input on the refund window (edge case 11 is owner/legal). Until then the engine reports the same access the app gives today.
- The `subscription`-only price-0 case is listed as a finding. Slice 1 does not change `enroll`. A slice 2 task makes `enroll` call `can_access_course` behind the flag, after a read-only count of affected courses on staging.

## Consequences
Nothing a learner has today is lost. The engine cannot yet tell whether an enrollment was paid, free or promo; reports on that wait for the `source` link from `Order` (join through `Order.course`).

## Rollback
No data changed. Remove reads by turning the flag off.
