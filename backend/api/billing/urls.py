"""P13C T8: admin pricing read API, mounted at /api/v1/pricing/admin/."""

from django.urls import path

from .views_admin import (
    AdminFeatureListView,
    AdminPackageCompareView,
    AdminPackageListView,
    AdminPackageVersionsView,
)

urlpatterns = [
    path("features/", AdminFeatureListView.as_view(), name="pricing-admin-features"),
    path("packages/", AdminPackageListView.as_view(), name="pricing-admin-packages"),
    path("packages/<slug:code>/versions/", AdminPackageVersionsView.as_view(), name="pricing-admin-versions"),
    path("packages/<slug:code>/compare/", AdminPackageCompareView.as_view(), name="pricing-admin-compare"),
]
