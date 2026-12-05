# ADR-P07-002: Order reference E-YYYY-XXXXXXXX, forward only

Status: proposed

## Context
Pack decision A6 wants `E-YYYY-XXXXXXXX` (year, then a base32 body). The code sets `E-PAY-%08d` from the primary key in `Order.save()` and `E-REF-%08d` for refunds. `reference` is indexed, not unique. Sequential pk numbers show order volume to anyone who sees a receipt.

## Options
1. Rewrite old references. Breaks receipts, support notes and bank records.
2. New orders only, old rows untouched, unique partial index.
3. Keep the old format.

## Decision
Option 2 behind flag `ORDER_REF_V2` (default off). Body: 8 characters of Crockford base32 from `secrets`, retry on collision (at most 5 tries, then fail the save). Year is the UTC year of creation. Total length 15, within the common gateway order-id limits, but the bank limit is an owner input (pack 06 item 11) and must be confirmed. Add a unique constraint on `reference` where `reference != ""`. Existing `E-PAY-` values are unique already because they come from the pk. Refund references stay `E-REF-` in slice 1. Receipt numbers are a separate series (ADR-P07-006).

## Consequences
One migration (constraint, no data change). Both formats exist in the same table. Code that parses references must not assume the shape. Search accepts both.

## Rollback
Flag off. The constraint stays and is harmless.
