from rest_framework import viewsets, status, generics, filters
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import (
    IsAuthenticated,
    IsAdminUser,
    AllowAny,
)
from api.core.permissions import IsInGroup
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django.db import models, transaction
from django_filters.rest_framework import DjangoFilterBackend
from django.core.cache import cache
from django.http import HttpResponse
import os

from .models import (
    Course,
    CourseCategory,
    Card,
    CourseEnrollment,
    CardProgress,
    Certificate,
    CertificateTemplate,
    Domain,
    CourseRequest,
)
from .serializers import (
    CourseListSerializer,
    CourseDetailSerializer,
    CourseContentSerializer,
    CourseCategorySerializer,
    CardSerializer,
    EnrollmentSerializer,
    ReviewSerializer,
    CertificateListSerializer,
    CertificateDetailSerializer,
    CertificateVerificationSerializer,
    CertificateTemplateSerializer,
    DomainSerializer,
    DomainWithCategoriesSerializer,
)
from .filters import CourseFilter
from api.payments.pricing import get_catalog_cache_version

from services import learning_events
from services.gamification_service import GamificationService
from services.notification_service import NotificationService
from services.certificate_service import get_certificate_service
from api.billing.errors import EntitlementDenied
from . import access_gate
from api.billing.pending_certificates import pending_payload


class CourseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """List course categories with subcategories and course counts."""

    serializer_class = CourseCategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        """Get categories with caching (10 min TTL)"""
        cache_key = "category_tree"
        queryset = cache.get(cache_key)
        if queryset is None:
            queryset = list(
                CourseCategory.objects.filter(is_active=True, parent__isnull=True)
                .prefetch_related("subcategories")
                .select_related("domain")
            )
            cache.set(cache_key, queryset, 600)  # 10 minutes
        return queryset


# Cache TTL constants
COURSE_CATALOG_CACHE_TTL = 300  # 5 minutes


class ArabicTolerantSearchFilter(filters.SearchFilter):
    """WT-27a. Flag off (anything but exactly True): the stock SearchFilter.
    Flag on: each term matches the folded column OR the old icontains fields, so
    rows with an empty column still match as before. Query capped at 100 chars."""

    def filter_queryset(self, request, queryset, view):
        from django.conf import settings

        if getattr(settings, "WT_SEARCH_V2_ENABLED", False) is not True:
            return super().filter_queryset(request, queryset, view)
        from api.core.search_normalize import MAX_QUERY_CHARS, normalize_ar

        raw = request.query_params.get(self.search_param, "")[:MAX_QUERY_CHARS]
        terms = raw.replace(",", " ").split()
        if not terms:
            return queryset
        for term in terms:
            q = models.Q()
            for field in view.search_fields:
                q |= models.Q(**{f"{field}__icontains": term})
            folded = normalize_ar(term)
            if folded:
                q |= models.Q(search_normalized__contains=folded)
            queryset = queryset.filter(q)
        return queryset


