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
)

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
    path("my-progress/", MyProgressView.as_view(), name="my-progress"),
    path("reviews/", ReviewCreateView.as_view(), name="create-review"),
    path(
        "certificates/verify/<str:verification_code>/",
        CertificateVerificationView.as_view(),
        name="verify-certificate",
    ),
]
