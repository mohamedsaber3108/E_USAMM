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
    AdminUserEntitlementsView,
    AdminUserGrantCancelView,
    AdminUserGrantView,
    AdminUserOverrideDetailView,
    AdminUserOverrideView,
)

from .views_history import AdminHistoryView, AdminVersionRestoreView

urlpatterns = [
    path("history/", AdminHistoryView.as_view(), name="pricing-admin-history"),
    path("packages/<slug:code>/versions/<int:version>/restore/", AdminVersionRestoreView.as_view(), name="pricing-admin-restore"),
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
    path("users/<int:user_id>/entitlements/", AdminUserEntitlementsView.as_view(), name="pricing-admin-user"),
    path("users/<int:user_id>/packages/", AdminUserGrantView.as_view(), name="pricing-admin-user-grant"),
    path("users/<int:user_id>/packages/<int:pk>/cancel/", AdminUserGrantCancelView.as_view(), name="pricing-admin-user-grant-cancel"),
    path("users/<int:user_id>/overrides/", AdminUserOverrideView.as_view(), name="pricing-admin-user-override"),
    path("users/<int:user_id>/overrides/<int:pk>/", AdminUserOverrideDetailView.as_view(), name="pricing-admin-user-override-detail"),
]
