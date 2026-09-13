from django.urls import path
from rest_framework.routers import DefaultRouter

from .views import (
    CheckoutView,
    OrderViewSet,
    payment_webhook,
    payment_providers,
)

router = DefaultRouter()
router.register(r"orders", OrderViewSet, basename="order")

urlpatterns = [
    path("checkout/", CheckoutView.as_view(), name="payments-checkout"),
    path("providers/", payment_providers, name="payments-providers"),
    path("webhook/<str:provider>/", payment_webhook, name="payments-webhook"),
]

urlpatterns += router.urls
