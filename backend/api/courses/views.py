"""
Course API Views for E-USAM backend.

This module provides REST API endpoints for course management including
course listing, enrollment, progress tracking, and certificate generation.
All views use Django REST Framework's generic views and viewsets.

Key Features:
    - Course catalog with filtering, searching, and ordering
    - Course enrollment and progress tracking
    - Card reveal and completion actions
    - Certificate generation and verification
    - Course reviews and ratings

Cache Strategy:
    - Course list: 5 minutes for anonymous users
    - Course detail: 10 minutes for anonymous users
    - Category list: 15 minutes for all users
    - No caching for authenticated users (personalized data)

Example:
    >>> # List courses
    >>> GET /api/v1/courses/
    >>>
    >>> # Enroll in a course
    >>> POST /api/v1/courses/{slug}/enroll/
    >>>
    >>> # Complete a card
    >>> POST /api/v1/cards/{card_id}/complete/
"""

from rest_framework import viewsets, status, generics, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import (
    IsAuthenticated,
    AllowAny,
)
from rest_framework.request import Request
from rest_framework.serializers import BaseSerializer
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.http import FileResponse, HttpRequest, HttpResponse
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Prefetch, QuerySet
from django.core.cache import cache
from typing import Any, Dict, List, Optional, Tuple, Type, Union
import logging
import hashlib

from .models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    CourseReview,
    Certificate,
)
from .serializers import (
    CourseListSerializer,
    CourseDetailSerializer,
    CourseContentSerializer,
    CourseCategorySerializer,
    CardSerializer,
    EnrollmentSerializer,
    ReviewSerializer,
)
from .filters import CourseFilter

logger = logging.getLogger(__name__)


# Cache key generators
def get_course_list_cache_key(request: HttpRequest) -> str:
    """
    Generate cache key for course list based on query params.

    Creates a unique cache key incorporating the user ID and query string
    hash to ensure proper cache isolation between different filter states.

    Args:
        request: The Django request object containing query parameters.

    Returns:
        str: A unique cache key string.
    """
    query_string = request.META.get("QUERY_STRING", "")
    user_id = request.user.id if request.user.is_authenticated else "anon"
    key = f"course_list:{user_id}:{hashlib.md5(query_string.encode()).hexdigest()}"
    return key


def get_course_detail_cache_key(slug: str) -> str:
    """
    Generate cache key for course detail.

    Args:
        slug: The course slug identifier.

    Returns:
        str: A cache key string for the course detail.
    """
    return f"course_detail:{slug}"


def get_category_list_cache_key() -> str:
    """
    Generate cache key for category list.

    Returns:
        str: A constant cache key for the category list.
    """
    return "category_list"


class CourseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for listing course categories.

    Provides read-only access to course categories with their subcategories
    and course counts. Results are cached for 15 minutes.

    Attributes:
        queryset: Active parent categories with prefetched subcategories.
        serializer_class: CourseCategorySerializer for data transformation.
        permission_classes: AllowAny for public access.
        pagination_class: None (returns all categories).

    Endpoints:
        GET /api/v1/categories/ - List all categories
        GET /api/v1/categories/{id}/ - Get category details
    """

    queryset = CourseCategory.objects.filter(
        is_active=True, parent__isnull=True
    ).prefetch_related(
        Prefetch(
            "subcategories",
            queryset=CourseCategory.objects.filter(is_active=True),
            to_attr="active_subcategories",
        ),
        Prefetch(
            "courses",
            queryset=Course.objects.filter(status="published"),
            to_attr="published_courses",
        ),
    )
    serializer_class = CourseCategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """List categories with caching (15 minutes)"""
        cache_key = get_category_list_cache_key()
        cached_data = cache.get(cache_key)

        if cached_data is not None:
            logger.debug(f"Cache hit for category list: {cache_key}")
            return Response(cached_data)

        # Cache miss - fetch from database
        logger.debug(f"Cache miss for category list: {cache_key}")
        response = super().list(request, *args, **kwargs)

        # Cache for 15 minutes (900 seconds)
        cache.set(cache_key, response.data, 900)

        return response


class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for public course listing and detail.

    Provides read-only access to published courses with filtering,
    searching, and ordering capabilities. Includes custom actions
    for enrollment, content access, and reviews.

    Attributes:
        permission_classes: AllowAny for public access.
        filter_backends: DjangoFilterBackend, SearchFilter, OrderingFilter.
        filterset_class: CourseFilter for filtering options.
        search_fields: Fields available for full-text search.
        ordering_fields: Fields available for ordering.
        ordering: Default ordering (-is_featured, -published_at).
        lookup_field: Uses 'slug' for URL lookups.

    Endpoints:
        GET /api/v1/courses/ - List courses
        GET /api/v1/courses/{slug}/ - Get course details
        GET /api/v1/courses/{slug}/preview/ - Get preview cards
        GET /api/v1/courses/{slug}/content/ - Get full content (authenticated)
        POST /api/v1/courses/{slug}/enroll/ - Enroll in course
        GET /api/v1/courses/{slug}/reviews/ - Get course reviews

    Filtering:
        - category: Filter by category ID
        - difficulty: Filter by difficulty level
        - pricing_type: Filter by pricing type (free/paid)
        - is_featured: Filter featured courses
    """

    permission_classes = [AllowAny]
    filter_backends = [
        DjangoFilterBackend,
        filters.SearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = CourseFilter
    search_fields = ["title", "description", "subtitle"]
    ordering_fields = ["created_at", "enrollment_count", "average_rating", "price"]
    ordering = ["-is_featured", "-published_at"]
    lookup_field = "slug"

    def get_queryset(self) -> QuerySet[Course]:
        queryset = Course.objects.filter(status="published").select_related(
            "category", "instructor"
        )

        # Add prefetch for detail view (retrieve action)
        if self.action == "retrieve":
            queryset = queryset.prefetch_related(
                Prefetch(
                    "cards",
                    queryset=Card.objects.filter(is_active=True).order_by("order"),
                    to_attr="active_cards",
                ),
                Prefetch(
                    "reviews",
                    queryset=CourseReview.objects.filter(is_approved=True),
                    to_attr="approved_reviews",
                ),
            )

        return queryset

    def get_serializer_class(self) -> Type[BaseSerializer]:
        if self.action == "retrieve":
            return CourseDetailSerializer
        return CourseListSerializer

    def list(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """List courses with caching (5 minutes)"""
        # Don't cache for authenticated users (personalized data)
        if request.user.is_authenticated:
            return super().list(request, *args, **kwargs)

        cache_key = get_course_list_cache_key(request)
        cached_data = cache.get(cache_key)

        if cached_data is not None:
            logger.debug(f"Cache hit for course list: {cache_key}")
            return Response(cached_data)

        # Cache miss - fetch from database
        logger.debug(f"Cache miss for course list: {cache_key}")
        response = super().list(request, *args, **kwargs)

        # Cache for 5 minutes (300 seconds)
        cache.set(cache_key, response.data, 300)

        return response

    def retrieve(self, request: Request, *args: Any, **kwargs: Any) -> Response:
        """Retrieve course detail with caching (10 minutes)"""
        slug: str = kwargs.get(self.lookup_field, "")
        cache_key = get_course_detail_cache_key(slug)

        # Don't cache for authenticated users (personalized enrollment data)
        if request.user.is_authenticated:
            return super().retrieve(request, *args, **kwargs)

        cached_data = cache.get(cache_key)

        if cached_data is not None:
            logger.debug(f"Cache hit for course detail: {cache_key}")
            return Response(cached_data)

        # Cache miss - fetch from database
        logger.debug(f"Cache miss for course detail: {cache_key}")
        response = super().retrieve(request, *args, **kwargs)

        # Cache for 10 minutes (600 seconds)
        cache.set(cache_key, response.data, 600)

        return response

    @action(detail=True, methods=["get"], url_path="preview")
    def preview(self, request: Request, slug: Optional[str] = None) -> Response:
        """Return preview cards for a course."""
        course = self.get_object()
        cards = course.cards.filter(is_active=True, is_preview=True).order_by("order")
        return Response(CardSerializer(cards, many=True).data)

    @action(
        detail=True,
        methods=["get"],
        url_path="content",
        permission_classes=[IsAuthenticated],
    )
    def content(self, request: Request, slug: Optional[str] = None) -> Response:
        """Full course content with cards and user progress. Requires enrollment."""
        course = self.get_object()
        enrollment = CourseEnrollment.objects.filter(
            user=request.user, course=course
        ).first()
        if not enrollment and not request.user.is_staff:
            return Response(
                {"detail": "You must be enrolled to access course content."},
                status=status.HTTP_403_FORBIDDEN,
            )
        # Update last accessed
        if enrollment:
            enrollment.last_accessed_at = timezone.now()
            enrollment.save(update_fields=["last_accessed_at"])

        serializer = CourseContentSerializer(
            course, context={"request": request, "enrollment": enrollment}
        )
        return Response(serializer.data)

    @action(
        detail=True,
        methods=["post"],
        url_path="enroll",
        permission_classes=[IsAuthenticated],
    )
    def enroll(self, request: Request, slug: Optional[str] = None) -> Response:
        """Enroll current user in a course (free courses only for now)."""
        course = self.get_object()

        if CourseEnrollment.objects.filter(user=request.user, course=course).exists():
            return Response(
                {"detail": "You are already enrolled in this course."},
                status=status.HTTP_409_CONFLICT,
            )

        if course.pricing_type != "free" and course.price > 0:
            return Response(
                {"detail": "This course requires purchase."},
                status=status.HTTP_402_PAYMENT_REQUIRED,
            )

        enrollment = CourseEnrollment.objects.create(user=request.user, course=course)
        # Update enrollment count
        course.enrollment_count = course.enrollments.count()
        course.save(update_fields=["enrollment_count"])

        return Response(
            EnrollmentSerializer(enrollment).data, status=status.HTTP_201_CREATED
        )

    @action(
        detail=True, methods=["get"], url_path="reviews", permission_classes=[AllowAny]
    )
    def reviews(self, request: Request, slug: Optional[str] = None) -> Response:
        """List approved reviews for a course."""
        course = self.get_object()
        reviews = course.reviews.filter(is_approved=True).select_related("user")
        page = self.paginate_queryset(reviews)
        if page is not None:
            return self.get_paginated_response(ReviewSerializer(page, many=True).data)
        return Response(ReviewSerializer(reviews, many=True).data)


class CardActionView(generics.GenericAPIView):
    """
    Handle card reveal and complete actions.

    Provides endpoints for revealing card content and marking cards
    as complete. Handles quiz answer validation and triggers
    course completion events when the last card is completed.

    Attributes:
        permission_classes: IsAuthenticated (requires login).

    Endpoints:
        POST /api/v1/cards/{card_id}/reveal/ - Reveal a card
        POST /api/v1/cards/{card_id}/complete/ - Complete a card

    Request Body (complete):
        user_answer: The user's answer (required for quiz cards)

    Response:
        card_id: The card ID
        is_revealed/is_completed: Action status
        is_correct: Quiz correctness (for quiz cards)
        feedback: Explanation (for quiz cards)
        points_awarded: Points earned for this action
        progress: Updated enrollment progress

    Side Effects (on course completion):
        - Generates certificate
        - Awards completion bonus points
        - Sends completion email
    """

    permission_classes = [IsAuthenticated]

    def _get_enrollment_and_card(self, request: Request, card_id: int) -> Tuple[CourseEnrollment, Card]:
        card = get_object_or_404(Card, id=card_id, is_active=True)
        enrollment = get_object_or_404(
            CourseEnrollment, user=request.user, course=card.course
        )
        return enrollment, card

    def post(self, request: Request, card_id: int, action_type: str) -> Response:
        enrollment, card = self._get_enrollment_and_card(request, card_id)

        if action_type == "reveal":
            return self._reveal(enrollment, card)
        elif action_type == "complete":
            return self._complete(request, enrollment, card)
        return Response({"detail": "Invalid action."}, status=400)

    def _reveal(self, enrollment: CourseEnrollment, card: Card) -> Response:
        progress, created = CardProgress.objects.get_or_create(
            enrollment=enrollment,
            card=card,
            defaults={"is_revealed": True, "revealed_at": timezone.now()},
        )
        if not created and not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
            progress.save(update_fields=["is_revealed", "revealed_at"])

        # Explicitly update progress
        enrollment.update_progress()
        enrollment.refresh_from_db()
        return Response(
            {
                "card_id": card.id,
                "is_revealed": True,
                "progress": {
                    "progress_percentage": float(enrollment.progress_percentage),
                    "cards_revealed": enrollment.cards_revealed,
                    "points_earned": enrollment.points_earned,
                    "status": enrollment.status,
                },
            }
        )

    def _complete(self, request: Request, enrollment: CourseEnrollment, card: Card) -> Response:
        user_answer = request.data.get("user_answer")
        if user_answer is None:
            return Response({"detail": "user_answer is required."}, status=400)

        progress, _ = CardProgress.objects.get_or_create(
            enrollment=enrollment,
            card=card,
            defaults={"is_revealed": True, "revealed_at": timezone.now()},
        )

        # Check quiz answer
        is_correct = None
        feedback = None
        if card.card_type == "quiz":
            correct_answer = card.details.get("correctAnswer")
            if correct_answer is not None:
                is_correct = user_answer == correct_answer
                feedback = card.details.get("explanation", "")

        progress.is_completed = True
        progress.completed_at = timezone.now()
        progress.user_answer = user_answer
        progress.is_correct = is_correct
        if not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
        progress.save()

        # Track previous status to detect completion
        previous_status = enrollment.status

        # Explicitly update progress
        enrollment.update_progress()
        enrollment.refresh_from_db()

        # Check if course was just completed
        certificate_generated = None
        completion_bonus = 0

        if previous_status != "completed" and enrollment.status == "completed":
            # Course just completed!
            logger.info(f"Course completed: {request.user.email} - {card.course.title}")

            # Generate certificate
            try:
                from services.certificate_service import get_certificate_service

                certificate_service = get_certificate_service()
                certificate = certificate_service.generate_certificate(
                    user=request.user, course=card.course, enrollment=enrollment
                )
                if certificate:
                    certificate_generated = certificate.certificate_id
                    logger.info(f"Certificate generated: {certificate.certificate_id}")
            except Exception as e:
                logger.error(f"Failed to generate certificate: {e}")

            # Award completion XP bonus
            try:
                from services.gamification_service import get_gamification_service

                gamification_service = get_gamification_service()

                # Calculate completion time in days
                completion_days = (
                    enrollment.completed_at - enrollment.enrolled_at
                ).days
                completion_bonus = (
                    gamification_service.calculate_course_completion_bonus(
                        enrollment.points_earned, completion_days
                    )
                )

                # Add bonus to enrollment points
                enrollment.points_earned += completion_bonus
                enrollment.save(update_fields=["points_earned"])

                logger.info(
                    f"Completion bonus awarded: {completion_bonus} points to {request.user.email}"
                )
            except Exception as e:
                logger.error(f"Failed to award completion bonus: {e}")

            # Send completion notification email
            try:
                from services.email_service import send_course_completion_email

                send_course_completion_email(
                    user=request.user,
                    course=card.course,
                    enrollment=enrollment,
                    certificate_id=certificate_generated,
                )
            except Exception as e:
                logger.error(f"Failed to send completion email: {e}")

        response_data = {
            "card_id": card.id,
            "is_completed": True,
            "is_correct": is_correct,
            "feedback": feedback,
            "points_awarded": card.points if (is_correct is None or is_correct) else 0,
            "progress": {
                "progress_percentage": float(enrollment.progress_percentage),
                "cards_revealed": enrollment.cards_revealed,
                "points_earned": enrollment.points_earned,
                "status": enrollment.status,
            },
        }

        # Add completion info if course was just completed
        if enrollment.status == "completed" and previous_status != "completed":
            response_data["course_completed"] = True
            response_data["completion_bonus"] = completion_bonus
            if certificate_generated:
                response_data["certificate_id"] = certificate_generated

        return Response(response_data)


class MyEnrollmentsView(generics.ListAPIView):
    """
    List current user's enrollments with progress.

    Returns all course enrollments for the authenticated user,
    including progress information and course details.

    Attributes:
        serializer_class: EnrollmentSerializer for data transformation.
        permission_classes: IsAuthenticated (requires login).

    Endpoints:
        GET /api/v1/my-enrollments/ - List user's enrollments

    Response:
        List of enrollment objects with:
        - Course details (title, slug, thumbnail)
        - Progress percentage
        - Cards revealed/completed counts
        - Points earned
        - Status (active/completed)
    """

    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self) -> QuerySet[CourseEnrollment]:
        return (
            CourseEnrollment.objects.filter(user=self.request.user)
            .select_related("course", "course__category", "course__instructor")
            .prefetch_related(
                Prefetch(
                    "card_progress",
                    queryset=CardProgress.objects.filter(is_revealed=True),
                    to_attr="revealed_progress",
                )
            )
        )


class MyProgressView(generics.GenericAPIView):
    """
    Overall progress dashboard across all enrollments.

    Provides aggregated statistics for the authenticated user's
    learning progress across all enrolled courses.

    Attributes:
        permission_classes: IsAuthenticated (requires login).

    Endpoints:
        GET /api/v1/my-progress/ - Get progress statistics

    Response:
        total_enrollments: Total number of course enrollments
        active_courses: Number of courses in progress
        completed_courses: Number of completed courses
        total_points_earned: Sum of all points earned
    """

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        # Use aggregation to avoid N+1 queries
        from django.db.models import Sum, Count, Q

        stats = CourseEnrollment.objects.filter(user=request.user).aggregate(
            total=Count("id"),
            active=Count("id", filter=Q(status="active")),
            completed=Count("id", filter=Q(status="completed")),
            total_points=Sum("points_earned", default=0),
        )

        return Response(
            {
                "total_enrollments": stats["total"],
                "active_courses": stats["active"],
                "completed_courses": stats["completed"],
                "total_points_earned": stats["total_points"],
            }
        )


class ReviewCreateView(generics.CreateAPIView):
    """
    Submit a course review (requires enrollment).

    Allows authenticated users who are enrolled in a course to
    submit a rating and review. Reviews may require approval
    before being publicly visible.

    Attributes:
        serializer_class: ReviewSerializer for data transformation.
        permission_classes: IsAuthenticated (requires login).

    Endpoints:
        POST /api/v1/reviews/ - Submit a review

    Request Body:
        course: Course ID to review
        rating: Rating value (1-5)
        title: Review title
        content: Review content text

    Raises:
        PermissionDenied: If user is not enrolled in the course.
    """

    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer: BaseSerializer) -> None:
        course = serializer.validated_data["course"]
        if not CourseEnrollment.objects.filter(
            user=self.request.user, course=course
        ).exists():
            from rest_framework.exceptions import PermissionDenied

            raise PermissionDenied("You must be enrolled to review this course.")
        serializer.save(user=self.request.user)


