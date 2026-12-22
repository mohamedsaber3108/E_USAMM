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
    AdminCertificateViewSet,
    AdminCertificateTemplateViewSet,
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
    AdminCourseBundleViewSet,
)
from .views_ai_generator import (
    AIGenerateCourseView,
    AIBulkGenerateCoursesView,
)
from .views_pricing import CoursePricingViewSet, BundlePricingViewSet, BulkPricingUpdateView
from .views_pricing_admin import (
    AdminPricingCourseListView,
    AdminPricingCourseDetailView,
    AdminPricingBulkView,
    AdminPricingSummaryView,
    AdminPricingRatesView,
    AdminPricingRateUpdateView,
    AdminPricingRateSyncView,
    AdminPricingSettingsView,
    AdminPromoFieldOverrideView,
    AdminPriceChangeListView,
)
from .views_career_api import CareerCourseListView, CareerEnrollmentLookupView
from .views_assessment import (
    AssessmentDetailView,
    AssessmentStartView,
    AssessmentSubmitView,
    AssessmentResultsView,
    AssessmentGenerateView,
)

from .views_journey import (
    JourneyOutlineView, JourneyNextView, JourneyAttemptView, JourneyCardView, JourneyBeatCompleteView,
    JourneyMapView,
)
from .views_hints import JourneyHintView
from .views_h5p import AdminH5PListUploadView, AdminH5PReviewView, H5PSignedUrlView
from .views_ink import AdminInkStoryListImportView, AdminInkStoryPublishView, InkStoryReadView
from .views_mastery_check import MasteryCheckView, MasteryCheckStartView, MasteryCheckSubmitView
from .views_learning_mode import AdminCourseLearningModeView, AdminCourseListView, AdminCourseStatusView

router = DefaultRouter()
router.register(r"courses", CourseViewSet, basename="course")
router.register(r"categories", CourseCategoryViewSet, basename="category")
router.register(r"certificates", CertificateViewSet, basename="certificate")
router.register(r"domains", DomainViewSet, basename="domain")
router.register(r"admin/course-bundles", AdminCourseBundleViewSet, basename="admin-course-bundle")
router.register(r"admin/certificates", AdminCertificateViewSet, basename="admin-certificate")
router.register(r"admin/certificate-templates", AdminCertificateTemplateViewSet, basename="admin-certificate-template")

urlpatterns = [
    path("admin/courses/", AdminCourseListView.as_view(), name="admin-course-list"),
    path("admin/courses/<int:pk>/status/", AdminCourseStatusView.as_view(), name="admin-course-status"),
    path("admin/courses/<int:pk>/learning-mode/", AdminCourseLearningModeView.as_view(), name="admin-course-learning-mode"),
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
    path("pricing/courses/<int:pk>/update_pricing/", CoursePricingViewSet.as_view({'patch': 'update_pricing'}), name="course-pricing-update"),
    path("pricing/bundles/", BundlePricingViewSet.as_view({'get': 'list'}), name="bundle-pricing-list"),
    path("pricing/bundles/<int:pk>/update_pricing/", BundlePricingViewSet.as_view({'patch': 'update_pricing'}), name="bundle-pricing-update"),
    path("pricing/bulk-update/", BulkPricingUpdateView.as_view(), name="bulk-pricing-update"),
    # Admin pricing dashboard (validated, RBAC-gated, audited)
    path("pricing/admin/courses/", AdminPricingCourseListView.as_view(), name="admin-pricing-courses"),
    path("pricing/admin/courses/<int:pk>/", AdminPricingCourseDetailView.as_view(), name="admin-pricing-course"),
    path("pricing/admin/bulk/", AdminPricingBulkView.as_view(), name="admin-pricing-bulk"),
    path("pricing/admin/summary/", AdminPricingSummaryView.as_view(), name="admin-pricing-summary"),
    path("pricing/admin/rates/", AdminPricingRatesView.as_view(), name="admin-pricing-rates"),
    path("pricing/admin/rates/sync/", AdminPricingRateSyncView.as_view(), name="admin-pricing-rate-sync"),
    path("pricing/admin/rates/<str:code>/", AdminPricingRateUpdateView.as_view(), name="admin-pricing-rate"),
    path("pricing/admin/settings/", AdminPricingSettingsView.as_view(), name="admin-pricing-settings"),
    path("pricing/admin/promo-field/", AdminPromoFieldOverrideView.as_view(), name="admin-pricing-promo-field"),
    path("pricing/admin/price-changes/", AdminPriceChangeListView.as_view(), name="admin-pricing-price-changes"),
]

