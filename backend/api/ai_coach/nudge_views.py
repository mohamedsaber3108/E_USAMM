"""
API Views for Smart Nudges and Learning Analytics
"""

from rest_framework import status, viewsets
from rest_framework.exceptions import MethodNotAllowed
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from datetime import timedelta

from .models import UserLearningPattern, StudySession, SmartNudge
from .nudge_serializers import (
    UserLearningPatternSerializer,
    StudySessionSerializer,
    SmartNudgeSerializer,
    SmartNudgeCreateSerializer,
)
from .nudge_generator import NudgeGenerator
from api.programs import masar_settings


class LearningAnalyticsViewSet(viewsets.ViewSet):
    """
    API for user learning analytics and patterns
    """
    permission_classes = [IsAuthenticated]

    def retrieve(self, request, pk=None):
        """Get user's learning pattern (always the caller's own; pk is ignored)"""
        pattern, created = UserLearningPattern.objects.get_or_create(user=request.user)
        serializer = UserLearningPatternSerializer(pattern, context={'request': request})
        return Response(serializer.data)

    @action(detail=False, methods=['get'])
    def study_history(self, request):
        """Get recent study sessions"""
        try:
            days = int(request.query_params.get('days', 7))
        except (TypeError, ValueError):
            return Response({'error': 'days must be a whole number'}, status=status.HTTP_400_BAD_REQUEST)
        if not 1 <= days <= 365:
            return Response({'error': 'days must be between 1 and 365'}, status=status.HTTP_400_BAD_REQUEST)
        since = timezone.now() - timedelta(days=days)

        sessions = StudySession.objects.filter(
            user=request.user,
            started_at__gte=since
        )[:20]

        serializer = StudySessionSerializer(sessions, many=True)
        return Response(serializer.data)

    @action(detail=False, methods=['post'])
    def start_session(self, request):
        """Start a new study session"""
        course_id = request.data.get('course_id')
        if course_id:
            try:
                course_id = int(course_id)
            except (TypeError, ValueError):
                return Response({'error': 'course_id must be a whole number'}, status=status.HTTP_400_BAD_REQUEST)

        session = StudySession.objects.create(
            user=request.user,
            course_id=course_id if course_id else None
        )

        serializer = StudySessionSerializer(session)
        return Response(serializer.data, status=status.HTTP_201_CREATED)

    @action(detail=False, methods=['post'])
    def end_session(self, request):
        """End current study session"""
        session_id = request.data.get('session_id')
        if session_id is not None:
            try:
                session_id = int(session_id)
            except (TypeError, ValueError):
                return Response({'error': 'session_id must be a whole number'}, status=status.HTTP_400_BAD_REQUEST)

        try:
            session = StudySession.objects.get(
                id=session_id,
                user=request.user,
                ended_at__isnull=True
            )

            # Update session stats
            session.cards_completed = request.data.get('cards_completed', 0)
            session.quizzes_attempted = request.data.get('quizzes_attempted', 0)
            session.quizzes_passed = request.data.get('quizzes_passed', 0)

            session.end_session()

            serializer = StudySessionSerializer(session)
            return Response(serializer.data)

        except StudySession.DoesNotExist:
            return Response(
                {'error': 'Session not found'},
                status=status.HTTP_404_NOT_FOUND
            )


class SmartNudgeViewSet(viewsets.ModelViewSet):
    """
    API for Smart Nudges - Personalized learning reminders.
    Nudges are made by the system (generate), so a client POST to the list route is 405.
    """
    def create(self, request, *args, **kwargs):
        raise MethodNotAllowed('POST')

    permission_classes = [IsAuthenticated]
    serializer_class = SmartNudgeSerializer

    def get_queryset(self):
        """Get active nudges for current user"""
        return SmartNudge.objects.filter(
            user=self.request.user,
            is_dismissed=False,
            expires_at__gte=timezone.now()
        ).order_by('-priority', '-created_at')

    @action(detail=False, methods=['post'])
    def generate(self, request):
        """Generate new smart nudges"""
        # P22-A4: the cohort turned proactive nudges off. Nothing is made. No effect while masar.programs is off.
        if not masar_settings.nudges_allowed(request.user):
            return Response({
                'nudges': [], 'generated': False, 'code': 'masar_nudges_off',
                'message': 'Nudges are off for your program',
                'message_en': 'Nudges are off for your program',
                'message_ar': 'التنبيهات متوقفة في برنامجك',
            })
        serializer = SmartNudgeCreateSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)

        force_refresh = serializer.validated_data['force_refresh']
        limit = serializer.validated_data['limit']

        # Check if we have recent nudges
        if not force_refresh:
            recent_nudges = SmartNudge.objects.filter(
                user=request.user,
                is_dismissed=False,
                created_at__gte=timezone.now() - timedelta(hours=6)
            )

            if recent_nudges.exists():
                nudge_serializer = SmartNudgeSerializer(recent_nudges[:limit], many=True)
                return Response({
                    'nudges': nudge_serializer.data,
                    'generated': False,
                    'message': 'Using cached nudges'
                })

        # Generate new nudges
        generator = NudgeGenerator(request.user)
        nudges = generator.generate_nudges(limit=limit)

        nudge_serializer = SmartNudgeSerializer(nudges, many=True)
        return Response({
            'nudges': nudge_serializer.data,
            'generated': True,
            'message': f'Generated {len(nudges)} new nudges'
        })

    @action(detail=True, methods=['post'])
    def dismiss(self, request, pk=None):
        """Dismiss a nudge"""
        nudge = self.get_object()
        nudge.is_dismissed = True
        nudge.save()

        return Response({'status': 'dismissed'})

    @action(detail=True, methods=['post'])
    def action_taken(self, request, pk=None):
        """Mark nudge as actioned (user clicked CTA)"""
        nudge = self.get_object()
        nudge.is_actioned = True
        nudge.save()

        return Response({'status': 'actioned'})

    @action(detail=False, methods=['get'])
    def active(self, request):
        """Get all active nudges"""
        if not masar_settings.nudges_allowed(request.user):
            return Response({'count': 0, 'nudges': []})
        nudges = self.get_queryset()[:5]  # Max 5 active nudges
        serializer = self.get_serializer(nudges, many=True)

        return Response({
            'count': nudges.count(),
            'nudges': serializer.data
        })
