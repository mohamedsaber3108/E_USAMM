# ADR-P07-001: Promo engine next to the existing bundle promotion flow

Status: proposed (docs only, no code yet)

## Context
`bundles.BundlePromotion` and `bundles.PromotionRedemption` already work. `bundles/redemption.py` counts a use inside `Order.mark_paid` with one conditional UPDATE, blocks reuse per user, and gives the use back on full refund. Checkout already takes `promo_code`. The pack (A3, A5) wants a general `payments.PromoCode` and `payments.PromoRedemption` for courses, bundles, programs, plans and categories, with segments, minimum order, limits and stacking.

## Options
1. Replace the old flow. Risk: breaks live codes and the T-31 race tests.
2. Extend `BundlePromotion` with scope fields. Keeps one table but ties a payments rule to the bundles app.
3. Add the new models in `payments` and read old codes through an adapter. Old flow untouched.

## Decision
Option 3, behind flag `PROMO_ENGINE_V2` (default off). A code string is owned by one engine. The engine looks up `PromoCode` first, then `BundlePromotion` through the adapter. For a `BundlePromotion` code, quote and redeem call the existing functions. For a `PromoCode`, use `select_for_update` on the code row, a unique constraint (user, code) for per-user limit one, and a counter UPDATE with the limit in the WHERE clause. Counting stays at payment time inside `mark_paid`. A hold is a pending row that expires; it is not required for correctness. Stacking default: best single discount wins. 100% discount makes a free order with no gateway call. Discounts are computed in minor units with the existing `pricing.apply_discount` floor.

## Consequences
Two tables for two engines until a later ADR merges them. Reports must read both. Admin UI shows both lists. No data move. Needs a migration (two tables). Plan and category scope wait for P13B keys.

## Rollback
Turn the flag off. The old path runs. New tables stay unused.
