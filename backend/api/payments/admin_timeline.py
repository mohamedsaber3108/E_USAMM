"""Transaction center API (P07 T3): order timeline and extra order filters.

Read-only. Staff with the view-payments permission. Webhook rows are shown
without payload (only ids, hash and flags), so nothing sensitive is returned.
"""

from django.utils.dateparse import parse_date
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import LedgerEntry, Order
from .permissions import CanViewPayments


def apply_order_filters(qs, params):
    """Extra filters for the order list. Bad dates are ignored, never a 500."""
    d_from = parse_date(params.get("date_from") or "")
    d_to = parse_date(params.get("date_to") or "")
    if d_from:
        qs = qs.filter(created_at__date__gte=d_from)
    if d_to:
        qs = qs.filter(created_at__date__lte=d_to)
    if params.get("course"):
        qs = qs.filter(course_id=params["course"]) if params["course"].isdigit() else qs.none()
    if params.get("bundle"):
        qs = qs.filter(bundle_id=params["bundle"]) if params["bundle"].isdigit() else qs.none()
    if params.get("promo"):
        qs = qs.filter(promo_redemption__promo__code__iexact=params["promo"].strip())
    if params.get("gateway_ref"):
        qs = qs.filter(provider_reference__icontains=params["gateway_ref"].strip())
    if params.get("transaction_id"):
        qs = qs.filter(transactions__provider_txn_id=params["transaction_id"].strip()).distinct()
    return qs


class OrderTimelineView(APIView):
    """GET /api/v1/payments/admin/finance/orders/<id>/timeline/"""

    permission_classes = [CanViewPayments]

    def get(self, request, pk):
        try:
            order = (
                Order.objects.select_related("user", "course", "bundle")
                .prefetch_related("transactions", "webhook_events", "refunds")
                .get(pk=pk)
            )
        except Order.DoesNotExist:
            return Response({"detail": "Order not found."}, status=404)

        events = [{"at": order.created_at, "kind": "order_created", "status": order.status}]
        if order.paid_at:
            events.append({"at": order.paid_at, "kind": "order_paid"})
        transactions = list(order.transactions.all())
        for t in transactions:
            events.append({"at": t.created_at, "kind": "transaction", "status": t.status,
                           "id": t.provider_txn_id})
        webhooks = list(order.webhook_events.all())
        for w in webhooks:
            events.append({"at": w.created_at, "kind": "webhook", "status": "processed" if w.processed else "pending",
                           "id": w.event_id})
        refunds = list(order.refunds.all())
        for r in refunds:
            events.append({"at": r.created_at, "kind": "refund", "status": r.status, "id": r.reference})
        events.sort(key=lambda e: e["at"])

        ledger = LedgerEntry.objects.filter(order=order).order_by("created_at")
        return Response({
            # Four ids kept apart: internal pk, order reference, gateway reference, transaction ids.
            "order": {
                "id": order.id,
                "reference": order.reference,
                "gateway_reference": order.provider_reference,
                "transaction_ids": [t.provider_txn_id for t in transactions],
                "status": order.status,
                "provider": order.provider,
                "amount_minor": order.amount_minor,
                "currency": order.currency,
                "user_email": order.user.email if order.user_id else None,
            },
            "timeline": events,
            "ledger": [
                {"ref": e.transaction_ref, "account": e.account, "debit_minor": e.debit_minor,
                 "credit_minor": e.credit_minor, "memo": e.memo, "created_at": e.created_at}
                for e in ledger
            ],
            "webhooks": [
                {"event_id": w.event_id, "provider": w.provider, "signature_valid": w.signature_valid,
                 "processed": w.processed, "payload_hash": w.payload_hash, "created_at": w.created_at}
                for w in webhooks
            ],
            "reconciliation": self._reconciliation(order),
            "refunds": [
                {"id": r.id, "reference": r.reference, "status": r.status, "amount_minor": r.amount_minor,
                 "reason": r.reason, "created_at": r.created_at}
                for r in refunds
            ],
        })

    @staticmethod
    def _reconciliation(order):
        from .models import ReconciliationRecord
        return [
            {"id": r.id, "status": r.status, "discrepancy_kind": r.discrepancy_kind,
             "provider_amount_minor": r.provider_amount_minor}
            for r in ReconciliationRecord.objects.filter(order=order).order_by("-created_at")[:50]
        ]
