"""P13C T3: public pricing read API, mounted at /api/v1/pricing/packages/."""

from django.urls import path

from .views_public import PublicPackagesView

urlpatterns = [
    path("", PublicPackagesView.as_view(), name="pricing-public-packages"),
]
