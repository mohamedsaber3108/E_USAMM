"""P13C T8: admin pricing read API, mounted at /api/v1/pricing/admin/."""

from django.urls import path

from .views_admin import (
    AdminApprovalDecideView,
    AdminVersionPublishView,
    AdminFeatureListView,
    AdminPackageCompareView,
    AdminPackageListView,
    AdminPackageVersionsView,
    AdminPackageCloneView,
    AdminFeatureDetailView,
    AdminVersionFeaturesView,
    AdminVersionPricesView,
)

urlpatterns = [
    path("features/", AdminFeatureListView.as_view(), name="pricing-admin-features"),
    path("features/<str:key>/", AdminFeatureDetailView.as_view(), name="pricing-admin-feature"),
    path("packages/<slug:code>/clone/", AdminPackageCloneView.as_view(), name="pricing-admin-clone"),
    path("packages/<slug:code>/versions/<int:version>/features/", AdminVersionFeaturesView.as_view(), name="pricing-admin-matrix"),
    path("packages/<slug:code>/versions/<int:version>/prices/", AdminVersionPricesView.as_view(), name="pricing-admin-prices"),
    path("packages/<slug:code>/versions/<int:version>/publish/", AdminVersionPublishView.as_view(), name="pricing-admin-publish"),
    path("approvals/<int:pk>/decide/", AdminApprovalDecideView.as_view(), name="pricing-admin-decide"),
    path("packages/", AdminPackageListView.as_view(), name="pricing-admin-packages"),
    path("packages/<slug:code>/versions/", AdminPackageVersionsView.as_view(), name="pricing-admin-versions"),
    path("packages/<slug:code>/compare/", AdminPackageCompareView.as_view(), name="pricing-admin-compare"),
]
