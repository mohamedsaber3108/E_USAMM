# Platform Code — E vs C: Safe Configuration & Migration Proposal

Status: **PROPOSAL / AWAITING OWNER DECISION.** No rename executed. This document
describes how the platform letter works today and the safe options for changing
it. Do **not** run a bulk rewrite of historical references.

Date: 2026-09-03
Decision owner: platform owner (business/branding call).

## 1. What the platform code is

A single-letter namespace prefix on human-readable commerce references
(receipts, support, admin). Example references: `E-PAY-00000001` (order),
`E-REF-00000001` (refund). The letter is **cosmetic/branding** — it is NOT a
primary key and nothing joins on it. The real identity of every row is its
integer DB primary key.

- Setting: `PLATFORM_CODE = os.getenv("PLATFORM_CODE", "E")` in
  `backend/config/settings/base.py` (env-overridable, default `"E"`).
- Spec note already in that file: `'C' = Career`; `'E'` is the current default
  "until the owner confirms."

## 2. How it is used today (verified in code)

| Model | Field | How the reference is built | Reads live setting or stored? |
|-------|-------|----------------------------|-------------------------------|
| `Order` | `platform_code` (CharField, default `"E"`, stored) + `reference` | `save()` snapshots `platform_code` from `settings.PLATFORM_CODE` on first save, then `reference = f"{self.platform_code}-PAY-{pk:08d}"` | **Stored** — uses the row's own snapshot |
| `Refund` | `reference` only (no `platform_code` field) | `save()` reads **live** `settings.PLATFORM_CODE` at creation: `reference = f"{code}-REF-{pk:08d}"` | **Live setting at create time** |
| `LedgerEntry` | `platform_code` (CharField, default `"E"`, stored) | snapshot; used for per-platform ledger balance indexing | **Stored** |

Key properties:
- References are generated **once**, at row creation, and then never change.
- `Order` and `LedgerEntry` snapshot the code onto the row (historical rows are
  immutable even if the setting later changes).
- `Refund` has **no** stored `platform_code` field; it derives the prefix from
  the live setting at creation. (Minor asymmetry — see §5.)

## 3. The core principle (non-negotiable)

**Historical references are immutable.** `E-PAY-00000042` printed on a receipt,
emailed to a customer, or recorded in the bank's/provider's system must keep
reading `E-PAY-00000042` forever. Changing the letter must affect **only
references generated after the switch**. We therefore never UPDATE existing
`reference` / `platform_code` values in a bulk rename.

## 4. Recommended approach — Option A: config flip, forward-only (RECOMMENDED)

Because the code already snapshots `platform_code` per row and already reads the
setting from an env var, switching the letter for **new** references needs **no
code change and no data migration**:

1. Owner confirms the final letter (e.g. `C`).
2. Set `PLATFORM_CODE=C` in the production environment (env / Secrets Manager /
   deploy config) — see `BANK_OF_ALEXANDRIA_REQUIRED_INPUTS.md` env section.
3. Restart the backend. From that moment:
   - new `Order` rows snapshot `platform_code="C"` → `C-PAY-...`
   - new `Refund` rows → `C-REF-...`
   - new `LedgerEntry` rows → `platform_code="C"`
   - every pre-existing row keeps its `E-...` reference untouched.

Result: a clean cutover with mixed historical (`E-`) and new (`C-`) references,
which is correct and expected. No destructive action, fully reversible (flip the
env var back).

**This is the recommended path.** It honors the immutability principle for free.

### Operational notes for Option A
- Document the cutover date so support knows `E-` = pre-cutover, `C-` = post.
- Admin finance search already matches on `reference__icontains`, so both
  prefixes remain searchable with no change.
- If the owner wants receipts/UI to show a friendly brand name regardless of the
  letter, that is a display-layer label, independent of this code.

## 5. Optional hardening (only if the owner wants Refund parity)

`Refund` reads the live setting instead of snapshotting. Today that is still
immutable *in effect* (reference is set once at creation and never recomputed),
so Option A is safe for refunds too. But for consistency and audit clarity, a
**forward-only, non-destructive** schema change could add a stored
`platform_code` to `Refund`, mirroring `Order`:

- Add `Refund.platform_code = CharField(max_length=4, default="E", db_index=True)`.
- Data migration backfills existing rows by parsing the first segment of their
  existing `reference` (e.g. `E-REF-...` → `"E"`), falling back to `"E"` — this
  does NOT change any `reference` string, only records the letter that was
  already baked into it.
- `save()` snapshots from the live setting into the field, then builds the
  reference from the field (same pattern as `Order`).

This is **optional** and should only be done if the owner explicitly wants
Refund to match Order's snapshot model. It is additive (new nullable-safe column
with default), reversible, and touches no existing `reference` value.

## 6. What NOT to do (explicitly rejected)

- ❌ Bulk `UPDATE payments_order SET reference = REPLACE(reference,'E-','C-')` —
  rewrites history, breaks receipts/bank records, non-reversible in practice.
- ❌ Editing already-applied migrations to change defaults.
- ❌ Changing `Order.platform_code` default in a way that retroactively alters
  existing rows.
- ❌ Silently flipping the letter without recording the cutover date.

## 7. Decision checklist for the owner

- [ ] Confirm the final platform letter (`E` keep, or `C`, or other). **REQUIRES
      OWNER DECISION.**
- [ ] If changing: approve Option A (env flip, forward-only). Set the cutover
      date.
- [ ] Decide whether to also apply §5 Refund `platform_code` parity (optional).
- [ ] Confirm whether any external system (bank, invoices, email templates)
      hardcodes `E-` and must be told to expect mixed prefixes after cutover.

## 8. Verification note

This proposal is based on a direct read of `backend/config/settings/base.py` and
`backend/api/payments/models.py` (Order/Refund/LedgerEntry `save()` logic). No
code or data was changed by writing this document.