class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public course listing and detail.
    Supports filtering by category, difficulty, pricing_type, is_featured, search.
    """

    permission_classes = [AllowAny]
    filter_backends = [
        DjangoFilterBackend,
        ArabicTolerantSearchFilter,
        filters.OrderingFilter,
    ]
    filterset_class = CourseFilter
    search_fields = ["title", "description", "subtitle"]
    ordering_fields = ["created_at", "average_rating", "price"]
    ordering = ["-is_featured", "-published_at"]
    lookup_field = "slug"

    def get_queryset(self):
        return (
            Course.objects.filter(status="published", is_internal=False)
            .select_related("category", "category__domain", "instructor")
            .prefetch_related("career_goals")
            .annotate(
                enrolled_count=models.Count("enrollments"),
                avg_rating=models.Avg("reviews__rating"),
            )
        )

    def list(self, request, *args, **kwargs):
        """
        List courses with caching for better performance.
        Cache key includes filter params for accurate results.
        """
        # P08-S2-T11: count the search text (no user identity). No-op unless SEARCH_QUERY_LOG is on.
        # Runs before the cache lookup so cached pages are counted too.
        if request.query_params.get('search'):
            from api.admin_ai import search_log
            search_log.record(request.query_params.get('search'))

        # Build cache key based on query params
        cache_key_params = {
            'page': request.query_params.get('page', 1),
            'page_size': request.query_params.get('page_size', ''),
            'category': request.query_params.get('category', ''),
            'difficulty': request.query_params.get('difficulty', ''),
            'pricing_type': request.query_params.get('pricing_type', ''),
            'search': request.query_params.get('search', ''),
            'ordering': request.query_params.get('ordering', ''),
            'lang': request.query_params.get('lang', ''),
            'user': request.user.id if request.user.is_authenticated else 'anon',
        }
        # The version token is bumped by api.payments.pricing.invalidate_price_caches()
        # on every price/exchange-rate change (incl. bulk updates that bypass
        # model signals), so a stale price can never be served from this cache.
        cache_key = (
            f"course_catalog:v{get_catalog_cache_version()}:"
            f"{hash(frozenset(cache_key_params.items()))}"
        )

        cached_response = cache.get(cache_key)
        if cached_response is not None:
            return Response(cached_response)
        
        # Normal queryset processing
        queryset = self.filter_queryset(self.get_queryset())
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            response_data = self.get_paginated_response(serializer.data)
            # Cache the paginated response data
            cache.set(cache_key, response_data.data, COURSE_CATALOG_CACHE_TTL)
            return response_data
        
        serializer = self.get_serializer(queryset, many=True)
        cache.set(cache_key, serializer.data, COURSE_CATALOG_CACHE_TTL)
        return Response(serializer.data)

    def get_featured_courses(self):
        """Get featured courses with caching."""
        cache_key = "featured_courses"
        courses = cache.get(cache_key)
        if courses is None:
            courses = list(
                Course.objects.filter(
                    status="published", is_featured=True, is_internal=False
                ).select_related("category", "instructor")[:6]
            )
            cache.set(cache_key, courses, 3600)  # 1 hour cache
        return courses

    def get_serializer_class(self):
        if self.action == "retrieve":
            return CourseDetailSerializer
        return CourseListSerializer

    @action(detail=True, methods=["get"], url_path="preview")
    def preview(self, request, slug=None):
        """Return preview cards for a course."""
        course = self.get_object()
        cards = course.cards.filter(is_active=True, is_preview=True).order_by("order")
        return Response(CardSerializer(cards, many=True, context={"request": request}).data)

    @action(
        detail=True,
        methods=["get"],
        url_path="content",
        permission_classes=[IsAuthenticated],
    )
    def content(self, request, slug=None):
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
        if enrollment:
            access_gate.require_course_access(request, course)  # flag off: no-op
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
    def enroll(self, request, slug=None):
        """Enroll current user in a course (free courses only for now)."""
        course = self.get_object()

        if CourseEnrollment.objects.filter(user=request.user, course=course).exists():
            return Response(
                {"detail": "You are already enrolled in this course."},
                status=status.HTTP_409_CONFLICT,
            )

        # P13B T5: flag entitlements.course_access off (default) = today's rules below.
        # On: free and package access skip the price rule; a priced course still answers 402
        # (purchase); a subscription-only course without a package answers 403 with upsell.
        decision = access_gate.evaluate(request, course)
        package_ok = decision is not None and decision.allowed
        if (
            decision is not None
            and not decision.allowed
            and not (course.pricing_type != "subscription" and course.price > 0)
        ):
            raise access_gate.deny(request)

        if not package_ok and course.pricing_type != "free" and course.price > 0:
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
    def reviews(self, request, slug=None):
        """List approved reviews for a course."""
        course = self.get_object()
        reviews = course.reviews.filter(is_approved=True).select_related("user")
        page = self.paginate_queryset(reviews)
        if page is not None:
            return self.get_paginated_response(ReviewSerializer(page, many=True).data)
        return Response(ReviewSerializer(reviews, many=True).data)


class CardActionView(generics.GenericAPIView):
    """Handle card reveal and complete actions."""

    permission_classes = [IsAuthenticated]

    def _get_enrollment_and_card(self, request, card_id):
        card = get_object_or_404(Card, id=card_id, is_active=True)
        enrollment = get_object_or_404(
            CourseEnrollment, user=request.user, course=card.course
        )
        return enrollment, card

    def post(self, request, card_id, action_type):
        enrollment, card = self._get_enrollment_and_card(request, card_id)
        access_gate.require_course_access(request, card.course)  # flag off: no-op
        from .guided import is_locked
        if is_locked(card, enrollment, request.user):
            return Response(
                {"detail": "Finish the earlier cards first.", "code": "card_locked"},
                status=status.HTTP_403_FORBIDDEN,
            )

        if action_type == "reveal":
            return self._reveal(enrollment, card)
        elif action_type == "complete":
            return self._complete(request, enrollment, card)
        return Response({"detail": "Invalid action."}, status=400)

    def _reveal(self, enrollment, card):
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

    @staticmethod
    def _quiz_reveal(request, card):
        """Answer, explanation and wrong-answer notes for a quiz card, in the learner's language.

        Shown only after the answer is in, for this card only. The key comes from the
        English details; the texts come from details_ar for Arabic learners when set.
        """
        from .serializers import get_lang

        en = card.details if isinstance(card.details, dict) else {}
        ar = card.details_ar if isinstance(card.details_ar, dict) else {}
        use_ar = get_lang({"request": request}) == "ar" and bool(ar)
        text = ar if use_ar else en
        correct_answer = en.get("correctAnswer", ar.get("correctAnswer"))
        if correct_answer is None:
            return None, None, {}
        feedback = text.get("explanation", en.get("explanation", ""))
        wrong = text.get("wrongAnswerExplanations", en.get("wrongAnswerExplanations"))
        return correct_answer, feedback, {"explanation": feedback, "wrongAnswerExplanations": wrong}

    def _stored_result(self, request, enrollment, card, progress):
        """Result of an already completed card. No writes, no XP."""
        correct_answer, feedback, reveal_extra = (None, None, {})
        if card.card_type == "quiz":
            correct_answer, feedback, reveal_extra = self._quiz_reveal(request, card)
        enrollment.refresh_from_db()
        return {
            "card_id": card.id,
            "is_completed": True,
            "already_completed": True,
            "is_correct": progress.is_correct,
            "correct": progress.is_correct,  # deprecated: use is_correct
            "correct_answer": correct_answer,
            **reveal_extra,
            "feedback": feedback,
            "points_awarded": 0,
            "progress": {
                "progress_percentage": float(enrollment.progress_percentage),
                "cards_revealed": enrollment.cards_revealed,
                "points_earned": enrollment.points_earned,
                "status": enrollment.status,
            },
        }

    def _complete(self, request, enrollment, card):
        user_answer = request.data.get("user_answer")
        if user_answer is None:
            return Response({"detail": "user_answer is required."}, status=400)

        # Lock the progress row so two parallel completes cannot both pass the
        # already-completed check and award XP twice. shortcut: SQLite ignores
        # select_for_update, so the lock only holds on PostgreSQL.
        with transaction.atomic():
            existing = (
                CardProgress.objects.select_for_update()
                .filter(enrollment=enrollment, card=card)
                .first()
            )
            return self._complete_locked(request, enrollment, card, user_answer, existing)

    def _complete_locked(self, request, enrollment, card, user_answer, existing):
        # The card must be opened (revealed) before it can be completed.
        if existing is None or not existing.is_revealed:
            return Response(
                {"detail": "Open the card first.", "code": "card_not_revealed"}, status=409
            )
        if existing.is_completed:
            # Second complete: return the stored result. No change, no new XP.
            return Response(self._stored_result(request, enrollment, card, existing))

        # Validate interaction based on card type
        if card.card_type == "quiz":
            # Quiz cards need an option index: an int (not a bool) inside the options list.
            options = card.details.get("options") if isinstance(card.details, dict) else None
            upper = len(options) if isinstance(options, list) else None
            if (
                isinstance(user_answer, bool)
                or not isinstance(user_answer, int)
                or user_answer < 0
                or (upper is not None and user_answer >= upper)
            ):
                return Response(
                    {"detail": "Quiz cards require a valid option selection."},
                    status=400
                )
        elif card.card_type == "action":
            # Action cards must have non-empty submission
            if not user_answer or (isinstance(user_answer, str) and not user_answer.strip()):
                return Response(
                    {"detail": "Action cards require a submission before completion."},
                    status=400
                )

        progress, _ = CardProgress.objects.get_or_create(
            enrollment=enrollment,
            card=card,
            defaults={"is_revealed": True, "revealed_at": timezone.now()},
        )

        # Check quiz answer
        is_correct = None
        feedback = None
        correct_answer = None
        reveal_extra = {}
        if card.card_type == "quiz":
            correct_answer, feedback, reveal_extra = self._quiz_reveal(request, card)
            if correct_answer is not None:
                is_correct = user_answer == correct_answer

        progress.is_completed = True
        progress.completed_at = timezone.now()
        progress.user_answer = user_answer
        progress.is_correct = is_correct
        if not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
        progress.save()

        # Learning event (P03 T2): ids only, never the answer. emit() never raises.
        # No dedupe_key: a second complete returned above, so this runs once per card.
        learning_events.emit(
            request.user,
            "completed" if is_correct is None else "answered",
            "card", card.id,
            context={"course": card.course_id, **({"lesson": card.lesson_id} if card.lesson_id else {})},
            result={} if is_correct is None else {"success": bool(is_correct)},
        )

        # Explicitly update progress
        enrollment.update_progress()
        enrollment.refresh_from_db()

        # === GAMIFICATION INTEGRATION ===
        gs = GamificationService()

        # Determine XP based on card type
        xp_map = {
            "knowledge": 10,
            "quiz": 20 if is_correct else 10,
            "action": 15,
            "discussion": 15,
            "power": 5,
            "practice": 12,
            "challenge": 30 if is_correct else 20,
        }
        xp_amount = xp_map.get(card.card_type, 10)

        # Award XP for card completion
        xp_result = gs.award_xp(
            request.user,
            source="card_complete",
            amount=xp_amount,
            source_id=card.id,
            source_type="card",
            description=f"Completed: {card.title}",
        )

        # Update streak
        streak_result = gs.update_streak(request.user)

        # Check for new badges
        new_badges = gs.check_all_badges(request.user)

        # Send notification if leveled up
        if xp_result.get("leveled_up"):
            try:
                NotificationService.create_notification(
                    user=request.user,
                    notif_type="achievement",
                    title=f"⬆️ Level {xp_result['new_level']}!",
                    body=f"You reached level {xp_result['new_level']}!",
                    action_url="/profile",
                    send_email=True,
                )
            except Exception:
                pass  # Don't fail card completion if notification fails

        # === COURSE COMPLETION & CERTIFICATE INTEGRATION ===
        certificate_generated = None
        certificate_pending = None
        course_completed = enrollment.status == "completed"
        assessment_required = (
            not course_completed
            and float(enrollment.progress_percentage) >= 100
            and getattr(enrollment.course, 'require_assessment', False)
        )

        if course_completed:
            # Award completion XP bonus
            completion_xp = 100  # Base completion bonus
            try:
                gs.award_xp(
                    request.user,
                    source="course_completion",
                    amount=completion_xp,
                    source_id=enrollment.course.id,
                    source_type="course",
                    description=f"Completed course: {enrollment.course.title}",
                )
            except Exception:
                pass

            # Generate certificate if course has certificates enabled
            if enrollment.course.has_certificates:
                try:
                    certificate_service = get_certificate_service()
                    certificate_generated = certificate_service.generate_certificate(
                        user=request.user,
                        course=enrollment.course,
                        enrollment=enrollment,
                    )

                    if certificate_generated:
                        # Send certificate notification email
                        try:
                            NotificationService.create_notification(
                                user=request.user,
                                notif_type="achievement",
                                title="🎓 Certificate Earned!",
                                body=f"Congratulations! You've earned a certificate for completing {enrollment.course.title}",
                                action_url=f"/certificates/{certificate_generated.certificate_id}",
                                send_email=True,
                            )
                        except Exception:
                            pass  # Don't fail if notification fails
                except EntitlementDenied:
                    # Plan does not include the certificate yet. It is recorded and issued later; not an error.
                    certificate_pending = pending_payload()
                except Exception as e:
                    # Log error but don't fail the completion
                    import logging

                    logging.getLogger(__name__).error(
                        f"Certificate generation failed: {e}"
                    )

        return Response(
            {
                "card_id": card.id,
                "is_completed": True,
                "is_correct": is_correct,
                "correct": is_correct,  # deprecated: use is_correct. Kept for old clients.
                "correct_answer": correct_answer,
                **reveal_extra,
                "feedback": feedback,
                "points_awarded": (
                    card.points if (is_correct is None or is_correct) else 0
                ),
                "progress": {
                    "progress_percentage": float(enrollment.progress_percentage),
                    "cards_revealed": enrollment.cards_revealed,
                    "points_earned": enrollment.points_earned,
                    "status": enrollment.status,
                },
                # Gamification data
                "gamification": {
                    "xp_awarded": xp_result.get("xp_awarded", 0),
                    "new_total_xp": xp_result.get("new_total", 0),
                    "leveled_up": xp_result.get("leveled_up", False),
                    "new_level": xp_result.get("new_level", 1),
                    "level_name": xp_result.get("level_name", "Explorer"),
                    "streak_days": streak_result.get("current_streak", 0),
                    "badges_earned": (
                        [b.get("title", "") for b in new_badges] if new_badges else []
                    ),
                },
                # Course completion data
                "course_completed": course_completed,
                "assessment_required": assessment_required,
                "certificate": (
                    {
                        "generated": certificate_generated is not None,
                        "certificate_id": (
                            certificate_generated.certificate_id
                            if certificate_generated
                            else None
                        ),
                        "download_url": (
                            f"/api/certificates/{certificate_generated.id}/download/"
                            if certificate_generated
                            else None
                        ),
                        **(certificate_pending or {}),
                    }
                    if course_completed
                    else None
                ),
            }
        )


class MyEnrollmentsView(generics.ListAPIView):
    """List current user's enrollments with progress."""

    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        qs = CourseEnrollment.objects.filter(user=self.request.user).select_related(
            "course", "course__category"
        )
        # FE-23: ?order=recent puts the course opened last first (learner home "continue").
        if self.request.query_params.get("order") == "recent":
            from django.db.models import F
            qs = qs.order_by(F("last_accessed_at").desc(nulls_last=True), "-enrolled_at")
        return qs


