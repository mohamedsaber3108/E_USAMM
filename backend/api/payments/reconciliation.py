"""
ReconciliationService — match provider/bank records against internal Orders +
ledger, flag discrepancies for admin review.

Deterministic auto-match on provider_reference + amount. Everything else is
flagged, never silently "fixed". Resolution happens via admin action +
compensating ledger entries (not implemented here beyond flagging).
"""

from __future__ import annotations

import logging
from typing import List, Dict

from .models import Order, ReconciliationRecord

logger = logging.getLogger(__name__)


class ReconciliationService:
    @staticmethod
    def ingest(provider: str, rows: List[Dict]) -> Dict[str, int]:
        """
        Ingest normalized provider rows and match them to internal orders.

        Each row: {reference, amount_minor, currency, raw?}.
        `reference` is matched against Order.provider_reference first, then the
        human reference. Returns counts per outcome.
        """
        counts = {"matched": 0, "discrepancy": 0, "unmatched": 0}

        for row in rows:
            ref = (row.get("reference") or "").strip()
            amount_minor = int(row.get("amount_minor") or 0)
            currency = (row.get("currency") or "EGP").upper()

            order = None
            if ref:
                order = (
                    Order.objects.filter(provider_reference=ref).first()
                    or Order.objects.filter(reference=ref).first()
                )

            if order is None:
                status, kind = "unmatched", "missing_internal"
            elif order.amount_minor != amount_minor:
                status, kind = "discrepancy", "amount_mismatch"
            elif order.currency.upper() != currency:
                status, kind = "discrepancy", "currency_mismatch"
            else:
                status, kind = "matched", ""

            counts[status if status in counts else "discrepancy"] = (
                counts.get(status, 0) + 1
            )

            ReconciliationRecord.objects.create(
                provider=provider,
                provider_reference=ref,
                provider_amount_minor=amount_minor,
                currency=currency,
                order=order,
                status=status,
                discrepancy_kind=kind,
                raw=row.get("raw", row),
            )

        return counts
