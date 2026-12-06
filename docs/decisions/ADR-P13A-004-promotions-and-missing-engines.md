# ADR-P13A-004: Seed promotions, student, referral and upgrade credit wait for their engines

Status: proposed (slice 1). Default taken, owner may change.

## Context
Pack P13A section 1.5 lists seed promotions: launch first month, annual discount, student, first purchase, referral, seasonal codes, win-back, upgrade credit. Section 2 step 1 says the seed inserts "every ... seed promotion". Pack 07 gives the promo engine (`PromoCode`, `PromoRedemption`) to P07.

Code facts:
- No `PromoCode` or `PromoRedemption` model on main. `P07-SLICE1-PLAN.md` plans them as T7, not merged.
- Only `bundles.BundlePromotion` and `PromotionRedemption` exist (percent or fixed, EGP, bundle type "all" at checkout).
- No student verification, referral or upgrade-credit model was found in `payments`, `bundles` or `billing` (absent).
- Win-back is P07 A6, not built.

## Options
1. Create promo tables in P13A. Duplicates P07 and breaks the ownership map.
2. Put the promo rows into `BundlePromotion`. That model is bundle-only.
3. The seed skips promo rows, prints what it skipped, and a later task adds them after P07 T7.

## Decision
Option 3.
- The data file keeps the promo rows, so the owner can review the numbers. The loader reports `skipped: promo engine not on main` for each.
- Student price: stored as `PackagePrice.is_student_price` rows (a price row, not a promo). Whether a user qualifies needs verification (OI-6) and is slice 2.
- Referral, upgrade credit and win-back: MISSING, listed as slice 2 with owners P07 and P13B.
- Annual discount is not a promo. It is the annual `PackagePrice` row (owner input).
- No stacking rule is written. Default from edge case 17 stays: best single discount wins (P07 owns the rule).

## Consequences
After the seed, no promotion exists. A learner sees none. A follow-up task, after P07 T7, loads the promo rows as drafts.

## Rollback
Nothing was written for promotions, so nothing to undo.
