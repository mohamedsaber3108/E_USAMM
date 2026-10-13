"""
Backfill the new money/reference fields on existing Orders and post opening
ledger entries for orders already marked paid. Idempotent + non-destructive.
"""

from django.conf import settings
from django.db import migrations


def backfill(apps, schema_editor):
    Order = apps.get_model("payments", "Order")
    LedgerEntry = apps.get_model("payments", "LedgerEntry")

    platform_code = getattr(settings, "PLATFORM_CODE", "E")
    base_currency = getattr(settings, "PLATFORM_BASE_CURRENCY", "EGP")

    def to_minor(amount, currency):
        # 2-decimal currencies (EGP/USD/SAR/AED). Decimal-safe via int rounding.
        from decimal import Decimal, ROUND_HALF_UP
        q = (Decimal(str(amount or 0))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        return int(q * 100)

    for order in Order.objects.all().iterator():
        changed = []
        if not order.platform_code:
            order.platform_code = platform_code
            changed.append("platform_code")
        minor = to_minor(order.amount, order.currency)
        if order.amount_minor != minor:
            order.amount_minor = minor
            changed.append("amount_minor")
        if not order.base_currency:
            order.base_currency = base_currency
            changed.append("base_currency")
        if order.currency == (order.base_currency or base_currency) and order.base_amount_minor != minor:
            order.base_amount_minor = minor
            changed.append("base_amount_minor")
        if not order.reference and order.pk:
            order.reference = f"{order.platform_code}-PAY-{order.pk:08d}"
            changed.append("reference")
        if changed:
            order.save(update_fields=changed + ["updated_at"])

        # Opening ledger entries for already-paid, non-free orders (idempotent).
        if order.status == "paid" and minor > 0:
            ref = order.reference or f"{order.platform_code}-PAY-{order.pk:08d}"
            if not LedgerEntry.objects.filter(transaction_ref=ref).exists():
                LedgerEntry.objects.create(
                    transaction_ref=ref, account="cash", debit_minor=minor, credit_minor=0,
                    currency=order.currency, platform_code=order.platform_code, order=order,
                    memo="Opening backfill — payment",
                )
                LedgerEntry.objects.create(
                    transaction_ref=ref, account="revenue", debit_minor=0, credit_minor=minor,
                    currency=order.currency, platform_code=order.platform_code, order=order,
                    memo="Opening backfill — payment",
                )


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [("payments", "0002_order_amount_minor_order_base_amount_minor_and_more")]

    operations = [migrations.RunPython(backfill, noop)]