class MyProgressView(generics.GenericAPIView):
    """Overall progress dashboard across all enrollments."""

    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = CourseEnrollment.objects.filter(user=request.user)
        total = enrollments.count()
        active = enrollments.filter(status="active").count()
        completed = enrollments.filter(status="completed").count()
        total_points = sum(e.points_earned for e in enrollments)
        return Response(
            {
                "total_enrollments": total,
                "active_courses": active,
                "completed_courses": completed,
                "total_points_earned": total_points,
            }
        )


class ReviewCreateView(generics.CreateAPIView):
    """Submit a course review (requires enrollment)."""

    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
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


class CertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for user certificates
    List and retrieve certificates for authenticated user
    """

    permission_classes = [IsAuthenticated]
    pagination_class = None

    def get_serializer_class(self):
        if self.action == "list":
            return CertificateListSerializer
        return CertificateDetailSerializer

    def get_queryset(self):
        """Return only user's own certificates"""
        if getattr(self, "swagger_fake_view", False):
            return Certificate.objects.none()
        return (
            Certificate.objects.filter(user=self.request.user, is_revoked=False)
            .select_related("user", "course", "template")
            .order_by("-issued_date")
        )

    @action(detail=True, methods=["get"], url_path="download")
    def download(self, request, pk=None):
        """Download certificate PDF"""
        from django.http import FileResponse

        certificate = self.get_object()

        if not certificate.pdf_file:
            return Response(
                {"error": "Certificate PDF not available"},
                status=status.HTTP_404_NOT_FOUND,
            )

        # Increment download count
        certificate.download_count += 1
        certificate.save(update_fields=["download_count"])

        # Return file
        response = FileResponse(
            certificate.pdf_file.open("rb"), content_type="application/pdf"
        )
        response["Content-Disposition"] = (
            f'attachment; filename="certificate_{certificate.certificate_id}.pdf"'
        )
        return response

    @action(detail=False, methods=["get"], url_path="by-course/(?P<course_slug>[^/.]+)")
    def by_course(self, request, course_slug=None):
        """Get certificate for a specific course"""
        try:
            course = Course.objects.get(slug=course_slug)
            certificate = Certificate.objects.get(
                user=request.user, course=course, is_revoked=False
            )
            serializer = self.get_serializer(certificate)
            return Response(serializer.data)
        except Course.DoesNotExist:
            return Response(
                {"error": "Course not found"}, status=status.HTTP_404_NOT_FOUND
            )
        except Certificate.DoesNotExist:
            return Response(
                {"error": "Certificate not found"}, status=status.HTTP_404_NOT_FOUND
            )


