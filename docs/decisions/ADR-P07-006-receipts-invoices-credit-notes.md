# ADR-P07-006: Receipt numbers and credit notes

Status: proposed. Legal wording and VAT split are owner/accountant inputs.

## Context
No receipt or invoice model exists. Pack A4b and edge case 39 want numbered receipts in an `E-` series per year, never reused, with corrections only by credit note. Edge case 21 (VAT) is open.

## Decision
1. New table `payments.Receipt`: order (OneToOne for a payment receipt), `number` (unique), `kind` (`receipt` or `credit_note`), `issued_at`, `amount_minor`, `currency`, optional `refund` FK and `reverses` self FK. Rows are never edited or deleted (save refuses an update).
2. Number format `E-R-YYYY-NNNNNN` for receipts and `E-CN-YYYY-NNNNNN` for credit notes. Counter per year and kind in a small `ReceiptCounter` row locked with `select_for_update`. Numbers come only from that row, so gaps appear only if a transaction rolls back, and then the number is not reused because the counter row rolls back with it.
3. A receipt is issued when the order is verified paid. Free orders get no receipt in slice 1 (owner may change).
4. A completed refund issues a credit note linked to the receipt. Old receipts are never changed.
5. PDF reuses the certificate PDF stack later. Text is bilingual and comes from the owner; this plan writes no legal wording. Amounts stay VAT-inclusive display until the accountant gives the split.

## Consequences
One migration. The `E-R-` series is separate from order references (ADR-P07-002), so a receipt number does not show order volume.

## Rollback
Stop issuing; the table is unused.
