"""
Receipt numbers and credit notes (ADR-P07-006).

Receipt number:     <PLATFORM_CODE>-R-YYYY-NNNNNN   (one per paid order)
Credit note number: <PLATFORM_CODE>-CN-YYYY-NNNNNN  (one per completed refund)

Each kind has its own counter per year, kept in ReceiptCounter and locked with
select_for_update. The counter only goes up, so a number is not reused even if
a Receipt row is removed by hand. Everything is behind RECEIPTS_ENABLED
(default off: no rows are written). No PDF.
"""
import logging

from django.conf import settings
from django.db import IntegrityError, transaction
from django.utils import timezone

from .models import Receipt, ReceiptCounter

logger = logging.getLogger(__name__)

_PREFIX = {"receipt": "R", "credit_note": "CN"}


def enabled() -> bool:
    return bool(getattr(settings, "RECEIPTS_ENABLED", False))


def _next_seq(kind: str, year: int) -> int:
    """Lock this (kind, year) counter row and return the next number. Call inside atomic()."""
    try:
        with transaction.atomic():
            ReceiptCounter.objects.get_or_create(kind=kind, year=year)
    except IntegrityError:  # another request created it first
        pass
    row = ReceiptCounter.objects.select_for_update().get(kind=kind, year=year)
    row.last_seq += 1
    row.save(update_fields=["last_seq"])
    return row.last_seq


def format_number(kind: str, year: int, seq: int) -> str:
    code = getattr(settings, "PLATFORM_CODE", "E")
    return f"{code}-{_PREFIX[kind]}-{year}-{seq:06d}"


def issue_receipt(order, when=None):
    """Issue the receipt for a paid order. Returns the Receipt, or None when the flag is off."""
    if not enabled():
        return None
    when = when or timezone.now()
    with transaction.atomic():
        existing = Receipt.objects.filter(order=order, kind="receipt").first()
        if existing:
            return existing
        seq = _next_seq("receipt", when.year)
        created = Receipt.objects.create(
            number=format_number("receipt", when.year, seq), kind="receipt",
            year=when.year, seq=seq, order=order,
            amount_minor=order.amount_minor, currency=order.currency, issued_at=when,
        )
        from .funnel import record as funnel_record
        funnel_record("receipt_issued", order.user, order=order)  # no-op while the funnel flag is off
        return created


def issue_credit_note(refund, when=None):
    """
    Issue a credit note for a completed refund, linked to the order's receipt.
    Returns None when the flag is off or the order has no receipt (it was paid
    while the flag was off); that case is logged, not invented.
    """
    if not enabled():
        return None
    when = when or timezone.now()
    with transaction.atomic():
        existing = Receipt.objects.filter(refund=refund, kind="credit_note").first()
        if existing:
            return existing
        original = Receipt.objects.filter(order=refund.order, kind="receipt").first()
        if original is None:
            logger.warning("refund %s has no receipt to credit (order %s)", refund.pk, refund.order_id)
            return None
        seq = _next_seq("credit_note", when.year)
        return Receipt.objects.create(
            number=format_number("credit_note", when.year, seq), kind="credit_note",
            year=when.year, seq=seq, order=refund.order, refund=refund, original=original,
            amount_minor=refund.amount_minor, currency=refund.currency, issued_at=when,
        )