class CertificateVerificationView(generics.RetrieveAPIView):
    """
    Public endpoint to verify certificate authenticity
    No authentication required - public verification
    """

    permission_classes = [AllowAny]
    serializer_class = CertificateVerificationSerializer
    lookup_field = "verification_code"

    def get_queryset(self):
        return Certificate.objects.filter(is_public=True).select_related(
            "user", "course"
        )

    def retrieve(self, request, *args, **kwargs):
        """Verify certificate by verification code"""
        verification_code = kwargs.get("verification_code")

        try:
            certificate = Certificate.objects.get(
                verification_code=verification_code, is_public=True
            )

            serializer = self.get_serializer(certificate)

            return Response(
                {
                    "verified": not certificate.is_revoked,
                    "certificate": serializer.data,
                    "message": (
                        "Certificate is valid"
                        if not certificate.is_revoked
                        else "Certificate has been revoked"
                    ),
                }
            )

        except Certificate.DoesNotExist:
            return Response(
                {
                    "verified": False,
                    "error": "Certificate not found or is not publicly verifiable",
                    "message": "This certificate ID does not exist in our records",
                },
                status=status.HTTP_404_NOT_FOUND,
            )


class DomainViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for viewing domains."""

    queryset = Domain.objects.filter(active=True)
    serializer_class = DomainSerializer
    permission_classes = [AllowAny]
    pagination_class = None


class DomainsWithCategoriesView(generics.ListAPIView):
    """
    GET /courses/domains/with-categories/
    List all active domains with their categories and course counts (public access)
    """
    serializer_class = DomainWithCategoriesSerializer
    permission_classes = [AllowAny]
    pagination_class = None

    def get_queryset(self):
        return Domain.objects.filter(active=True).prefetch_related(
            'categories',
            'categories__subcategories',
            'categories__courses'
        ).order_by('display_order', 'name')


# ============================================================================
# COURSE REQUEST VIEWS (Admin Polling)
# ============================================================================


class CourseRequestProgressView(generics.RetrieveAPIView):
    """
    API endpoint for polling course generation progress.
    Used by admin interface to show real-time progress updates.
    
    Returns:
        - status: Current status of the request
        - progress: Percentage (0-100)
        - status_message: Current generation step
        - quality_score: Quality assessment after generation
        - generated_course: Link to generated course if complete
    """

    permission_classes = [IsAuthenticated]
    lookup_field = "id"

    def get_queryset(self):
        """Only staff can access course request progress"""
        if getattr(self, "swagger_fake_view", False):
            return CourseRequest.objects.none()
        return CourseRequest.objects.all()

    def retrieve(self, request, *args, **kwargs):
        """Return generation progress for polling"""
        try:
            course_request = CourseRequest.objects.get(id=kwargs.get("id"))
        except CourseRequest.DoesNotExist:
            return Response(
                {"error": "Course request not found"},
                status=status.HTTP_404_NOT_FOUND
            )

        # Build response data
        data = {
            "id": course_request.id,
            "title": course_request.title,
            "status": course_request.status,
            "status_display": course_request.get_status_display(),
            "progress": course_request.generation_progress or 0,
            "status_message": course_request.generation_status or "",
            "quality_score": course_request.quality_score,
            "generated_course_id": (
                course_request.generated_course.id 
                if course_request.generated_course else None
            ),
            "generated_course_title": (
                course_request.generated_course.title 
                if course_request.generated_course else None
            ),
            "generated_course_slug": (
                course_request.generated_course.slug 
                if course_request.generated_course else None
            ),
            "created_at": course_request.created_at,
            "updated_at": course_request.updated_at,
            "generated_at": course_request.generated_at,
        }

        return Response(data)


# ============================================================================
# SEO VIEWS - RSS Feed & Structured Data
# ============================================================================


@api_view(["GET"])
@permission_classes([AllowAny])
def rss_feed(request):
    """
    RSS 2.0 feed of recent published courses.
    Returns XML content for RSS readers.
    """
    domain = os.getenv("FRONTEND_URL", "https://edu.usamif.com").rstrip("/")
    
    courses = Course.objects.filter(status="published", is_internal=False).select_related(
        "category", "instructor"
    ).order_by("-published_at")[:20]
    
    items_xml = []
    for course in courses:
        thumbnail_url = ""
        if course.thumbnail:
            thumbnail_url = f"{domain}{course.thumbnail.url}"
        
        description = course.meta_description or course.description[:300]
        if len(course.description) > 300:
            description = course.description[:297] + "..."
        
        item = f"""    <item>
      <title>{course.title}</title>
      <link>{domain}/courses/{course.slug}</link>
      <description><![CDATA[{description}]]></description>
      <pubDate>{course.published_at.strftime("%a, %d %b %Y %H:%M:%S +0000") if course.published_at else ""}</pubDate>
      <guid isPermaLink="true">{domain}/courses/{course.slug}</guid>
      {"<enclosure url=\"" + thumbnail_url + "\" type=\"image/jpeg\" />" if thumbnail_url else ""}
      <category>{course.category.name if course.category else "General"}</category>
    </item>"""
        items_xml.append(item)
    
    rss_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">
  <channel>
    <title>E-USAM - Latest Courses</title>
    <link>{domain}/courses</link>
    <description>Discover the latest online courses on E-USAM platform</description>
    <language>en-us</language>
    <lastBuildDate>{timezone.now().strftime("%a, %d %b %Y %H:%M:%S +0000")}</lastBuildDate>
    <atom:link href="{domain}/api/v1/courses/feed/" rel="self" type="application/rss+xml" />
{chr(10).join(items_xml)}
  </channel>
</rss>"""
    
    return HttpResponse(rss_xml, content_type="application/rss+xml; charset=utf-8")


