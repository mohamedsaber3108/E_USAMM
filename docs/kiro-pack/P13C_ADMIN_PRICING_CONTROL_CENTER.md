# P13C — Admin "Pricing & Packages Control Center" (direct build prompt)

Send with `01_GLOBAL_RULES.md`. Requires P06 (shell, permissions, approvals, audit) and P13B (engine). Builds inside the existing admin shell at `/admin/pricing` (extends existing `admin-pricing` tabs: Summary, Courses, Rates — keep them).

## Goal
The owner controls ALL pricing and access from the dashboard — no code change, no DB edit: prices, packages, features, per-user and per-segment exceptions, credits, bundles, offers, organizations — with preview, scheduling, approvals, audit and impact analysis.

## PART A — EXECUTE (screens; every action server-side permission-checked + audited)

### 1. Overview
KPIs (from P07 read models): MRR, ARR, active subscribers per package, ARPU, free→paid conversion, churn, refunds, AI cost per package vs revenue (margin), top courses by revenue, promo cost. Alerts: margin below threshold, price change pending approval, expiring offers.

### 2. Feature Catalog
- Table of `FeatureDefinition` with category filters; create/edit (key immutable after use), type/unit/period/combine rule/credit cost/default (Free) value, EN/AR names & descriptions, public visibility, "where enforced" (read-only list from code registry).
- Kill switch per feature (P06 A10) with reason.
- "New feature not built yet" state: features can be defined in advance (hidden from pricing page until `is_active`).

### 3. Package Builder
- List of packages (draft/active/archived, versions, subscriber counts).
- Builder: name/description EN/AR, kind, badge/highlight, course scope; **features × value matrix editor** (toggle / number / dropdown per feature) with inline comparison to other packages; prices per interval (monthly/quarterly/annual/one-time) + student price; scheduled price changes (valid_from).
- Clone package, compare two versions (diff), publish new version (approval if price change > X% or feature removal), grandfathering choice: keep existing subscribers on old version until renewal / migrate now (with notice email).
- Live preview of the public pricing page (EN/AR, monthly/annual toggle, mobile).

### 4. Course Pricing
- Tier rules (Essentials/Professional/Advanced/Specialization), allowed price points (200…500 editable), suggested tier from duration/simulations.
- Bulk re-price with impact preview (enrolled learners unaffected; revenue projection), approval, schedule.
- Per-course override with reason.

### 5. Bundles & Programs
- Auto-bundle rules (any N courses → %), career-track bundles, diploma prices, installments (only if gateway supports), program early-bird.
- Shows both legacy bundle systems (`courses.CourseBundle`, `bundles.Bundle`) through the adapter with a clear label; new bundles created only in the unified flow.

### 6. Offers & Promotions
- Promo codes (P07 A3 engine): create/batch-generate, fixed/percent, scope (courses/bundles/packages/credits/cert fees/programs), segments/users, dates, limits, min order, stacking rules (with student discount, with auto-bundle), max discount cap, preview financial impact.
- Automatic offers: first-purchase discount, launch price ("first month 99"), seasonal campaigns, win-back max discount (P07 A6), upgrade credit (course → annual plan).
- Student discount: settings + verification queue (approve/reject with reason; documents auto-deleted after decision per retention rule).
- Referral program settings and fraud flags (self-referral, same device/payment).

### 7. Credits
- Credit packs (price, credits, expiry), per-action credit costs, global free daily allowance, grant credits to a user/segment (reason, approval above threshold), ledger viewer per user.

### 8. Users & Segments (pricing side)
- Search user → effective entitlements with sources, usage meters, packages history, credits ledger, orders.
- Actions: grant/comp a package (duration, reason), add feature override (value + expiry), reset a usage counter (reason), extend subscription, migrate package version, revoke — all audited; sensitive ones need approval.
- Segment actions: apply override/offer to a P07 segment with preview count and approval.

### 9. Organizations
- Org accounts, seat counts, package, price per seat, invoices (manual), seat assignment/reassignment, usage report per org.

### 10. Experiments (behind flag, off by default)
- Price A/B test for **new visitors only**, fixed assignment per visitor, never changing price mid-checkout, auto-stop on guardrail; results with confidence. Legal review note shown before enabling.

### 11. History & Audit
- Every pricing change with before/after, who, when, reason, approval; restore previous version (creates a new version, never edits history).

### Permissions (seed into P06 catalogue)
`pricing.view`, `pricing.package.edit`, `pricing.package.publish`, `pricing.price.change`, `pricing.course.price`, `pricing.offer.manage`, `pricing.credits.grant`, `pricing.override.grant`, `pricing.org.manage`, `pricing.experiment.manage`. Defaults: Finance Operator (view, offers, credits ≤ threshold), Super Admin (all), Content Manager (view only).

### Gate
From the dashboard only, the owner can: create a package with 3 features, publish it with a scheduled price, give one user a 7-day override, run a 20% promo on a segment, and see the change on the public pricing page and in a test learner's limits — all audited.

## PART B — THINK & EXTEND
1. Propose a "pricing simulator" (what-if revenue/margin when changing prices or limits) using historical conversion data.
2. Propose localized price display rounding rules (e.g. 249 vs 250) and test plan.
