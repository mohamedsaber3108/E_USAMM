# P07 — Admin: Education Operations (Content, CMS, Commerce, Analytics, Win-back, Reports)

Send with `01_GLOBAL_RULES.md`. Decisions A5–A9. Requires P06 (permissions, audit, approvals).

## PART A — EXECUTE

### A1. Content Studio (courses, programs, cards, question bank)
- Course tree editor: Course → Modules → Lessons → Cards with drag-and-drop ordering (dnd-kit), phase badges, variant picker with schema-driven forms, bilingual side-by-side editing, preview as learner (desktop/mobile, EN/AR).
- Statuses: draft → review → scheduled → published → archived; version history with diff and restore; publishing runs `QualityStandard` checks (P02 A5) and requires `courses.course.publish`.
- Bulk actions (audited, approval above threshold): publish/unpublish, move, re-tag, regenerate a card with AI (creates draft revision, never overwrites).
- Question bank manager with item analysis (from P02) and flags.
- Media library (django-storages) with alt text required.
- Course versioning for enrolled learners: learners stay on their version unless migration is approved; migration report shows impacted learners.

### A2. Landing & site CMS (extend `marketing.LandingPageContent`, `Testimonial`, `BrandAsset`)
- Section registry: hero (headline, sub, CTA text/link, illustration), stats, steps, categories, featured courses/bundles/simulations, card types showcase, testimonials, FAQ, partners, banners/announcement bar, footer/nav links, SEO (title, description, OG image, canonical) — each section enable/disable/reorder, bilingual, scheduled publish, preview, version history.
- Frontend `Landing.tsx` reads sections from API with safe fallback to current static content (no visual regression).
- Fix: raw i18n key `landing.topics.viewAll` shown on production landing → add missing keys and a CI check that fails on missing EN/AR keys used in code.
- Link governance: validate URLs, block `javascript:` and open redirects, allowlist external domains.

### A3. Promo codes & checkout pricing (package/feature/price management is owned by P13C; entitlements by P13B — see `07_CONSISTENCY_AND_OWNERSHIP.md`)
- `payments.PromoCode`: code (or batch-generated unique codes), type fixed|percent, currency, applies_to (courses/bundles/programs/plans/categories), eligible users/segments, min order, start/end, global limit, per-user limit, stacking rule, status; `PromoRedemption` (order, user, amount, status). Atomic redemption with `select_for_update` + unique constraints (no race double-use), brute-force rate limit on code checks, preview of financial impact before activation. Adapter reads `BundlePromotion` codes so existing ones keep working.
- Checkout shows original price, discount, final amount, currency, and USAM branding; promo validated server-side again at order creation.
- Fulfilment: on verified payment call `entitlements.grant_package` / enrollment / credits (P13B). Entitlement views/overrides live in P13C.

### A4. Orders, transactions & finance center
- References: new orders get `reference = E-YYYY-XXXXXXXX` (ULID/base32, unique index); keep `platform_code='E'`; never rewrite old references. Display all IDs distinctly: Order ID, internal reference, gateway reference (`provider_reference`), payment attempt (`Transaction.id`).
- Transaction center: search by reference/order/user/email/gateway ref; filters (status, provider, date, product, promo); detail page with timeline (order created → checkout → gateway response → webhook verified → entitlement granted → receipt sent → refund), ledger entries, webhook events (redacted), reconciliation state.
- Payment funnel tracking events: pricing viewed → checkout started → session created → gateway redirect → result → webhook verified → entitlement → receipt.
- Actions (permission + reason + audit + approval thresholds): refund, mark manual payment received (manual provider), resend receipt, re-run entitlement (idempotent), reconciliation resolve.
- Finance dashboards: revenue by course/bundle/program/category/promo/period, net vs gross, refunds, failed/pending payments, AOV.
- Gateway: keep `manual` live; add `sandbox_fake` gateway for automated tests only (cannot be enabled in production settings). Mastercard Gateway Hosted Checkout adapter (see `06_MASTERCARD_GATEWAY_INPUTS.md`) is scaffolded behind a flag and remains `NotImplementedError` until owner provides official docs/credentials (list exact inputs in phase report). Webhook framework: signature verification interface, replay window, idempotent handler, dead-letter. Never activate a course from the browser success page alone. Never store card data.

