"""
LedgerService — the single facade through which all financial postings flow.

Why a facade: the architecture lock chose a lightweight in-DB double-entry
ledger over Blnk/Formance (infra overhead > current need), but the decision is
REVERSIBLE. All callers go through LedgerService; swapping to an external
ledger later means reimplementing this class, not touching payment/refund code.

Invariant: every posting is balanced — total debits == total credits — enforced
here before any row is written. Entries are immutable; corrections are new
reversing postings (see `reverse`).
"""

from __future__ import annotations

import logging
from typing import List, Tuple

from django.db import transaction

from .models import LedgerEntry

logger = logging.getLogger(__name__)


class LedgerError(ValueError):
    pass


class LedgerService:
    @staticmethod
    @transaction.atomic
    def post(transaction_ref: str, lines: List[Tuple[str, int, int]], *,
             currency: str = "EGP", platform_code: str = "E",
             order=None, memo: str = "", reverses_ref: str = "") -> List[LedgerEntry]:
        """
        Post a balanced set of double-entry lines.

        lines: list of (account, debit_minor, credit_minor).
        Idempotent per transaction_ref: if entries already exist for this ref
        (and it is not an explicit reversal), returns the existing ones.
        """
        if not reverses_ref:
            existing = list(LedgerEntry.objects.filter(transaction_ref=transaction_ref))
            if existing:
                return existing

        total_debit = sum(d for _, d, _ in lines)
        total_credit = sum(c for _, _, c in lines)
        if total_debit != total_credit:
            raise LedgerError(
                f"Unbalanced ledger posting {transaction_ref}: "
                f"debits={total_debit} credits={total_credit}"
            )
        if total_debit == 0:
            raise LedgerError(f"Empty ledger posting {transaction_ref}")

        created = []
        for account, debit, credit in lines:
            created.append(LedgerEntry.objects.create(
                transaction_ref=transaction_ref,
                account=account,
                debit_minor=debit,
                credit_minor=credit,
                currency=currency,
                platform_code=platform_code,
                order=order,
                memo=memo,
                reverses_ref=reverses_ref,
            ))
        return created

    @staticmethod
    def record_payment(order) -> None:
        """
        Post the ledger lines for a captured payment.
        DR cash (money received), CR revenue (earned).
        Idempotent via transaction_ref = order reference.
        """
        if order.amount_minor <= 0:
            return  # free order — no money movement to record
        ref = order.reference or f"{order.platform_code}-PAY-{order.pk:08d}"
        try:
            LedgerService.post(
                transaction_ref=ref,
                lines=[
                    ("cash", order.amount_minor, 0),
                    ("revenue", 0, order.amount_minor),
                ],
                currency=order.currency,
                platform_code=order.platform_code,
                order=order,
                memo=f"Payment for {order.item_label}",
            )
        except Exception as e:  # never let ledger posting break settlement
            logger.error("Ledger record_payment failed for order %s: %s", order.pk, e)

    @staticmethod
    def record_refund(order, amount_minor: int, refund_ref: str) -> None:
        """
        Post reversing lines for a refund (full or partial).
        DR refunds (expense/contra-revenue), CR cash (money returned).
        """
        if amount_minor <= 0:
            return
        pay_ref = order.reference or f"{order.platform_code}-PAY-{order.pk:08d}"
        try:
            LedgerService.post(
                transaction_ref=refund_ref,
                lines=[
                    ("refunds", amount_minor, 0),
                    ("cash", 0, amount_minor),
                ],
                currency=order.currency,
                platform_code=order.platform_code,
                order=order,
                memo=f"Refund for {order.item_label}",
                reverses_ref=pay_ref,
            )
        except Exception as e:
            logger.error("Ledger record_refund failed for order %s: %s", order.pk, e)

    @staticmethod
    def balance(account: str, platform_code: str | None = None) -> int:
        """Derived balance (debits - credits) in minor units for an account."""
        from django.db.models import Sum, F
        qs = LedgerEntry.objects.filter(account=account)
        if platform_code:
            qs = qs.filter(platform_code=platform_code)
        agg = qs.aggregate(
            d=Sum("debit_minor"), c=Sum("credit_minor")
        )
        return (agg["d"] or 0) - (agg["c"] or 0)
