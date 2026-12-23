from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    CheckoutView,
    PromoPreviewView,
    OrderViewSet,
    RefundViewSet,
    payment_webhook,
    payment_providers,
    fx_currencies,
    fx_rates,
    fx_convert,
)
from .admin_views import (
    FinanceOverviewView,
    FinanceTransactionsView,
    FinanceRefundsView,
    FinanceReconciliationView,
)

from .admin_timeline import OrderTimelineView
from .admin_views_promo import PromoBatchView, PromoImpactView
from .admin_views_promo_codes import PromoCodeActionView, PromoCodeDetailView, PromoCodeListView
from .promo_attribution_views import PartnerLinkView, PartnerListView, PartnerReportView
from .funnel_views import FunnelEventView, FunnelReportView
from .partner_rewards_views import (
    AdminClaimsView,
    AdminCodesView,
    AdminOfferCancelView,
    AdminOffersView,
    ClaimRewardView,
    MyRewardsView,
)

router = DefaultRouter()
router.register(r"orders", OrderViewSet, basename="order")
router.register(r"refunds", RefundViewSet, basename="refund")

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="payments-checkout"),
    path("promo/preview/", PromoPreviewView.as_view(), name="payments-promo-preview"),
    path("providers/", payment_providers, name="payments-providers"),
    path("webhook/<str:provider>/", payment_webhook, name="payments-webhook"),
    # FX / display currency (display-only; EGP always settles)
    path("fx/currencies/", fx_currencies, name="fx-currencies"),
    path("fx/rates/", fx_rates, name="fx-rates"),
    path("fx/convert/", fx_convert, name="fx-convert"),
    # Admin Finance Control Center (staff + finance permissions)
    path("admin/finance/overview/", FinanceOverviewView.as_view(), name="finance-overview"),
    path("admin/finance/transactions/", FinanceTransactionsView.as_view(), name="finance-transactions"),
    path("admin/finance/refunds/", FinanceRefundsView.as_view(), name="finance-refunds"),
    path("admin/finance/reconciliation/", FinanceReconciliationView.as_view(), name="finance-reconciliation"),
    path("admin/finance/orders/<int:pk>/timeline/", OrderTimelineView.as_view(), name="finance-order-timeline"),
    path("funnel/", FunnelEventView.as_view(), name="payments-funnel-event"),
    path("admin/finance/funnel/", FunnelReportView.as_view(), name="finance-funnel"),
    path("partner-rewards/", MyRewardsView.as_view(), name="partner-rewards"),
    path("partner-rewards/<int:pk>/claim/", ClaimRewardView.as_view(), name="partner-rewards-claim"),
    path("admin/partner-rewards/claims/", AdminClaimsView.as_view(), name="partner-rewards-admin-claims"),
    path("admin/partner-rewards/offers/", AdminOffersView.as_view(), name="partner-rewards-admin-offers"),
    path("admin/partner-rewards/offers/<int:pk>/cancel/", AdminOfferCancelView.as_view(), name="partner-rewards-admin-offer-cancel"),
    path("admin/partner-rewards/codes/", AdminCodesView.as_view(), name="partner-rewards-admin-codes"),
    path("admin/promo/batch/", PromoBatchView.as_view(), name="promo-batch"),
    path("admin/promo/impact/", PromoImpactView.as_view(), name="promo-impact"),
    path("admin/promo/partners/", PartnerListView.as_view(), name="promo-partners"),
    path("admin/promo/partners/report/", PartnerReportView.as_view(), name="promo-partners-report"),
    path("admin/promo/partners/<int:pk>/link/", PartnerLinkView.as_view(), name="promo-partner-link"),
    path("admin/promo/codes/", PromoCodeListView.as_view(), name="promo-codes"),
    path("admin/promo/codes/<int:pk>/", PromoCodeDetailView.as_view(), name="promo-code-detail"),
    path("admin/promo/codes/<int:pk>/<str:action>/", PromoCodeActionView.as_view(), name="promo-code-action"),
]

urlpatterns += router.urls