### A4b. Checkout experience, subscriptions, invoices, saved cards (complete the money journey)
- **Checkout page**: USAM logo and branding, item details, original price, promo field, discount, final amount and currency (EGP base; display FX labeled as indicative with source/time), legal acceptance (legal app), secure hosted payment step. Clear states for: success (after server verification), pending, failed, cancelled, expired, connection lost (resume via order reference; idempotency key prevents double charge). Confirmation email + in-app notification + receipt after verified payment.
- **Pending/abandoned orders**: auto-expire after N minutes, reminder email (consent-aware), visible in admin.
- **Subscriptions** (existing `Plan`/`Subscription`): admin view of active/past_due/cancelled, renewal schedule, manual cancel/pause with reason, failed-renewal retry (dunning) schedule configurable — only where the gateway supports recurring; otherwise renewal by reminder + new checkout. Upgrade/downgrade rules recorded in ADR.
- **Invoices/receipts**: numbered receipts per order (`E-` prefix series), PDF generation (reuse certificate PDF stack), bilingual, downloadable by learner and admin, resend; corrections only via credit note (compensating entry), never editing history.
- **Saved cards**: only through the gateway's tokenization/vault; store token reference + brand + last4 + expiry month/year if returned. Never PAN/CVV. Learner can remove saved cards. Document PCI DSS scope (expected SAQ-A with hosted checkout) for owner/compliance review.
- **Webhooks**: signature verification, timestamp/replay window, idempotent processing, out-of-order handling, raw payload stored redacted with retention limit, reconciliation job daily comparing orders vs gateway reports.

### A4c. Metric definitions (data dictionary)
`docs/analytics/METRICS.md` + an admin page listing every KPI with exact definition (e.g. active learner = ≥1 learning event in 7 days; completion = all required lessons mastered; churned buyer = no purchase/learning event 90 days after last purchase; revenue = verified captured amount minus refunds). Every dashboard widget links to its definition.

### A5. Analytics & segmentation
- Read models (rq nightly + incremental): DAU/WAU/MAU, new/returning/dormant, enrollments, starts, completions, drop-off by lesson/card, mastery rates, review adherence, simulation starts/finishes/competency outcomes, certificates, revenue, refunds, promo usage, AI usage/cost.
- Dashboards (Recharts) with comparison periods and drill-down to lists; freshness timestamp on each widget.
- Course analytics: funnel, drop-off heatmap by lesson/card, hardest items, time per lesson, NPS/reviews.
- Segment builder: AND/OR conditions on enrollment, progress, mastery, last activity, purchases, spend, promo use, simulation level, language; preview count; saved segments; scheduled refresh.

### A6. Win-back & lifecycle (mandatory)
- Built-in segments: bought once then inactive 60/90 days; started course and stalled > 14 days; failed renewal; finished course, no next purchase in 30 days; high engagement free users.
- For each user/segment: why identified (rules shown), history, AI-suggested action (resume lesson, recommended next course/simulation, promo within margin limit, ask "what are you missing?" survey), AI draft message EN/AR.
- Campaign flow: draft → audience preview with exclusions/opt-outs/frequency caps → approval → send (Gmail/SES, rate-limited, idempotent) → tracking (delivery, return visit, purchase, redemption, revenue, uplift vs holdout group 10%).
- Consent and unsubscribe respected (legal app).

### A7. Reports & exports
Report builder: entity (courses, learners, simulations, orders, promos, certificates, AI usage), columns, filters, grouping, chart; save template; schedule (weekly/monthly) to email; export CSV/XLSX/PDF via P06 export controls. Prebuilt: Monthly Education Report, Course Health Report, Simulation Competency Report, Finance Report, Promo Report.

### Gate
Content Studio edits and publishes a lesson with quality checks; landing sections editable with no visual regression; promo code end-to-end with race-safety test; transaction center shows full timeline for a manual order; one win-back campaign runs with approval and tracking; one scheduled report delivered.

## PART B — THINK & EXTEND
1. Evaluate `listmonk` (AGPL) vs current Gmail/SES for campaigns; recommend (AGPL = separate service only, never vendored).
2. Evaluate self-hosted Metabase (AGPL, separate internal service) for ad-hoc analyst queries vs building more custom dashboards; read-only DB replica required.
3. Propose churn-risk scoring (start rules-based; model later) with explanation shown to admins.
4. Propose B2B seats (companies/universities buying licenses) data model, without building it now.