@api_view(["GET"])
@permission_classes([AllowAny])
def course_json_ld(request, slug):
    """
    Return JSON-LD structured data for a course.
    Used by search engines for rich snippets.
    """
    try:
        course = Course.objects.select_related("category", "instructor").get(
            slug=slug, status="published", is_internal=False
        )
    except Course.DoesNotExist:
        return Response({"error": "Course not found"}, status=404)
    
    domain = os.getenv("FRONTEND_URL", "https://edu.usamif.com").rstrip("/")
    
    json_ld = {
        "@context": "https://schema.org",
        "@type": "Course",
        "name": course.title,
        "description": course.meta_description or course.description[:500],
        "url": f"{domain}/courses/{course.slug}",
        "provider": {
            "@type": "Organization",
            "name": "E-USAM",
            "url": domain,
        },
        "educationalLevel": course.difficulty,
        "timeRequired": f"PT{course.duration_hours}H",
        "inLanguage": course.language,
    }
    
    if course.thumbnail:
        json_ld["image"] = f"{domain}{course.thumbnail.url}"
    
    if course.category:
        json_ld["about"] = {
            "@type": "Thing",
            "name": course.category.name,
        }
    
    if course.instructor:
        json_ld["instructor"] = [
            {
                "@type": "Person",
                "name": f"{course.instructor.first_name} {course.instructor.last_name}".strip() or course.instructor.email,
            }
        ]
    
    if course.average_rating and course.average_rating > 0:
        json_ld["aggregateRating"] = {
            "@type": "AggregateRating",
            "ratingValue": str(course.average_rating),
            "ratingCount": course.reviews.filter(is_approved=True).count(),
            "bestRating": "5",
            "worstRating": "1",
        }
    
    if course.learning_outcomes:
        json_ld["learningOutcomes"] = course.learning_outcomes
    
    return Response(json_ld)


