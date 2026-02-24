from rest_framework import viewsets, status, generics, filters
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly, AllowAny
from django.shortcuts import get_object_or_404
from django.utils import timezone
from django_filters.rest_framework import DjangoFilterBackend

from .models import (
    Course, CourseCategory, Card, CourseEnrollment,
    CardProgress, CourseReview
)
from .serializers import (
    CourseListSerializer, CourseDetailSerializer, CourseContentSerializer,
    CourseCategorySerializer, CardSerializer, EnrollmentSerializer,
    ReviewSerializer
)
from .permissions import IsEnrolledOrAdmin, IsOwnerOrReadOnly


class CourseCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """List course categories with subcategories and course counts."""
    queryset = CourseCategory.objects.filter(is_active=True, parent__isnull=True)
    serializer_class = CourseCategorySerializer
    permission_classes = [AllowAny]
    pagination_class = None


class CourseViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Public course listing and detail.
    Supports filtering by category, difficulty, pricing_type, is_featured, search.
    """
    permission_classes = [AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category', 'difficulty', 'pricing_type', 'is_featured']
    search_fields = ['title', 'description', 'subtitle']
    ordering_fields = ['created_at', 'enrollment_count', 'average_rating', 'price']
    ordering = ['-is_featured', '-published_at']
    lookup_field = 'slug'

    def get_queryset(self):
        return Course.objects.filter(
            status='published'
        ).select_related('category', 'instructor')

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return CourseDetailSerializer
        return CourseListSerializer

    @action(detail=True, methods=['get'], url_path='preview')
    def preview(self, request, slug=None):
        """Return preview cards for a course."""
        course = self.get_object()
        cards = course.cards.filter(is_active=True, is_preview=True).order_by('order')
        return Response(CardSerializer(cards, many=True).data)

    @action(detail=True, methods=['get'], url_path='content',
            permission_classes=[IsAuthenticated])
    def content(self, request, slug=None):
        """Full course content with cards and user progress. Requires enrollment."""
        course = self.get_object()
        enrollment = CourseEnrollment.objects.filter(
            user=request.user, course=course
        ).first()
        if not enrollment and not request.user.is_staff:
            return Response(
                {'detail': 'You must be enrolled to access course content.'},
                status=status.HTTP_403_FORBIDDEN
            )
        # Update last accessed
        if enrollment:
            enrollment.last_accessed_at = timezone.now()
            enrollment.save(update_fields=['last_accessed_at'])

        serializer = CourseContentSerializer(
            course, context={'request': request, 'enrollment': enrollment}
        )
        return Response(serializer.data)

    @action(detail=True, methods=['post'], url_path='enroll',
            permission_classes=[IsAuthenticated])
    def enroll(self, request, slug=None):
        """Enroll current user in a course (free courses only for now)."""
        course = self.get_object()

        if CourseEnrollment.objects.filter(user=request.user, course=course).exists():
            return Response(
                {'detail': 'You are already enrolled in this course.'},
                status=status.HTTP_409_CONFLICT
            )

        if course.pricing_type != 'free' and course.price > 0:
            return Response(
                {'detail': 'This course requires purchase.'},
                status=status.HTTP_402_PAYMENT_REQUIRED
            )

        enrollment = CourseEnrollment.objects.create(
            user=request.user, course=course
        )
        # Update enrollment count
        course.enrollment_count = course.enrollments.count()
        course.save(update_fields=['enrollment_count'])

        return Response(
            EnrollmentSerializer(enrollment).data,
            status=status.HTTP_201_CREATED
        )

    @action(detail=True, methods=['get'], url_path='reviews',
            permission_classes=[AllowAny])
    def reviews(self, request, slug=None):
        """List approved reviews for a course."""
        course = self.get_object()
        reviews = course.reviews.filter(is_approved=True).select_related('user')
        page = self.paginate_queryset(reviews)
        if page is not None:
            return self.get_paginated_response(
                ReviewSerializer(page, many=True).data
            )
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

        if action_type == 'reveal':
            return self._reveal(enrollment, card)
        elif action_type == 'complete':
            return self._complete(request, enrollment, card)
        return Response({'detail': 'Invalid action.'}, status=400)

    def _reveal(self, enrollment, card):
        progress, created = CardProgress.objects.get_or_create(
            enrollment=enrollment, card=card,
            defaults={'is_revealed': True, 'revealed_at': timezone.now()}
        )
        if not created and not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
            progress.save(update_fields=['is_revealed', 'revealed_at'])

        # Explicitly update progress
        enrollment.update_progress()
        enrollment.refresh_from_db()
        return Response({
            'card_id': card.id,
            'is_revealed': True,
            'progress': {
                'progress_percentage': float(enrollment.progress_percentage),
                'cards_revealed': enrollment.cards_revealed,
                'points_earned': enrollment.points_earned,
                'status': enrollment.status,
            }
        })

    def _complete(self, request, enrollment, card):
        user_answer = request.data.get('user_answer')
        if user_answer is None:
            return Response({'detail': 'user_answer is required.'}, status=400)

        progress, _ = CardProgress.objects.get_or_create(
            enrollment=enrollment, card=card,
            defaults={'is_revealed': True, 'revealed_at': timezone.now()}
        )

        # Check quiz answer
        is_correct = None
        feedback = None
        if card.card_type == 'quiz':
            correct_answer = card.details.get('correctAnswer')
            if correct_answer is not None:
                is_correct = (user_answer == correct_answer)
                feedback = card.details.get('explanation', '')

        progress.is_completed = True
        progress.completed_at = timezone.now()
        progress.user_answer = user_answer
        progress.is_correct = is_correct
        if not progress.is_revealed:
            progress.is_revealed = True
            progress.revealed_at = timezone.now()
        progress.save()

        # Explicitly update progress
        enrollment.update_progress()
        enrollment.refresh_from_db()
        return Response({
            'card_id': card.id,
            'is_completed': True,
            'is_correct': is_correct,
            'feedback': feedback,
            'points_awarded': card.points if (is_correct is None or is_correct) else 0,
            'progress': {
                'progress_percentage': float(enrollment.progress_percentage),
                'cards_revealed': enrollment.cards_revealed,
                'points_earned': enrollment.points_earned,
                'status': enrollment.status,
            }
        })


class MyEnrollmentsView(generics.ListAPIView):
    """List current user's enrollments with progress."""
    serializer_class = EnrollmentSerializer
    permission_classes = [IsAuthenticated]

    def get_queryset(self):
        return CourseEnrollment.objects.filter(
            user=self.request.user
        ).select_related('course', 'course__category')


class MyProgressView(generics.GenericAPIView):
    """Overall progress dashboard across all enrollments."""
    permission_classes = [IsAuthenticated]

    def get(self, request):
        enrollments = CourseEnrollment.objects.filter(user=request.user)
        total = enrollments.count()
        active = enrollments.filter(status='active').count()
        completed = enrollments.filter(status='completed').count()
        total_points = sum(e.points_earned for e in enrollments)
        return Response({
            'total_enrollments': total,
            'active_courses': active,
            'completed_courses': completed,
            'total_points_earned': total_points,
        })


class ReviewCreateView(generics.CreateAPIView):
    """Submit a course review (requires enrollment)."""
    serializer_class = ReviewSerializer
    permission_classes = [IsAuthenticated]

    def perform_create(self, serializer):
        course = serializer.validated_data['course']
        if not CourseEnrollment.objects.filter(
            user=self.request.user, course=course
        ).exists():
            from rest_framework.exceptions import PermissionDenied
            raise PermissionDenied('You must be enrolled to review this course.')
        serializer.save(user=self.request.user)
