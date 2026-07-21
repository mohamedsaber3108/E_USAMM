from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CourseViewSet,
    CourseCategoryViewSet,
    CardActionView,
    MyEnrollmentsView,
    MyProgressView,
    ReviewCreateView,
    CertificateViewSet,
    CertificateVerificationView,
    DomainViewSet,
    DomainsWithCategoriesView,
    CourseRequestProgressView,
    rss_feed,
    course_json_ld,
)
from .views_bundle import (
    LandingBundlesView,
    BundleListView,
    BundleDetailView,
    BundleEnrollView,
    MyBundlesView,
    CourseRequestCreateView,
    MyRequestsView,
)
from .views_ai_generator import (
    AIGenerateCourseView,
    AIBulkGenerateCoursesView,
)
from .views_pricing import CoursePricingViewSet, BundlePricingViewSet, BulkPricingUpdateView

router = DefaultRouter()
router.register(r"courses", CourseViewSet, basename="course")
router.register(r"categories", CourseCategoryViewSet, basename="category")
router.register(r"certificates", CertificateViewSet, basename="certificate")
router.register(r"domains", DomainViewSet, basename="domain")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "cards/<int:card_id>/<str:action_type>/",
        CardActionView.as_view(),
        name="card-action",
    ),
    path("enrollments/my-courses/", MyEnrollmentsView.as_view(), name="my-enrollments"),
    path("domains/with-categories/", DomainsWithCategoriesView.as_view(), name="domains-with-categories"),
    path("bundles/landing/", LandingBundlesView.as_view(), name="landing-bundles"),
    path("bundles/", BundleListView.as_view(), name="bundle-list"),
    path("bundles/my-bundles/", MyBundlesView.as_view(), name="my-bundles"),
    path("bundles/<int:pk>/", BundleDetailView.as_view(), name="bundle-detail"),
    path("bundles/<int:pk>/enroll/", BundleEnrollView.as_view(), name="bundle-enroll"),
    path("requests/", CourseRequestCreateView.as_view(), name="course-request-create"),
    path("requests/mine/", MyRequestsView.as_view(), name="my-requests"),
    path("my-progress/", MyProgressView.as_view(), name="my-progress"),
    path("reviews/", ReviewCreateView.as_view(), name="create-review"),
    path(
        "certificates/verify/<str:verification_code>/",
        CertificateVerificationView.as_view(),
        name="verify-certificate",
    ),
    path(
        "course-requests/<int:id>/progress/",
        CourseRequestProgressView.as_view(),
        name="course-request-progress",
    ),
    # SEO endpoints
    path("courses/feed/", rss_feed, name="rss-feed"),
    path("courses/<str:slug>/json-ld/", course_json_ld, name="course-json-ld"),
    # Admin AI generation endpoints
    path("courses/generate-ai/", AIGenerateCourseView.as_view(), name="ai-generate-course"),
    path("courses/generate-ai/bulk/", AIBulkGenerateCoursesView.as_view(), name="ai-bulk-generate"),
]

# Pricing endpoints
urlpatterns += [
    path("pricing/courses/", CoursePricingViewSet.as_view({'get': 'list'}), name="course-pricing-list"),
    path("pricing/bundles/", BundlePricingViewSet.as_view({'get': 'list'}), name="bundle-pricing-list"),
    path("pricing/bulk-update/", BulkPricingUpdateView.as_view(), name="bulk-pricing-update"),
]