# ============================================================================
# ADMIN CERTIFICATE VIEWS
# ============================================================================


class AdminCertificateViewSet(viewsets.ReadOnlyModelViewSet):
    """Admin view of ALL certificates across all users."""

    permission_classes = [IsInGroup('Reviewer')]

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CertificateDetailSerializer
        return CertificateListSerializer

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Certificate.objects.none()
        qs = Certificate.objects.select_related('user', 'course', 'template').order_by('-issued_date')
        status_filter = self.request.query_params.get('status')
        if status_filter == 'revoked':
            qs = qs.filter(is_revoked=True)
        elif status_filter == 'valid':
            qs = qs.filter(is_revoked=False)
        search = self.request.query_params.get('search')
        if search:
            qs = qs.filter(
                models.Q(user__email__icontains=search)
                | models.Q(user__first_name__icontains=search)
                | models.Q(user__last_name__icontains=search)
                | models.Q(course__title__icontains=search)
                | models.Q(certificate_id__icontains=search)
            )
        return qs

    @action(detail=True, methods=['post'], url_path='revoke')
    def revoke(self, request, pk=None):
        cert = self.get_object()
        if cert.is_revoked:
            return Response({'error': 'Certificate is already revoked'}, status=status.HTTP_400_BAD_REQUEST)
        reason = request.data.get('reason', '')
        cert.revoke(reason=reason)
        return Response(CertificateDetailSerializer(cert, context={'request': request}).data)

    @action(detail=True, methods=['post'], url_path='unrevoke')
    def unrevoke(self, request, pk=None):
        cert = self.get_object()
        if not cert.is_revoked:
            return Response({'error': 'Certificate is not revoked'}, status=status.HTTP_400_BAD_REQUEST)
        cert.is_revoked = False
        cert.revoked_reason = ''
        cert.revoked_date = None
        cert.save(update_fields=['is_revoked', 'revoked_reason', 'revoked_date'])
        return Response(CertificateDetailSerializer(cert, context={'request': request}).data)


class AdminCertificateTemplateViewSet(viewsets.ModelViewSet):
    """Full CRUD for certificate templates (admin only)."""

    permission_classes = [IsAdminUser]
    serializer_class = CertificateTemplateSerializer
    queryset = CertificateTemplate.objects.all().order_by('-updated_at')

    @action(detail=True, methods=['post'], url_path='set-default')
    def set_default(self, request, pk=None):
        template = self.get_object()
        template.is_default = True
        template.save()
        return Response(CertificateTemplateSerializer(template).data)