# Career service API (T-15): read-only, service key, rate limited
urlpatterns += [
    path("career-api/courses/", CareerCourseListView.as_view(), name="career-api-courses"),
    path("career-api/enrollments/", CareerEnrollmentLookupView.as_view(), name="career-api-enrollments"),
]

# Assessment endpoints
urlpatterns += [
    path("courses/<slug:slug>/assessment/", AssessmentDetailView.as_view(), name="assessment-detail"),
    path("courses/<slug:slug>/assessment/start/", AssessmentStartView.as_view(), name="assessment-start"),
    path("courses/<slug:slug>/assessment/submit/", AssessmentSubmitView.as_view(), name="assessment-submit"),
    path("courses/<slug:slug>/assessment/results/", AssessmentResultsView.as_view(), name="assessment-results"),
    path("courses/<slug:slug>/assessment/generate/", AssessmentGenerateView.as_view(), name="assessment-generate"),
]

# Learning journey (P01). Return 404 unless JOURNEY_V2_ENABLED and the course is v2.
urlpatterns += [
    path("courses/<slug:slug>/journey/outline/", JourneyOutlineView.as_view(), name="journey-outline"),
    path("courses/<slug:slug>/journey/map/", JourneyMapView.as_view(), name="journey-map"),
    path("courses/<slug:slug>/journey/next/", JourneyNextView.as_view(), name="journey-next"),
    path("courses/<slug:slug>/journey/card/<int:card_id>/", JourneyCardView.as_view(), name="journey-card"),
    path("courses/<slug:slug>/journey/modules/<int:module_id>/mastery-check/", MasteryCheckView.as_view(), name="mastery-check"),
    path("courses/<slug:slug>/journey/modules/<int:module_id>/mastery-check/start/", MasteryCheckStartView.as_view(), name="mastery-check-start"),
    path("courses/<slug:slug>/journey/modules/<int:module_id>/mastery-check/<int:check_id>/submit/", MasteryCheckSubmitView.as_view(), name="mastery-check-submit"),
    path("courses/<slug:slug>/journey/card/<int:card_id>/attempt/", JourneyAttemptView.as_view(), name="journey-attempt"),
    path("courses/<slug:slug>/journey/card/<int:card_id>/hint/", JourneyHintView.as_view(), name="journey-hint"),
    # P27-08a: H5P packages. Return 404 unless H5P_EMBED_ENABLED (checked after auth).
    path("admin/courses/<int:pk>/h5p/", AdminH5PListUploadView.as_view(), name="admin-h5p-list"),
    path("admin/h5p/<int:pk>/approve/", AdminH5PReviewView.as_view(action="approve"), name="admin-h5p-approve"),
    path("admin/h5p/<int:pk>/reject/", AdminH5PReviewView.as_view(action="reject"), name="admin-h5p-reject"),
    path("courses/<slug:slug>/h5p/<int:pk>/url/", H5PSignedUrlView.as_view(), name="h5p-signed-url"),
    # P27-09: ink stories. Return 404 unless INK_STORY_ENABLED (checked after auth).
    path("admin/ink-stories/", AdminInkStoryListImportView.as_view(), name="admin-ink-list"),
    path("admin/ink-stories/<int:pk>/publish/", AdminInkStoryPublishView.as_view(), name="admin-ink-publish"),
    path("ink-stories/<int:pk>/", InkStoryReadView.as_view(), name="ink-story-read"),
    path(
        "courses/<slug:slug>/journey/card/<int:card_id>/beats/<int:beat_index>/complete/",
        JourneyBeatCompleteView.as_view(),
        name="journey-beat-complete",
    ),
]
