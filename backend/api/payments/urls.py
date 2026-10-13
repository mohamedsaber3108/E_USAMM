from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    CheckoutView,
    OrderViewSet,
    RefundViewSet,
    payment_webhook,
    payment_providers,
)
from .admin_views import (
    FinanceOverviewView,
    FinanceTransactionsView,
    FinanceRefundsView,
    FinanceReconciliationView,
)

router = DefaultRouter()
router.register(r"orders", OrderViewSet, basename="order")
router.register(r"refunds", RefundViewSet, basename="refund")

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="payments-checkout"),
    path("providers/", payment_providers, name="payments-providers"),
    path("webhook/<str:provider>/", payment_webhook, name="payments-webhook"),
    # Admin Finance Control Center (staff + finance permissions)
    path("admin/finance/overview/", FinanceOverviewView.as_view(), name="finance-overview"),
    path("admin/finance/transactions/", FinanceTransactionsView.as_view(), name="finance-transactions"),
    path("admin/finance/refunds/", FinanceRefundsView.as_view(), name="finance-refunds"),
    path("admin/finance/reconciliation/", FinanceReconciliationView.as_view(), name="finance-reconciliation"),
]

urlpatterns += router.urls
