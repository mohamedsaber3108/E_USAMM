"""
Admin Finance Control Center API — real aggregates (no fake analytics).

All endpoints require staff + the appropriate finance permission (see
permissions.py). Numbers are computed from Order / Refund / LedgerEntry.
"""

from django.db.models import Sum, Count, Q
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import generics

from .models import Order, Refund, LedgerEntry, ReconciliationRecord, WebhookEvent
from .serializers import OrderSerializer, RefundSerializer
from .permissions import CanViewPayments, CanManageReconciliation
from .ledger import LedgerService
from .gateways import available_providers
from .audit_helpers import record_finance_action
from .admin_timeline import apply_order_filters


class FinanceOverviewView(APIView):
    """GET /api/v1/payments/admin/finance/overview/ — headline finance metrics."""

    permission_classes = [CanViewPayments]

    def get(self, request):
        paid = Order.objects.filter(status__in=["paid", "partially_refunded", "refunded"])
        gross_minor = paid.aggregate(s=Sum("amount_minor"))["s"] or 0
        refunded_minor = (
            Refund.objects.filter(status="completed").aggregate(s=Sum("amount_minor"))["s"] or 0
        )

        status_counts = dict(
            Order.objects.values_list("status").annotate(c=Count("id"))
        )

        # Revenue by currency (base-reportable).
        by_currency = list(
            paid.values("currency").annotate(gross_minor=Sum("amount_minor"), count=Count("id"))
        )
        # Revenue by provider.
        by_provider = list(
            paid.values("provider").annotate(gross_minor=Sum("amount_minor"), count=Count("id"))
        )

        recon_open = ReconciliationRecord.objects.filter(
            status__in=["unmatched", "discrepancy"]
        ).count()
        webhook_failures = WebhookEvent.objects.filter(processed=False).count()

        return Response({
            "gross_minor": gross_minor,
            "refunded_minor": refunded_minor,
            "net_minor": gross_minor - refunded_minor,
            "orders_total": Order.objects.count(),
            "orders_paid": paid.count(),
            "orders_failed": status_counts.get("failed", 0),
            "refunds_total": Refund.objects.count(),
            "refunds_pending": Refund.objects.filter(status="requested").count(),
            "status_counts": status_counts,
            "by_currency": by_currency,
            "by_provider": by_provider,
            "reconciliation_open": recon_open,
            "webhook_unprocessed": webhook_failures,
            "ledger": {
                "cash": LedgerService.balance("cash"),
                "revenue": LedgerService.balance("revenue"),
                "refunds": LedgerService.balance("refunds"),
            },
            "providers_available": available_providers(),
        })


class FinanceTransactionsView(generics.ListAPIView):
    """GET .../admin/finance/transactions/ — all orders, filterable."""

    serializer_class = OrderSerializer
    permission_classes = [CanViewPayments]

    def get_queryset(self):
        qs = Order.objects.all().prefetch_related("transactions").order_by("-created_at")
        p = self.request.query_params
        if p.get("status"):
            qs = qs.filter(status=p["status"])
        if p.get("provider"):
            qs = qs.filter(provider=p["provider"])
        if p.get("currency"):
            qs = qs.filter(currency=p["currency"].upper())
        if p.get("search"):
            s = p["search"]
            qs = qs.filter(Q(reference__icontains=s) | Q(user__email__icontains=s) | Q(provider_reference__icontains=s))
        return apply_order_filters(qs, p)


class FinanceRefundsView(generics.ListAPIView):
    """GET .../admin/finance/refunds/ — all refunds, filterable."""

    serializer_class = RefundSerializer
    permission_classes = [CanViewPayments]

    def get_queryset(self):
        qs = Refund.objects.select_related("order").order_by("-created_at")
        status_ = self.request.query_params.get("status")
        if status_:
            qs = qs.filter(status=status_)
        return qs


class FinanceReconciliationView(generics.ListAPIView):
    """GET .../admin/finance/reconciliation/ — reconciliation records."""

    permission_classes = [CanManageReconciliation]

    def get(self, request):
        qs = ReconciliationRecord.objects.order_by("-created_at")
        status_ = request.query_params.get("status")
        if status_:
            qs = qs.filter(status=status_)
        record_finance_action(
            request, "reconciliation_view", "payments.ReconciliationRecord", None,
            changes={"status_filter": status_ or ""},
        )
        data = [
            {
                "id": r.id, "provider": r.provider, "provider_reference": r.provider_reference,
                "provider_amount_minor": r.provider_amount_minor, "currency": r.currency,
                "status": r.status, "discrepancy_kind": r.discrepancy_kind,
                "order_reference": r.order.reference if r.order_id else None,
                "created_at": r.created_at,
            }
            for r in qs[:200]
        ]
        return Response({"results": data, "count": qs.count()})
