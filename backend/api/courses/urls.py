from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    CourseViewSet,
    CourseCategoryViewSet,
    CardActionView,
    MyEnrollmentsView,
    MyProgressView,
    ReviewCreateView,
    CertificateDownloadView,
    CertificateVerifyView,
    MyCertificatesView,
)

router = DefaultRouter()
router.register(r"courses", CourseViewSet, basename="course")
router.register(r"categories", CourseCategoryViewSet, basename="category")

urlpatterns = [
    path("", include(router.urls)),
    path(
        "cards/<int:card_id>/<str:action_type>/",
        CardActionView.as_view(),
        name="card-action",
    ),
    path("enrollments/my-courses/", MyEnrollmentsView.as_view(), name="my-enrollments"),
    path("my-progress/", MyProgressView.as_view(), name="my-progress"),
    path("reviews/", ReviewCreateView.as_view(), name="create-review"),
    # Certificate endpoints
    path(
        "certificates/my-certificates/",
        MyCertificatesView.as_view(),
        name="my-certificates",
    ),
    path(
        "certificates/<str:certificate_id>/download/",
        CertificateDownloadView.as_view(),
        name="certificate-download",
    ),
    path(
        "certificates/<str:certificate_id>/verify/",
        CertificateVerifyView.as_view(),
        name="certificate-verify",
    ),
]