# ============================================================================
# CERTIFICATE VIEWS
# ============================================================================


class MyCertificatesView(generics.ListAPIView):
    """List current user's certificates."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request) -> Response:
        certificates = (
            Certificate.objects.filter(enrollment__user=request.user, is_valid=True)
            .select_related("enrollment__course", "template")
            .order_by("-issued_at")
        )

        data: List[Dict[str, Any]] = []
        for cert in certificates:
            data.append(
                {
                    "certificate_id": cert.certificate_id,
                    "course_title": cert.enrollment.course.title,
                    "course_slug": cert.enrollment.course.slug,
                    "issued_at": cert.issued_at.isoformat(),
                    "has_pdf": bool(cert.pdf_file),
                    "verification_url": f"/api/v1/certificates/{cert.certificate_id}/verify/",
                    "download_url": f"/api/v1/certificates/{cert.certificate_id}/download/",
                }
            )

        return Response({"count": len(data), "certificates": data})


class CertificateDownloadView(generics.GenericAPIView):
    """Download certificate PDF."""

    permission_classes = [IsAuthenticated]

    def get(self, request: Request, certificate_id: str) -> Union[Response, FileResponse]:
        try:
            certificate = Certificate.objects.select_related(
                "enrollment__user", "enrollment__course"
            ).get(certificate_id=certificate_id)
        except Certificate.DoesNotExist:
            return Response(
                {"detail": "Certificate not found."}, status=status.HTTP_404_NOT_FOUND
            )

        # Check permissions - only owner or admin can download
        if certificate.enrollment.user != request.user and not request.user.is_staff:
            return Response(
                {"detail": "You do not have permission to download this certificate."},
                status=status.HTTP_403_FORBIDDEN,
            )

        # Check if certificate is valid
        if not certificate.is_valid:
            return Response(
                {"detail": "This certificate has been revoked."},
                status=status.HTTP_410_GONE,
            )

        # Check if PDF exists
        if not certificate.pdf_file:
            # Try to generate PDF if missing
            try:
                from services.certificate_service import get_certificate_service

                certificate_service = get_certificate_service()
                pdf_content = certificate_service._generate_pdf(
                    certificate,
                    certificate.enrollment.user,
                    certificate.enrollment.course,
                )
                if pdf_content:
                    from django.core.files.base import ContentFile

                    filename = f"certificate_{certificate_id}.pdf"
                    certificate.pdf_file.save(
                        filename, ContentFile(pdf_content), save=True
                    )
                    certificate.refresh_from_db()
            except Exception as e:
                logger.error(
                    f"Failed to generate PDF for certificate {certificate_id}: {e}"
                )

            if not certificate.pdf_file:
                return Response(
                    {"detail": "Certificate PDF is not available."},
                    status=status.HTTP_404_NOT_FOUND,
                )

        # Return PDF file
        response = FileResponse(
            certificate.pdf_file.open("rb"),
            as_attachment=True,
            filename=f"certificate_{certificate_id}.pdf",
        )
        response["Content-Type"] = "application/pdf"
        return response


class CertificateVerifyView(generics.GenericAPIView):
    """Public certificate verification endpoint."""

    permission_classes = [AllowAny]

    def get(self, request: Request, certificate_id: str) -> Response:
        from services.certificate_service import get_certificate_service

        certificate_service = get_certificate_service()
        result = certificate_service.verify_certificate(certificate_id)

        if result is None:
            return Response(
                {"valid": False, "error": "Certificate not found."},
                status=status.HTTP_404_NOT_FOUND,
            )

        if not result.get("valid"):
            return Response(
                {
                    "valid": False,
                    "reason": result.get("reason", "Certificate has been revoked."),
                }
            )

        return Response(
            {
                "valid": True,
                "certificate_id": result["certificate_id"],
                "user_name": result["user_name"],
                "course_title": result["course_title"],
                "issued_at": result["issued_at"],
                "completion_date": result.get("completion_date"),
                "verification_url": result["verification_url"],
            }
        )
